import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

BEISPIELE = Path(__file__).resolve().parents[1] / "protokoll" / "beispiele"


@pytest.fixture
def beispiele() -> Path:
    return BEISPIELE


@pytest.fixture
def attrappe(tmp_path):
    from leitstand.kern.attrappe import Attrappe

    a = Attrappe(tmp_path / "geraet", name="Attrappe", versatz_s=5.0).starten()
    yield a
    a.beenden()
