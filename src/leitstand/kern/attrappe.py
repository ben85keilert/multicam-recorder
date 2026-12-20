"""Attrappe eines Kamera-Agenten: spricht Protokoll 2 wie die Android-App (auf Wunsch das alte
Protokoll 1), nimmt Testbilder auf.

Zum Prüfen des Leitstands ohne Handy (Tests) und zum Ausprobieren der Oberfläche:

    uv run python -m leitstand.kern.attrappe --name "Attrappe 1" --versatz-s 5

Die Uhr der Attrappe läuft absichtlich gegen die des Rechners versetzt (und auf Wunsch mit Drift),
damit die Umrechnung im Leitstand geprüft wird.

Protokoll 2 braucht ein Zertifikat. Die Attrappe lässt es von `openssl` erzeugen (einmal je Lauf,
in einem Wegwerfordner); die Android-App baut ihres selbst.
"""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import math
import re
import secrets
import shutil
import socket
import ssl
import subprocess
import tempfile
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np

from . import protokoll


_ZERTIFIKAT: tuple[Path, Path] | None = None
_ZERTIFIKAT_SPERRE = threading.Lock()


def zertifikat() -> tuple[Path, Path]:
    """(Zertifikat, Schlüssel) als PEM, EC P-256, selbst unterschrieben; einmal je Lauf erzeugt."""
    global _ZERTIFIKAT
    with _ZERTIFIKAT_SPERRE:
        if _ZERTIFIKAT is None:
            if shutil.which("openssl") is None:
                raise RuntimeError("Die Attrappe braucht für Protokoll 2 das Programm openssl")
            ordner = Path(tempfile.mkdtemp(prefix="attrappe-zertifikat-"))
            subprocess.run(["openssl", "req", "-x509", "-newkey", "ec", "-pkeyopt",
                            "ec_paramgen_curve:prime256v1", "-nodes", "-days", "3650",
                            "-subj", "/CN=Attrappe", "-keyout", str(ordner / "schluessel.pem"),
                            "-out", str(ordner / "zertifikat.pem")],
                           check=True, capture_output=True)
            _ZERTIFIKAT = (ordner / "zertifikat.pem", ordner / "schluessel.pem")
        return _ZERTIFIKAT


class _Server(ThreadingHTTPServer):
    """TLS erst im Faden der Verbindung: Ein Gegenüber, das kein TLS spricht (der Leitstand, wenn
    er nach Protokoll 1 fragt), hält so die Annahme neuer Verbindungen nicht auf."""

    daemon_threads = True
    kontext: ssl.SSLContext | None = None

    def process_request_thread(self, request, client_address):
        if self.kontext is not None:
            try:
                request.settimeout(10)
                request = self.kontext.wrap_socket(request, server_side=True)
            except (OSError, ssl.SSLError):
                self.shutdown_request(request)
                return
        super().process_request_thread(request, client_address)

    def handle_error(self, request, client_address):   # abgebrochene Verbindungen sind hier gewollt
        pass


class Attrappe:
    def __init__(self, ordner: Path, name: str = "Attrappe", versatz_s: float = 5.0,
                 drift_ppm: float = 0.0, http_port: int = 0, udp_port: int = 0,
                 host: str = "127.0.0.1", bildrate_ist: float | None = None,
                 nummer: int = protokoll.PROTOKOLL, code: str | None = None,
                 kennung: str | None = None):
        """`nummer` = 1: wie die App bis dev-17 (HTTP, ohne Kopplung, ohne die neuen Felder)."""
        self.ordner = Path(ordner)
        self.ordner.mkdir(parents=True, exist_ok=True)
        self.name = name
        self.nummer = nummer
        self.kennung = kennung or secrets.token_hex(8)
        self.code = protokoll.code_normal(code) if code else "".join(
            secrets.choice(protokoll.CODE_ZEICHEN) for _ in range(protokoll.CODE_LAENGE))
        self.fingerabdruck: str | None = None
        self.letzter_befehl = time.monotonic()
        self.abbruch_nach: int | None = None    # Probe: nächste Datei nach so vielen Bytes abreißen
        self.vorschau_bild: np.ndarray | None = None   # Probe: dieses Bild statt des Namens zeigen
        self.iso_hoechstens = 6400              # Probe: Grenze des Sensors; kleiner = das Bild wird bei kurzer Belichtung dunkel
        self.kennt_helligkeit = True            # Probe: False = App vor `belichtung_korrektur` und `helligkeit`
        self.aufnahme_bild = None               # Probe: `fn(n)` liefert das n-te Bild des Videos (BGR)
        self.anfragen: list[str] = []           # Probe: „GET /v2/dateien/x.mp4 bytes=100-“
        self.versatz_ns = int(versatz_s * 1e9)
        self.drift_ppm = drift_ppm
        self.bildrate_ist = bildrate_ist
        self._t0 = time.monotonic_ns()
        self.zustand = "bereit"
        self.aufnahme_id: str | None = None
        self.einstellung: dict = {}
        self.bilder = 0
        self.fehler: str | None = None
        self._halt = threading.Event()
        self._aufnahme: threading.Thread | None = None
        self._sperre = threading.Lock()

        self.udp = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.udp.bind((host, udp_port))
        self.http = _Server((host, http_port), self._handler())
        if nummer >= 2:
            pem, schluessel = zertifikat()
            kontext = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            kontext.load_cert_chain(pem, schluessel)
            self.http.kontext = kontext
            self.fingerabdruck = protokoll.fingerabdruck(ssl.PEM_cert_to_DER_cert(pem.read_text()))
        self.host = host

    # -- Uhr des „Geräts“

    def uhr_ns(self) -> int:
        jetzt = time.monotonic_ns()
        return jetzt + self.versatz_ns + int((jetzt - self._t0) * self.drift_ppm * 1e-6)

    def _monotonic_fuer(self, agent_ns: int) -> int:
        # Umkehrung von uhr_ns (Drift klein): wann ist auf dem Rechner agent_ns erreicht?
        roh = agent_ns - self.versatz_ns
        return int(roh - (roh - self._t0) * self.drift_ppm * 1e-6)

    @property
    def http_port(self) -> int:
        return self.http.server_address[1]

    @property
    def udp_port(self) -> int:
        return self.udp.getsockname()[1]

    # -- Dienste

    def _udp_schleife(self) -> None:
        while not self._halt.is_set():
            try:
                paket, absender = self.udp.recvfrom(64)
            except OSError:
                return
            empfang = self.uhr_ns()
            try:
                nummer, _ = protokoll.udp_lesen(paket)
            except protokoll.ProtokollFehler:
                continue
            try:
                self.udp.sendto(protokoll.udp_antwort(nummer, empfang), absender)
            except OSError:
                return

    def starten(self) -> Attrappe:
        threading.Thread(target=self._udp_schleife, daemon=True, name="attrappe-udp").start()
        threading.Thread(target=self.http.serve_forever, daemon=True, name="attrappe-http").start()
        return self

    def beenden(self) -> None:
        self._halt.set()
        self.http.shutdown()
        self.http.server_close()
        self.udp.close()

    # -- Protokoll

    def info(self) -> dict:
        self._ruhe_pruefen()
        kamera = {"id": "0", "richtung": "hinten", "stufe": "ATTRAPPE",
                  "zeitquelle": "REALTIME", "stabilisierung_abschaltbar": True,
                  "fokus_fest_moeglich": True,
                  "fokus_kalibrierung": "APPROXIMATE", "fokus_naechster": 10.0,
                  "formate": [{"breite": 640, "hoehe": 360, "bildraten": [30, 60]},
                              {"breite": 1280, "hoehe": 720, "bildraten": [30]}]}
        geraet = {"name": self.name, "hersteller": "Attrappe", "modell": "Python", "android": 0}
        if self.nummer >= 2:
            kamera["zoom_bereich"] = [0.5, 8.0]
            geraet.update({"kennung": self.kennung, "app": "attrappe"})
        return {"protokoll": self.nummer, "geraet": geraet,
                "uhr_udp_port": self.udp_port, "zustand": self.zustand,
                "kameras": [kamera, {**kamera, "id": "1", "richtung": "vorn",
                                     "fokus_fest_moeglich": False}]}

    def zustand_json(self) -> dict:
        self._ruhe_pruefen()
        z = {"zustand": self.zustand, "aufnahme_id": self.aufnahme_id, "bilder": self.bilder,
             "akku": 1.0, "fehler": self.fehler}
        if self.nummer >= 2:
            ruhe_nach = self.einstellung.get("ruhe_nach_s", 0)
            z.update({"akku_temperatur_c": 30.0, "waerme": 0,
                      "ruhe_in_s": max(0, int(ruhe_nach - (time.monotonic() - self.letzter_befehl)))
                      if self.zustand == "eingestellt" and ruhe_nach else None})
        return z

    # -- Kopplung und Ruhe (Protokoll 2)

    def darf(self, kopf: str | None) -> bool:
        erwartet = "Multicam " + protokoll.schluessel_leitgeraet(self.code, self.fingerabdruck)
        return hmac.compare_digest((kopf or "").encode(), erwartet.encode())

    def kopplung(self) -> dict:
        return {"ok": True, "beweis": protokoll.beweis_agent(self.code, self.fingerabdruck)}

    def befehl(self) -> None:
        """Ein Befehl im Sinn der Ruhe (Vertrag): ab hier wird neu gezählt."""
        self.letzter_befehl = time.monotonic()

    def _ruhe_pruefen(self) -> None:
        ruhe_nach = self.einstellung.get("ruhe_nach_s", 0)
        if self.nummer >= 2 and self.zustand == "eingestellt" and ruhe_nach and (
                time.monotonic() - self.letzter_befehl > ruhe_nach):
            self.zustand = "ruhe"

    def ruhe(self, _koerper: dict | None = None) -> dict:
        with self._sperre:
            if self.zustand in ("wartet", "aufnahme"):
                raise protokoll.ProtokollFehler("Aufnahme läuft")
            if self.zustand == "eingestellt":
                self.zustand = "ruhe"
        return {"ok": True}

    def einstellen(self, e: dict) -> dict:
        self.letztes_einstellen = dict(e)       # Probe: was der Leitstand geschickt hat
        protokoll.einstellen_pruefen(e)
        if self.zustand in ("wartet", "aufnahme"):
            raise protokoll.ProtokollFehler("Aufnahme läuft")
        if e["kamera"] not in ("0", "1"):
            raise protokoll.ProtokollFehler(f"keine Kamera {e['kamera']}")
        belichtung = min(8_000_000, e.get("belichtung_max_ns", 8_000_000)) if self.nummer >= 2 else 8_000_000
        iso, mehr = 400 * 8_000_000 // belichtung, {}
        if self.nummer >= 2 and self.kennt_helligkeit:
            # wie Belichtung.waehlen der App: Die Automatik maß 8 ms bei ISO 400; was die ISO nicht
            # schafft, bringt längere Belichtung bis zur Grenze, der Rest fehlt im Bild
            grenze = min(e.get("belichtung_max_ns", 10**10), 900_000_000 // e["bildrate"])
            ziel = 8_000_000 * 400 * 2.0 ** float(e.get("belichtung_korrektur", 0))
            oben = min(self.iso_hoechstens, e.get("iso_max", self.iso_hoechstens))
            if ziel / belichtung > oben:
                belichtung = max(belichtung, min(grenze, math.ceil(ziel / oben)))
            iso = int(min(oben, max(50, round(ziel / belichtung))))
            mehr = {"belichtung_korrektur": float(e.get("belichtung_korrektur", 0)),
                    "helligkeit": round(belichtung * iso / ziel, 2)}
            if "iso_max" in e:
                mehr["iso_max"] = e["iso_max"]
        self.einstellung = {"kamera": e["kamera"], "breite": e["breite"], "hoehe": e["hoehe"],
                            "bildrate": e["bildrate"], "bitrate": e.get("bitrate", 0),
                            "fokus": "fest",
                            "fokus_dioptrien": min(10.0, float(e["fokus_dioptrien"]))
                            if e["fokus"] == "fest" else 0.5,
                            "belichtung": "fest",
                            # kürzer belichtet, die ISO gleicht aus
                            "belichtung_ns": belichtung, "iso": iso,
                            "stabilisierung": "aus",
                            "ton": "aus", "boost": 100, **mehr, "diagnose": {}}
        if self.nummer >= 2:
            self.einstellung.update({
                "zoom": min(8.0, max(0.5, float(e.get("zoom", 1.0)))),
                "vorschau_aufnahme_jedes": e.get("vorschau_aufnahme_jedes", 0),
                "ruhe_nach_s": e.get("ruhe_nach_s", 900),
                "vorschau_breite": e.get("vorschau_breite", 640)})
            if "belichtung_max_ns" in e:
                self.einstellung["belichtung_max_ns"] = e["belichtung_max_ns"]
        self.zustand = "eingestellt"
        return {"ok": True, "einstellung": self.einstellung}

    def start(self, s: dict) -> dict:
        protokoll.start_pruefen(s)
        self._ruhe_pruefen()
        with self._sperre:
            if self.zustand in ("bereit", "ruhe"):
                raise protokoll.ProtokollFehler("erst einstellen")
            if self.zustand != "eingestellt":
                raise protokoll.ProtokollFehler(f"Start im Zustand {self.zustand}")
            if s["start_ns"] < self.uhr_ns():
                raise protokoll.ProtokollFehler("start_ns liegt in der Vergangenheit")
            self.aufnahme_id = s["aufnahme_id"]
            self.zustand = "wartet"
            self.bilder = 0
            self._stopp = threading.Event()
            self._aufnahme = threading.Thread(target=self._aufnehmen,
                                              args=(s["aufnahme_id"], s["start_ns"]), daemon=True)
            self._aufnahme.start()
        return {"ok": True}

    def _aufnehmen(self, aufnahme_id: str, start_ns: int) -> None:
        b, h = self.einstellung["breite"], self.einstellung["hoehe"]
        rate = self.bildrate_ist or float(self.einstellung["bildrate"])
        video = cv2.VideoWriter(str(self.ordner / f"{aufnahme_id}.mp4"),
                                cv2.VideoWriter.fourcc(*"mp4v"), float(self.einstellung["bildrate"]),
                                (b, h))
        zeiten = []
        beginn = self._monotonic_fuer(start_ns)
        n = 0
        while not self._stopp.is_set():
            soll = beginn + int(n * 1e9 / rate)
            warten = (soll - time.monotonic_ns()) / 1e9
            if warten > 0 and self._stopp.wait(warten):
                break
            self.zustand = "aufnahme"
            if self.aufnahme_bild is not None:
                bild = self.aufnahme_bild(n)
            else:
                bild = np.full((h, b, 3), 60, np.uint8)
                cv2.putText(bild, f"{self.name} {n}", (10, h // 2), cv2.FONT_HERSHEY_SIMPLEX, 0.8,
                            (255, 255, 255), 2)
            video.write(bild)
            zeiten.append(soll + self.versatz_ns + int((soll - self._t0) * self.drift_ppm * 1e-6))
            n += 1
            self.bilder = n
        video.release()
        (self.ordner / f"{aufnahme_id}_zeiten.csv").write_text(protokoll.zeiten_schreiben(zeiten))

    def stop(self, s: dict) -> dict:
        aufnahme_id = protokoll.aufnahme_id_pruefen(s.get("aufnahme_id", ""))
        if aufnahme_id != self.aufnahme_id or self._aufnahme is None:
            raise protokoll.ProtokollFehler(f"keine Aufnahme {aufnahme_id}")
        self._stopp.set()
        self._aufnahme.join(timeout=10)
        self._aufnahme = None
        self.zustand = "eingestellt"
        return {"ok": True, "bilder": self.bilder,
                "dateien": [f"{aufnahme_id}.mp4", f"{aufnahme_id}_zeiten.csv"]}

    def dateien(self) -> dict:
        liste = []
        for p in sorted(self.ordner.iterdir()):
            try:
                protokoll.dateiname_pruefen(p.name)
            except protokoll.ProtokollFehler:
                continue
            liste.append({"name": p.name, "groesse": p.stat().st_size,
                          "sha256": hashlib.sha256(p.read_bytes()).hexdigest()})
        return {"dateien": liste}

    def vorschau(self) -> bytes | None:
        """None: keine Vorschau (Ruhe, oder Aufnahme ohne `vorschau_aufnahme_jedes`)."""
        self._ruhe_pruefen()
        if self.zustand == "ruhe":
            return None
        if self.zustand == "aufnahme" and not (
                self.nummer >= 2 and self.einstellung.get("vorschau_aufnahme_jedes", 0) > 0):
            return None
        if self.vorschau_bild is not None:
            return cv2.imencode(".jpg", self.vorschau_bild, [cv2.IMWRITE_JPEG_QUALITY, 70])[1].tobytes()
        breite = int(self.einstellung.get("vorschau_breite", 320)) if self.nummer >= 2 else 320
        bild = np.full((breite * 9 // 16, breite, 3), 90, np.uint8)
        text = self.name + (f" {self.bilder}" if self.zustand == "aufnahme" else "")
        cv2.putText(bild, text, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        return cv2.imencode(".jpg", bild)[1].tobytes()

    # -- HTTP

    def _handler(self):
        attrappe = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # still
                pass

            def _senden(self, status: int, daten: bytes, art: str, kopf: dict | None = None,
                        abbruch_nach: int | None = None) -> None:
                self.send_response(status)
                self.send_header("Content-Type", art)
                self.send_header("Content-Length", str(len(daten)))
                for name, wert in (kopf or {}).items():
                    self.send_header(name, wert)
                self.end_headers()
                if abbruch_nach is not None and abbruch_nach < len(daten):
                    self.wfile.write(daten[:abbruch_nach])
                    self.wfile.flush()
                    self.close_connection = True
                    self.connection.close()     # mitten in der Datei: wie ein WLAN, das abreißt
                    return
                self.wfile.write(daten)

            def _json(self, status: int, objekt: dict) -> None:
                self._senden(status, json.dumps(objekt).encode(), "application/json; charset=utf-8")

            def _koerper(self) -> dict:
                laenge = int(self.headers.get("Content-Length") or 0)
                return json.loads(self.rfile.read(laenge) or b"{}")

            def _rest(self) -> str | None:
                """Weg ohne `/v2/`; None, wenn der Vorsatz nicht passt oder die Kopplung fehlt
                (dann ist schon geantwortet)."""
                vorsatz = f"/v{attrappe.nummer}/"
                attrappe.anfragen.append(f"{self.command} {self.path} {self.headers.get('Range') or ''}".strip())
                if not self.path.startswith(vorsatz):
                    self._json(404, {"ok": False, "fehler": "unbekannter Weg"})
                    return None
                rest = self.path[len(vorsatz):]
                if attrappe.nummer >= 2 and rest != "info" and not attrappe.darf(
                        self.headers.get("Authorization")):
                    time.sleep(0.05)    # die App wartet eine halbe Sekunde; für Tests reicht weniger
                    self._json(401, {"ok": False, "fehler": "nicht gekoppelt"})
                    return None
                return rest

            def _datei(self, rest: str) -> Path | None:
                name = urllib.parse.unquote(rest[len("dateien/"):])
                protokoll.dateiname_pruefen(name)
                pfad = attrappe.ordner / name
                return pfad if pfad.is_file() else None

            def _fehler(self, f: Exception) -> None:
                self._json(409 if isinstance(f, protokoll.ProtokollFehler) else 400,
                           {"ok": False, "fehler": str(f)})

            def _datei_senden(self, pfad: Path) -> None:
                daten = pfad.read_bytes()
                abbruch, attrappe.abbruch_nach = attrappe.abbruch_nach, None
                bereich = re.fullmatch(r"bytes=(\d+)-", self.headers.get("Range") or "")
                if attrappe.nummer >= 2 and bereich:
                    ab = int(bereich.group(1))
                    if ab >= len(daten):
                        return self._senden(416, b"", "application/octet-stream",
                                            {"Content-Range": f"bytes */{len(daten)}"})
                    return self._senden(206, daten[ab:], "application/octet-stream",
                                        {"Content-Range": f"bytes {ab}-{len(daten) - 1}/{len(daten)}"},
                                        abbruch)
                self._senden(200, daten, "application/octet-stream", abbruch_nach=abbruch)

            def do_GET(self):
                try:
                    rest = self._rest()
                    if rest is None:
                        return None
                    if rest == "info":
                        return self._json(200, attrappe.info())
                    if rest == "kopplung" and attrappe.nummer >= 2:
                        return self._json(200, attrappe.kopplung())
                    if rest == "zustand":
                        return self._json(200, attrappe.zustand_json())
                    if rest == "dateien":
                        return self._json(200, attrappe.dateien())
                    if rest == "vorschau.jpg":
                        bild = attrappe.vorschau()
                        if bild is None:
                            return self._json(409, {"ok": False, "fehler": "ruhe" if attrappe.zustand == "ruhe"
                                                    else "keine Vorschau"})
                        return self._senden(200, bild, "image/jpeg")
                    if rest.startswith("dateien/"):
                        pfad = self._datei(rest)
                        if pfad is None:
                            return self._json(404, {"ok": False, "fehler": "keine solche Datei"})
                        attrappe.befehl()
                        return self._datei_senden(pfad)
                    self._json(404, {"ok": False, "fehler": "unbekannter Weg"})
                except Exception as f:  # noqa: BLE001
                    self._fehler(f)

            def do_POST(self):
                try:
                    rest = self._rest()
                    if rest is None:
                        return None
                    koerper = self._koerper()
                    wege = {"einstellen": attrappe.einstellen, "start": attrappe.start, "stop": attrappe.stop}
                    if attrappe.nummer >= 2:
                        wege["ruhe"] = attrappe.ruhe
                    befehl = wege.get(rest)
                    if befehl is None:
                        return self._json(404, {"ok": False, "fehler": "unbekannter Weg"})
                    if rest != "ruhe":
                        attrappe.befehl()
                    self._json(200, befehl(koerper))
                except Exception as f:  # noqa: BLE001
                    self._fehler(f)

            def do_DELETE(self):
                try:
                    rest = self._rest()
                    if rest is None:
                        return None
                    if not rest.startswith("dateien/"):
                        return self._json(404, {"ok": False, "fehler": "unbekannter Weg"})
                    pfad = self._datei(rest)
                    if pfad is None:
                        return self._json(404, {"ok": False, "fehler": "keine solche Datei"})
                    attrappe.befehl()
                    pfad.unlink()
                    self._json(200, {"ok": True})
                except Exception as f:  # noqa: BLE001
                    self._fehler(f)

        return Handler


def main() -> None:
    from .suche import ankuendigen

    p = argparse.ArgumentParser(description="Attrappe eines Kamera-Agenten (Protokoll 2 oder 1)")
    p.add_argument("--name", default="Attrappe")
    p.add_argument("--versatz-s", type=float, default=5.0)
    p.add_argument("--drift-ppm", type=float, default=0.0)
    p.add_argument("--port", type=int, default=protokoll.HTTP_PORT)
    p.add_argument("--udp-port", type=int, default=protokoll.UDP_PORT)
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--ohne-mdns", action="store_true")
    p.add_argument("--protokoll", type=int, default=protokoll.PROTOKOLL, choices=protokoll.UNTERSTUETZT,
                   help="1 = wie die App bis dev-17: ohne Verschlüsselung und Kopplung")
    a = p.parse_args()
    ordner = Path(tempfile.mkdtemp(prefix="attrappe-"))
    attrappe = Attrappe(ordner, a.name, a.versatz_s, a.drift_ppm, a.port, a.udp_port,
                        host=a.host, nummer=a.protokoll).starten()
    print(f"{a.name}: Port {attrappe.http_port}, UDP {attrappe.udp_port}, Dateien in {ordner}")
    if a.protokoll >= 2:
        print(f"Kopplungscode für den Leitstand: {protokoll.code_anzeige(attrappe.code)}")
    werbung = None if a.ohne_mdns else ankuendigen(
        a.name, attrappe.http_port, attrappe.udp_port,
        kennung=attrappe.kennung if a.protokoll >= 2 else None, nummer=a.protokoll)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        if werbung:
            werbung()
        attrappe.beenden()


if __name__ == "__main__":
    main()
