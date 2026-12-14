import numpy as np

from leitstand.kern import versatz


def test_versatz_findet_verschiebung():
    rng = np.random.default_rng(1)
    a = rng.random(300)
    a[100:106] += 5  # ein Ereignis
    b = np.roll(a, 2)  # b zeigt alles 2 Bilder später
    v, r = versatz.versatz(a, b)
    assert abs(v - 2) < 0.3 and r > 0.9
    v, _ = versatz.versatz(b, a)
    assert abs(v + 2) < 0.3
