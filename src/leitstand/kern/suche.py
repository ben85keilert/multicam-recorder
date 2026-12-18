"""Agenten im Netz finden (mDNS/DNS-SD, `_multicam._tcp.local.`), python-zeroconf (LGPL)."""

from __future__ import annotations

import socket
from dataclasses import dataclass
from typing import Callable

from zeroconf import IPVersion, ServiceBrowser, ServiceInfo, ServiceStateChange, Zeroconf

from . import protokoll


@dataclass(frozen=True)
class Fund:
    name: str
    host: str
    port: int
    udp_port: int | None
    protokoll: str | None
    kennung: str | None = None      # TXT `id` ab Protokoll 2: bleibt, wenn sich die Adresse ändert


class Suche:
    """Sucht dauernd; `gefunden(fund)` und `verloren(dienstname)` kommen aus einem Hintergrundfaden."""

    def __init__(self, gefunden: Callable[[Fund], None], verloren: Callable[[str], None] | None = None):
        self._gefunden = gefunden
        self._verloren = verloren
        self._zc = Zeroconf(ip_version=IPVersion.V4Only)
        self._browser = ServiceBrowser(self._zc, protokoll.DIENST, handlers=[self._aenderung])

    def _aenderung(self, zeroconf: Zeroconf, service_type: str, name: str,
                   state_change: ServiceStateChange) -> None:
        if state_change is ServiceStateChange.Removed:
            if self._verloren:
                self._verloren(name)
            return
        info = zeroconf.get_service_info(service_type, name, timeout=2000)
        if info is None or not info.parsed_addresses(IPVersion.V4Only):
            return
        txt = {k.decode(): (v.decode() if v else "") for k, v in info.properties.items()}
        udp = txt.get("udp")
        self._gefunden(Fund(name=txt.get("name") or name.split(".")[0],
                            host=info.parsed_addresses(IPVersion.V4Only)[0], port=info.port,
                            udp_port=int(udp) if udp and udp.isdigit() else None,
                            protokoll=txt.get("v"), kennung=txt.get("id") or None))

    def beenden(self) -> None:
        self._browser.cancel()
        self._zc.close()


def _eigene_adresse() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))  # kein Paket geht hinaus; wählt nur die Schnittstelle
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def ankuendigen(name: str, http_port: int, udp_port: int, kennung: str | None = None,
                nummer: int = protokoll.PROTOKOLL) -> Callable[[], None]:
    """Kündigt einen Agenten an (für die Attrappe). Gibt eine Funktion zum Zurückziehen zurück."""
    zc = Zeroconf(ip_version=IPVersion.V4Only)
    dienst = ServiceInfo(
        protokoll.DIENST,
        f"{name.replace('.', '_')}.{protokoll.DIENST}",
        addresses=[socket.inet_aton(_eigene_adresse())],
        port=http_port,
        properties={"v": str(nummer), "name": name, "udp": str(udp_port),
                    **({"id": kennung} if kennung else {})},
    )
    zc.register_service(dienst)

    def zurueckziehen() -> None:
        zc.unregister_service(dienst)
        zc.close()

    return zurueckziehen
