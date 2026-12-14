# multicam-recorder

Aufnahmen mit mehreren Kameras zugleich — Webcams am Rechner und Android-Handys im eigenen
WLAN —, gesteuert von einem Leitstand unter Linux oder Windows, **offline**. Die Videos landen
mit der Zeit jedes Bildes beim Leitstand und werden auf ein gemeinsames Bildraster
zugeschnitten, so dass Pose2Sim sie ohne eigenen Abgleich nehmen kann.

**Privat.** Öffentlich erst, wenn es unkritisch ist (Ben, 14.12.2026). Herkunft und
Begründung: Machbarkeitsanalyse in simulation-research, `mocap/mehrkamera/machbarkeit-app.md`.
Plan und Stand: [`docs/plan.md`](docs/plan.md).

## Teile

| Ordner | Was |
|---|---|
| `protokoll/` | Vertrag zwischen Leitgerät und Kamera-Agent, Beispielnachrichten für alle Seiten |
| `src/leitstand/kern/` | Leitlogik ohne Oberfläche: Uhr, Agenten, Webcams, Ablauf, Prüfen, Zuschnitt, Attrappe |
| `src/leitstand/oberflaeche/` | Fenster (PySide6) |
| `android/` | Kamera-Agent für Android (Kotlin, Camera2) |
| `tests/` | Prüfungen mit Testbildern und Attrappen, ohne Kamera und ohne Handy |

## Befehle

```bash
uv sync                                         # .venv (Python 3.12)
uv run leitstand                                # Fenster
uv run python -m leitstand.kern.attrappe        # Attrappe eines Handys (zweites Terminal)
uv run pytest                                   # Prüfungen
git config core.hooksPath .githooks             # einmal nach dem Klonen: Hook gegen Videos im Repo
```

Android: [`android/README.md`](android/README.md).

## Was nie ins Repo kommt

Videos, Zeiten je Bild, Bewegungsdaten (`.trc`, `.c3d`, `.mot`) und Schlüssel — weder von Ben
(Gesicht) noch von anderen Personen. `.gitignore` und der Hook in `.githooks/pre-commit` halten sie
draußen; Tests erzeugen ihre Bilder selbst. Die Ablage der Aufnahmen liegt außerhalb des
Repos (Vorgabe: `~/Videos/multicam-recorder`).
