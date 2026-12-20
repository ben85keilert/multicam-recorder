import os
import tempfile
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# Kopplungen der Tests nie in die Einstellungen des Benutzers
os.environ["MULTICAM_KOPPLUNGEN"] = str(Path(tempfile.mkdtemp(prefix="multicam-test-")) / "kopplungen.json")

BEISPIELE = Path(__file__).resolve().parents[1] / "protokoll" / "beispiele"


@pytest.fixture(autouse=True)
def eigene_geraeteliste(tmp_path, monkeypatch):
    """Gemerkte Handys je Prüfung getrennt und nie in den Einstellungen des Benutzers."""
    monkeypatch.setenv("MULTICAM_GERAETE", str(tmp_path / "geraete.json"))


@pytest.fixture
def beispiele() -> Path:
    return BEISPIELE


@pytest.fixture
def attrappe(tmp_path):
    from leitstand.kern.attrappe import Attrappe

    a = Attrappe(tmp_path / "geraet", name="Attrappe", versatz_s=5.0).starten()
    gekoppelt(a)
    yield a
    a.beenden()


def gekoppelt(attrappe):
    """Trägt die Attrappe als schon gekoppelt ein, so wie nach der Eingabe ihres Codes im Leitstand."""
    from leitstand.kern.kopplung import Kopplungen

    Kopplungen().merken(attrappe.kennung, attrappe.name, attrappe.fingerabdruck, attrappe.code)
    return attrappe
