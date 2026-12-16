"""Attrappe eines Kamera-Agenten: spricht Protokoll 1 wie die Android-App, nimmt Testbilder auf.

Zum Prüfen des Leitstands ohne Handy (Tests) und zum Ausprobieren der Oberfläche:

    uv run python -m leitstand.kern.attrappe --name "Attrappe 1" --versatz-s 5

Die Uhr der Attrappe läuft absichtlich gegen die des Rechners versetzt (und auf Wunsch mit Drift),
damit die Umrechnung im Leitstand geprüft wird.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import socket
import threading
import time
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import cv2
import numpy as np

from . import protokoll


class Attrappe:
    def __init__(self, ordner: Path, name: str = "Attrappe", versatz_s: float = 5.0,
                 drift_ppm: float = 0.0, http_port: int = 0, udp_port: int = 0,
                 host: str = "127.0.0.1", bildrate_ist: float | None = None):
        self.ordner = Path(ordner)
        self.ordner.mkdir(parents=True, exist_ok=True)
        self.name = name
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
        self.http = ThreadingHTTPServer((host, http_port), self._handler())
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
        return {"protokoll": protokoll.PROTOKOLL,
                "geraet": {"name": self.name, "hersteller": "Attrappe", "modell": "Python",
                           "android": 0},
                "uhr_udp_port": self.udp_port, "zustand": self.zustand,
                "kameras": [{"id": "0", "richtung": "hinten", "stufe": "ATTRAPPE",
                             "zeitquelle": "REALTIME", "stabilisierung_abschaltbar": True,
                             "fokus_fest_moeglich": True,
                             "fokus_kalibrierung": "APPROXIMATE", "fokus_naechster": 10.0,
                             "formate": [{"breite": 640, "hoehe": 360, "bildraten": [30, 60]},
                                         {"breite": 1280, "hoehe": 720, "bildraten": [30]}]}]}

    def zustand_json(self) -> dict:
        return {"zustand": self.zustand, "aufnahme_id": self.aufnahme_id, "bilder": self.bilder,
                "akku": 1.0, "fehler": self.fehler}

    def einstellen(self, e: dict) -> dict:
        protokoll.einstellen_pruefen(e)
        if self.zustand in ("wartet", "aufnahme"):
            raise protokoll.ProtokollFehler("Aufnahme läuft")
        self.einstellung = {"kamera": e["kamera"], "breite": e["breite"], "hoehe": e["hoehe"],
                            "bildrate": e["bildrate"], "bitrate": e.get("bitrate", 0),
                            "fokus": "fest",
                            "fokus_dioptrien": min(10.0, float(e["fokus_dioptrien"]))
                            if e["fokus"] == "fest" else 0.5,
                            "belichtung": "fest",
                            "belichtung_ns": 8_000_000, "iso": 400, "stabilisierung": "aus",
                            "ton": "aus", "boost": 100, "diagnose": {}}
        self.zustand = "eingestellt"
        return {"ok": True, "einstellung": self.einstellung}

    def start(self, s: dict) -> dict:
        protokoll.start_pruefen(s)
        with self._sperre:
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
        if self.zustand == "aufnahme":
            return None
        bild = np.full((180, 320, 3), 90, np.uint8)
        cv2.putText(bild, self.name, (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        return cv2.imencode(".jpg", bild)[1].tobytes()

    # -- HTTP

    def _handler(self):
        attrappe = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):  # still
                pass

            def _senden(self, status: int, daten: bytes, art: str) -> None:
                self.send_response(status)
                self.send_header("Content-Type", art)
                self.send_header("Content-Length", str(len(daten)))
                self.end_headers()
                self.wfile.write(daten)

            def _json(self, status: int, objekt: dict) -> None:
                self._senden(status, json.dumps(objekt).encode(), "application/json; charset=utf-8")

            def _koerper(self) -> dict:
                laenge = int(self.headers.get("Content-Length") or 0)
                return json.loads(self.rfile.read(laenge) or b"{}")

            def _datei(self) -> Path | None:
                name = urllib.parse.unquote(self.path[len("/v1/dateien/"):])
                protokoll.dateiname_pruefen(name)
                pfad = attrappe.ordner / name
                return pfad if pfad.is_file() else None

            def _fehler(self, f: Exception) -> None:
                self._json(409 if isinstance(f, protokoll.ProtokollFehler) else 400,
                           {"ok": False, "fehler": str(f)})

            def do_GET(self):
                try:
                    if self.path == "/v1/info":
                        return self._json(200, attrappe.info())
                    if self.path == "/v1/zustand":
                        return self._json(200, attrappe.zustand_json())
                    if self.path == "/v1/dateien":
                        return self._json(200, attrappe.dateien())
                    if self.path == "/v1/vorschau.jpg":
                        bild = attrappe.vorschau()
                        if bild is None:
                            return self._json(409, {"ok": False, "fehler": "Aufnahme läuft"})
                        return self._senden(200, bild, "image/jpeg")
                    if self.path.startswith("/v1/dateien/"):
                        pfad = self._datei()
                        if pfad is None:
                            return self._json(404, {"ok": False, "fehler": "keine solche Datei"})
                        return self._senden(200, pfad.read_bytes(), "application/octet-stream")
                    self._json(404, {"ok": False, "fehler": "unbekannter Weg"})
                except Exception as f:  # noqa: BLE001
                    self._fehler(f)

            def do_POST(self):
                try:
                    koerper = self._koerper()
                    weg = {"/v1/einstellen": attrappe.einstellen, "/v1/start": attrappe.start,
                           "/v1/stop": attrappe.stop}.get(self.path)
                    if weg is None:
                        return self._json(404, {"ok": False, "fehler": "unbekannter Weg"})
                    self._json(200, weg(koerper))
                except Exception as f:  # noqa: BLE001
                    self._fehler(f)

            def do_DELETE(self):
                try:
                    if not self.path.startswith("/v1/dateien/"):
                        return self._json(404, {"ok": False, "fehler": "unbekannter Weg"})
                    pfad = self._datei()
                    if pfad is None:
                        return self._json(404, {"ok": False, "fehler": "keine solche Datei"})
                    pfad.unlink()
                    self._json(200, {"ok": True})
                except Exception as f:  # noqa: BLE001
                    self._fehler(f)

        return Handler


def main() -> None:
    import tempfile

    from .suche import ankuendigen

    p = argparse.ArgumentParser(description="Attrappe eines Kamera-Agenten (Protokoll 1)")
    p.add_argument("--name", default="Attrappe")
    p.add_argument("--versatz-s", type=float, default=5.0)
    p.add_argument("--drift-ppm", type=float, default=0.0)
    p.add_argument("--port", type=int, default=protokoll.HTTP_PORT)
    p.add_argument("--udp-port", type=int, default=protokoll.UDP_PORT)
    p.add_argument("--host", default="0.0.0.0")
    p.add_argument("--ohne-mdns", action="store_true")
    a = p.parse_args()
    ordner = Path(tempfile.mkdtemp(prefix="attrappe-"))
    attrappe = Attrappe(ordner, a.name, a.versatz_s, a.drift_ppm, a.port, a.udp_port,
                        host=a.host).starten()
    print(f"{a.name}: HTTP {attrappe.http_port}, UDP {attrappe.udp_port}, Dateien in {ordner}")
    werbung = None if a.ohne_mdns else ankuendigen(a.name, attrappe.http_port, attrappe.udp_port)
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
