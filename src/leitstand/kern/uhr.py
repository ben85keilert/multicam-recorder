"""Uhrversatz zwischen Leitgerät und Agent (protokoll/vertrag.md, Abschnitt „Uhr“).

Uhr des Leitgeräts: `time.monotonic_ns()`. Versatz = Zeit des Agenten − Zeit des Leitgeräts.
"""

from __future__ import annotations

import socket
import statistics
import time
from dataclasses import asdict, dataclass

from . import protokoll


def jetzt_ns() -> int:
    """Die Uhr des Leitstands."""
    return time.monotonic_ns()


@dataclass(frozen=True)
class Messung:
    versatz_ns: int          # Agent − Leitgerät
    laufzeit_ns: int         # Median der Laufzeit in der Auswahl
    streuung_ns: int         # größte Abweichung eines gewählten Versatzes vom Median
    zeitpunkt_ns: int        # Uhr des Leitgeräts, Mitte der Messung
    runden: int              # beantwortete Rundläufe
    gewaehlt: int            # davon gewählt (die schnellsten)

    def als_dict(self) -> dict:
        return asdict(self)


class UhrFehler(RuntimeError):
    pass


def messen(host: str, port: int, runden: int = 50, anteil: float = 0.2,
           wartezeit_s: float = 0.2, pause_s: float = 0.005) -> Messung:
    """Misst den Versatz über `runden` UDP-Rundläufe; Median der schnellsten `anteil`."""
    proben: list[tuple[int, int]] = []  # (laufzeit, versatz)
    mitte: list[int] = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(wartezeit_s)
        s.connect((host, port))
        for nummer in range(runden):
            t1 = jetzt_ns()
            s.send(protokoll.udp_anfrage(nummer, t1))
            while True:
                try:
                    paket = s.recv(64)
                except (TimeoutError, socket.timeout):
                    paket = None
                    break
                except ConnectionRefusedError:
                    raise UhrFehler(f"{host}:{port} antwortet nicht auf UDP") from None
                t3 = jetzt_ns()
                try:
                    antwort_nr, t2 = protokoll.udp_lesen(paket)
                except protokoll.ProtokollFehler:
                    continue
                if antwort_nr == nummer:
                    break  # verspätete Antworten früherer Runden überspringen
            if paket is not None:
                proben.append((t3 - t1, t2 - (t1 + t3) // 2))
                mitte.append((t1 + t3) // 2)
            if pause_s:
                time.sleep(pause_s)
    if len(proben) < max(3, runden // 5):
        raise UhrFehler(f"nur {len(proben)} von {runden} Rundläufen beantwortet ({host}:{port})")
    proben.sort()
    n = max(3, int(len(proben) * anteil))
    auswahl = proben[:n]
    versatz = int(statistics.median(v for _, v in auswahl))
    return Messung(
        versatz_ns=versatz,
        laufzeit_ns=int(statistics.median(l for l, _ in auswahl)),
        streuung_ns=max(abs(v - versatz) for _, v in auswahl),
        zeitpunkt_ns=int(statistics.median(mitte)),
        runden=len(proben),
        gewaehlt=n,
    )


@dataclass(frozen=True)
class Umrechnung:
    """Von der Uhr des Agenten auf die des Leitgeräts, mit linearer Drift zwischen zwei Messungen."""

    vorher: Messung
    nachher: Messung | None = None

    def versatz_bei(self, leit_ns: int) -> float:
        v0 = self.vorher.versatz_ns
        if self.nachher is None or self.nachher.zeitpunkt_ns == self.vorher.zeitpunkt_ns:
            return float(v0)
        steigung = (self.nachher.versatz_ns - v0) / (
            self.nachher.zeitpunkt_ns - self.vorher.zeitpunkt_ns)
        return v0 + steigung * (leit_ns - self.vorher.zeitpunkt_ns)

    def drift_ppm(self) -> float | None:
        if self.nachher is None or self.nachher.zeitpunkt_ns == self.vorher.zeitpunkt_ns:
            return None
        return 1e6 * (self.nachher.versatz_ns - self.vorher.versatz_ns) / (
            self.nachher.zeitpunkt_ns - self.vorher.zeitpunkt_ns)

    def zum_agenten(self, leit_ns: int) -> int:
        return int(round(leit_ns + self.versatz_bei(leit_ns)))

    def zum_leitgeraet(self, agent_ns: int) -> int:
        # t = a − v(t); v ändert sich um ppm, zwei Schritte reichen auf unter 1 ns
        t = agent_ns - self.versatz_bei(agent_ns - self.vorher.versatz_ns)
        t = agent_ns - self.versatz_bei(t)
        return int(round(t))
