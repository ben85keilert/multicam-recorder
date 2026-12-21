# multicam-recorder

Aufnahmen mit mehreren Kameras zugleich — Webcams am Rechner und Android-Handys im eigenen
WLAN —, gesteuert von einem Leitstand unter Linux oder Windows, **offline**. Die Videos landen
mit der Zeit jedes Bildes beim Leitstand und werden auf ein gemeinsames Bildraster
zugeschnitten, so dass Pose2Sim sie ohne eigenen Abgleich nehmen kann.

**Öffentlich** (Ben, 16.12.2026). Herkunft und
Begründung: Machbarkeitsanalyse in simulation-research, `mocap/mehrkamera/machbarkeit-app.md`.
Plan und Stand: [`docs/plan.md`](docs/plan.md).

## Teile

| Ordner | Was |
|---|---|
| `protokoll/` | Vertrag zwischen Leitgerät und Kamera-Agent, Beispielnachrichten für alle Seiten |
| `src/leitstand/kern/` | Leitlogik ohne Oberfläche: Uhr, Agenten, Webcams, Ablauf, Prüfen, Zuschnitt, Kalibrieren, Orte (Fokus, Optik und Lage je Aufnahmeort), Attrappe |
| `docs/tafeln/` | Vorlagen zum Ausdrucken für das Kalibrieren (A4, in 100 %); Anleitung: [`docs/kalibrieren.md`](docs/kalibrieren.md) |
| `docs/fotografie/` | Tutorial zu Fotografie und Video mit dem Handy: was die Einstellungen bewirken, mit Zahlen für die beiden Handys; Einstieg: [`docs/fotografie/README.md`](docs/fotografie/README.md) |
| `src/leitstand/oberflaeche/` | Fenster (PySide6) |
| `android/` | Kamera-Agent für Android (Kotlin, Camera2) |
| `tests/` | Prüfungen mit Testbildern und Attrappen, ohne Kamera und ohne Handy |

## Befehle

```bash
uv sync                                         # .venv (Python 3.12)
uv run leitstand                                # Fenster
uv run python -m leitstand.kern.attrappe        # Attrappe eines Handys (zweites Terminal)
uv run pytest                                   # Prüfungen
# Kalibrieren geht im Fenster („Kalibrieren …“ neben dem Ort); von Hand aus einer Aufnahme:
uv run python -m leitstand.kern.kalibrieren optik <Aufnahme>   # Optik je Handy aus einem Video der Tafel
uv run python -m leitstand.kern.kalibrieren lage <Aufnahme>    # Lage der Kameras aus einem Video der Blätter
uv run python -m leitstand.kern.kalibrieren boden <Aufnahme>   # Boden der letzten Lage des Orts nachtragen
uv run python -m leitstand.kern.kalibrieren zuordnen <Aufnahme>   # einer Aufnahme die Lage ihres Orts geben (sonst von selbst)
git config core.hooksPath .githooks             # einmal nach dem Klonen: Hook gegen Videos im Repo
```

Android: [`android/README.md`](android/README.md).

## Handys koppeln

Die App zeigt einen Kopplungscode (16 Zeichen). Findet der Leitstand ein Handy zum ersten Mal,
wartet es unter „Koppeln …“; dort den Code eingeben. Danach ist die Verbindung verschlüsselt,
und der Leitstand erkennt das Handy an seinem Zertifikat wieder, auch unter neuer Adresse.
Gemerkt wird das in `~/.config/multicam-recorder/kopplungen.json`, nur für den Benutzer lesbar
und außerhalb des Repos. Meldet sich ein Handy mit anderem Zertifikat (App neu eingerichtet),
fragt der Leitstand den Code neu ab. Einzelheiten: [`protokoll/vertrag.md`](protokoll/vertrag.md),
„Sicherheit“. Stand 18.12.2026: an der Attrappe und auf der JVM geprüft, an keinem Handy.

## Was nie ins Repo kommt

Videos, Zeiten je Bild, Bewegungsdaten (`.trc`, `.c3d`, `.mot`) und Schlüssel — weder von Ben
(Gesicht) noch von anderen Personen. `.gitignore` und der Hook in `.githooks/pre-commit` halten sie
draußen; Tests erzeugen ihre Bilder selbst. Die Ablage der Aufnahmen liegt außerhalb des
Repos (Vorgabe: `~/Videos/multicam-recorder`).

## Lizenz

[AGPL-3.0](LICENSE). Nutzen, ändern und weitergeben ist frei, auch in der eigenen Praxis oder
für den Eigenbedarf. Wer Leitstand oder Kamera-Agent in ein Produkt einbaut oder als Dienst
betreibt, muss dessen Quelltext unter der AGPL offenlegen; wer das nicht möchte, braucht eine
kommerzielle Lizenz des Projektinhabers (auf Anfrage). Beiträge unterliegen der CLA in
[CONTRIBUTING.md](CONTRIBUTING.md), die dem Projektinhaber diese Dual-Lizenzierung offenhält.
