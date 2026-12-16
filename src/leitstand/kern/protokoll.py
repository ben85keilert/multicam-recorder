"""Protokoll 1 zwischen Leitgerät und Kamera-Agent (protokoll/vertrag.md).

Nur Konstanten, Prüfungen und das Packen der UDP-Pakete; kein Netz, keine Oberfläche.
"""

from __future__ import annotations

import csv
import io
import math
import re
import struct
from dataclasses import dataclass

PROTOKOLL = 1
DIENST = "_multicam._tcp.local."
HTTP_PORT = 8765
UDP_PORT = 8766

ZUSTAENDE = ("bereit", "eingestellt", "wartet", "aufnahme", "fehler")
FEST_ODER_MESSEN = ("fest", "messen_dann_fest")

_MAGIE = b"MCU1"
_UDP = struct.Struct(">4sIq")
UDP_LAENGE = _UDP.size  # 16 Byte

_ID = re.compile(r"^[A-Za-z0-9_-]{1,64}$")


class ProtokollFehler(ValueError):
    """Eine Nachricht hält den Vertrag nicht ein."""


def udp_anfrage(nummer: int, t1_ns: int) -> bytes:
    return _UDP.pack(_MAGIE, nummer & 0xFFFFFFFF, t1_ns)


def udp_antwort(nummer: int, t2_ns: int) -> bytes:
    return _UDP.pack(_MAGIE, nummer & 0xFFFFFFFF, t2_ns)


def udp_lesen(paket: bytes) -> tuple[int, int]:
    """(Nummer, Zeit in ns) aus Anfrage oder Antwort."""
    if len(paket) != UDP_LAENGE:
        raise ProtokollFehler(f"UDP-Paket hat {len(paket)} statt {UDP_LAENGE} Byte")
    magie, nummer, zeit = _UDP.unpack(paket)
    if magie != _MAGIE:
        raise ProtokollFehler("UDP-Paket ohne Kennung MCU1")
    return nummer, zeit


def aufnahme_id_pruefen(aufnahme_id: str) -> str:
    if not isinstance(aufnahme_id, str) or not _ID.match(aufnahme_id):
        raise ProtokollFehler(f"ungültige aufnahme_id: {aufnahme_id!r}")
    return aufnahme_id


def dateiname_pruefen(name: str) -> str:
    """Dateinamen vom Agenten: nur `<aufnahme_id>.mp4` oder `<aufnahme_id>_zeiten.csv`."""
    if name.endswith("_zeiten.csv"):
        aufnahme_id_pruefen(name[: -len("_zeiten.csv")])
    elif name.endswith(".mp4"):
        aufnahme_id_pruefen(name[: -len(".mp4")])
    else:
        raise ProtokollFehler(f"unerwarteter Dateiname: {name!r}")
    return name


def _verlangt(nachricht: dict, felder: dict[str, type | tuple[type, ...]], was: str) -> None:
    if not isinstance(nachricht, dict):
        raise ProtokollFehler(f"{was}: kein JSON-Objekt")
    for feld, typ in felder.items():
        if feld not in nachricht:
            raise ProtokollFehler(f"{was}: Feld {feld!r} fehlt")
        wert = nachricht[feld]
        # bool ist in Python ein int; im Vertrag sind Zahlen nie Wahrheitswerte
        if isinstance(wert, bool) and typ is not bool:
            raise ProtokollFehler(f"{was}: {feld!r} ist ein Wahrheitswert")
        if not isinstance(wert, typ):
            raise ProtokollFehler(f"{was}: {feld!r} hat den falschen Typ")


def info_pruefen(info: dict) -> dict:
    _verlangt(info, {"protokoll": int, "geraet": dict, "uhr_udp_port": int,
                     "zustand": str, "kameras": list}, "info")
    if info["protokoll"] != PROTOKOLL:
        raise ProtokollFehler(f"Protokoll {info['protokoll']}, erwartet {PROTOKOLL}")
    _verlangt(info["geraet"], {"name": str}, "info.geraet")
    for kamera in info["kameras"]:
        _verlangt(kamera, {"id": str, "zeitquelle": str, "formate": list}, "info.kameras[]")
        for fmt in kamera["formate"]:
            _verlangt(fmt, {"breite": int, "hoehe": int, "bildraten": list}, "formate[]")
    if info["zustand"] not in ZUSTAENDE:
        raise ProtokollFehler(f"unbekannter Zustand {info['zustand']!r}")
    return info


def zustand_pruefen(z: dict) -> dict:
    _verlangt(z, {"zustand": str, "bilder": int}, "zustand")
    if z["zustand"] not in ZUSTAENDE:
        raise ProtokollFehler(f"unbekannter Zustand {z['zustand']!r}")
    return z


def einstellen_pruefen(e: dict) -> dict:
    _verlangt(e, {"kamera": str, "breite": int, "hoehe": int, "bildrate": int,
                  "fokus": str, "belichtung": str}, "einstellen")
    for feld in ("fokus", "belichtung"):
        if e[feld] not in FEST_ODER_MESSEN:
            raise ProtokollFehler(f"einstellen: {feld}={e[feld]!r}")
    if e["fokus"] == "fest":
        _verlangt(e, {"fokus_dioptrien": (int, float)}, "einstellen")
        if not math.isfinite(e["fokus_dioptrien"]) or e["fokus_dioptrien"] < 0:
            raise ProtokollFehler(f"einstellen: fokus_dioptrien={e['fokus_dioptrien']!r}")
    return e


def start_pruefen(s: dict) -> dict:
    _verlangt(s, {"aufnahme_id": str, "start_ns": int}, "start")
    aufnahme_id_pruefen(s["aufnahme_id"])
    return s


def antwort_pruefen(a: dict) -> dict:
    _verlangt(a, {"ok": bool}, "Antwort")
    if not a["ok"]:
        raise ProtokollFehler(a.get("fehler") or "Agent meldet Fehler ohne Text")
    return a


def dateien_pruefen(d: dict) -> list[dict]:
    _verlangt(d, {"dateien": list}, "dateien")
    for eintrag in d["dateien"]:
        _verlangt(eintrag, {"name": str, "groesse": int, "sha256": str}, "dateien[]")
        dateiname_pruefen(eintrag["name"])
    return d["dateien"]


@dataclass(frozen=True)
class Zeiten:
    """Zeit je Bild einer Aufnahme (ns) in der Uhr, in der sie geschrieben wurde."""

    zeit_ns: tuple[int, ...]

    def __len__(self) -> int:
        return len(self.zeit_ns)


def zeiten_lesen(text: str) -> Zeiten:
    leser = csv.reader(io.StringIO(text))
    kopf = next(leser, None)
    if kopf != ["bild", "zeit_ns"]:
        raise ProtokollFehler(f"Zeiten-CSV: Kopf {kopf!r}, erwartet ['bild', 'zeit_ns']")
    werte = []
    for nr, zeile in enumerate(leser):
        if not zeile:
            continue
        if len(zeile) != 2 or int(zeile[0]) != nr:
            raise ProtokollFehler(f"Zeiten-CSV: Zeile {nr + 2} ist {zeile!r}")
        werte.append(int(zeile[1]))
    return Zeiten(tuple(werte))


def zeiten_schreiben(zeit_ns: list[int] | tuple[int, ...]) -> str:
    puffer = io.StringIO()
    puffer.write("bild,zeit_ns\n")
    for nr, t in enumerate(zeit_ns):
        puffer.write(f"{nr},{int(t)}\n")
    return puffer.getvalue()
