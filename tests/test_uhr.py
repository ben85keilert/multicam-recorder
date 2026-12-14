from leitstand.kern import uhr


def test_versatz_der_attrappe(attrappe):
    m = uhr.messen("127.0.0.1", attrappe.udp_port)
    assert abs(m.versatz_ns - 5_000_000_000) < 1_000_000  # < 1 ms auf demselben Rechner
    assert m.runden == 50 and m.gewaehlt == 10


def _messung(versatz, zeitpunkt):
    return uhr.Messung(versatz, 0, 0, zeitpunkt, 50, 10)


def test_umrechnung_mit_drift():
    # 100 ppm Drift: in 10 s wächst der Versatz um 1 ms
    u = uhr.Umrechnung(_messung(5_000_000_000, 0), _messung(5_001_000_000, 10_000_000_000))
    assert abs(u.drift_ppm() - 100) < 1e-9
    for leit in (0, 3_000_000_000, 10_000_000_000, 20_000_000_000):
        agent = u.zum_agenten(leit)
        assert abs(u.zum_leitgeraet(agent) - leit) <= 1


def test_umrechnung_ohne_nachher():
    u = uhr.Umrechnung(_messung(-42, 0))
    assert u.zum_agenten(1000) == 958
    assert u.zum_leitgeraet(958) == 1000
    assert u.drift_ppm() is None
