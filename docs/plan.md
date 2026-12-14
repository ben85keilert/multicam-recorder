# Plan

Grundlage: Machbarkeitsanalyse in simulation-research,
`mocap/mehrkamera/machbarkeit-app.md` (Stand 14.12.2026). Hier steht, was davon gebaut wird, in
welcher Reihenfolge und wie weit es ist.

## Entscheidungen

| Was | Entscheidung | Wer, wann |
|---|---|---|
| Geräte | Webcams und Android; iPhone zurückgestellt (Weg C) | Ben, 14.12.2026 |
| Handy-App | ganz in Kotlin (Camera2), auch die Rolle Leitgerät; kein Flet | Ben, 14.12.2026 („ja, (a) als entschieden eintragen“) |
| Leitstand | Python 3.12, PySide6 (LGPL), OpenCV, python-zeroconf (LGPL) | Machbarkeit, Abschnitt 4.1; Ben kennt PySide6 |
| Repo | `multicam-recorder`, privat; öffentlich erst, wenn unkritisch | Ben, 14.12.2026 |
| Uhr | Das Leitgerät misst den Versatz zum Agenten, der Agent rechnet nichts um | Claude, 14.12.2026, `protokoll/vertrag.md` (*Deutung*: Agent bleibt klein, Leitlogik einmal je Leitgerät) |
| Ablage | `roh/` unverändert, `videos/` auf ein gemeinsames Raster zugeschnitten (Pose2Sim) | Claude, 14.12.2026, `protokoll/vertrag.md` |

## Schritte

| Schritt | Inhalt | Stand |
|---|---|---|
| **M0 Proben ohne Code** | Blackmagic Camera auf Pixel 10 und Handy 2: REST vom Rechner, Handy als Controller, feste Bildrate, wohin die Dateien gehen; Geräteliste | **offen, Ben am Gerät.** Entscheidet nur noch über M6 (eigene Leitrolle auf dem Handy oder Blackmagic); M1 und M2 hängen nicht mehr daran |
| **M1 Leitstand + Webcams + Einsammeln** | Protokoll, Kern ohne Oberfläche, Webcams mit festen Reglern, Uhrenabgleich, Einsammeln, Prüfen, Zuschnitt, Fenster | **gebaut 14.12.2026**, an der Laptop-Kamera und mit Attrappen geprüft (unten). Offen: zweite Webcam (USB), Windows |
| **M2 Android-Agent** | Kotlin-App: Camera2 mit fester Bildrate, Fokus und Belichtung gesperrt, Stabilisierung und Ton aus; Zeit je Bild; UDP-Uhr; HTTP; mDNS; Vordergrunddienst; Speicher nur in der App | **gebaut 14.12.2026, läuft am Pixel 10:** 30 s in 1920 × 1080 mit 30 Bilder/s, 850 Bilder ohne Lücke, Bildzahl im Video = Zeiten. Handy 2 (Xiaomi 21081111RG, Android 14) am 14.12.2026 abends: 901 Bilder ohne Lücke, 30,016 Bilder/s. Punkt 8 mit beiden Handys bestanden (22:16). Punkt 6 (gesperrt) und 9 (aufgeräumt) an beiden bestanden. Punkt 10: Bildrate hält im Dunkeln, aber Bild schwarz, Pixel nur ISO 537 (offen, `android/README.md`) |
| **M3 iPhone** | zurückgestellt (Weg C) | — |
| **M4 Auswertung im Leitstand** | Sports2D/Pose2Sim aus dem Leitstand starten, Bericht je Aufnahme | offen; braucht erst echte Aufnahmen aus M1/M2 |
| **M6 Handy als Leitgerät** | Rolle Leitgerät in der Kotlin-App (LocalOnlyHotspot, Leitlogik gegen dieselben Beispiele) | offen; nur, wenn Blackmagic Camera (M0) es nicht leistet |

## Was Ben als Nächstes tun kann

1. **Leitstand ausprobieren:** `uv run leitstand`, „Webcams suchen“, „Einstellen“, „Start“,
   ein paar Sekunden, „Stopp“. Ohne Handy mit der Attrappe:
   `uv run python -m leitstand.kern.attrappe` in einem zweiten Terminal.
2. **App aufs Pixel:** `android/README.md` („Bauen und installieren“), dann die Prüfliste dort.
3. **M0** am Pixel 10 und an Handy 2, wenn es da ist.

## Webcam-Probe (14.12.2026, Laptop-Kamera, mit Bens Zustimmung)

Gerät: „Integrated Camera“ (`/dev/video0`; `/dev/video1` ist der Metadaten-Knoten derselben
Kamera). Formate laut `ffmpeg -f v4l2 -list_formats all`: MJPEG und YUYV, höchstens 1280 × 720.

| Befund | Wert | Wie gemessen |
|---|---|---|
| Regler über OpenCV/V4L2 | Belichtung sperrbar (`AUTO_EXPOSURE` 3 → 1, `EXPOSURE` 150), Weißabgleich sperrbar (4600 K), kein Autofokus | `cv2.VideoCapture(0, CAP_V4L2)`, `get`/`set` |
| Zeit je Bild | `CAP_PROP_POS_MSEC` ist die Treiberzeit in CLOCK_MONOTONIC: Abstände wie gemessen, erster Wert ≈ 3 s vor `time.monotonic` nach 90 Bildern | Vergleich mit `time.monotonic_ns()` |
| Abstand der Bilder | Median 32,0 ms, größter 36 ms, **Mittel 33,3 ms** (29,998 Bilder/s) | 3 s Aufnahme über den Leitstand |
| Folge | Bildrate aus dem Mittel rechnen, nicht aus dem Median (der Median ergab 31,2 Bilder/s, das Video lief zu schnell) | berichtigt in `webcam.py`, `pruefen.py` |
| Aufnahme 3 s, 1280 × 720 | 89 Bilder im Video = 89 Zeiten, keine Lücke, Zuschnitt auf 30 Bilder/s mit Rest ≤ 5,4 ms | `aufnahme.json` der Probe; Video danach gelöscht |

## Prüfungen ohne Gerät

- `uv run pytest`: Protokoll gegen die Beispiele, Uhr gegen die Attrappe (Versatz 5 s auf
  < 1 ms getroffen), ganze Aufnahme mit Testbild-Webcam (31,15 Bilder/s, zwei verlorene Bilder)
  und zwei Attrappen (eine mit 200 ppm Drift und 29,9 Bilder/s), Fenster ohne Bildschirm.
- mDNS: Attrappe im WLAN angekündigt, vom Leitstand gefunden, Versatz auf 13 µs getroffen
  (Laufzeit 187 µs, gleicher Rechner).
- Android, auf der JVM (`./gradlew testDebugUnitTest`): Protokoll gegen dieselben Beispiele,
  ganzer Ablauf über den echten HTTP-Server und die echte UDP-Uhr mit Kamera-Attrappe.
- Gegenprobe 14.12.2026 (einmalig, nicht im Repo): Python-`AgentKamera` gegen den
  Kotlin-Agenten auf der JVM — Info, Einstellen, Versatz (5 s auf 6 µs), Start, Zustand
  „wartet“, Stopp, Einsammeln mit Prüfsumme, Löschen.
- Gedrehte Videos (Hochformat vom Handy): erzeugtes Video mit `-display_rotation 90` wird
  hochkant zugeschnitten (`tests/test_zuschnitt.py`).

## Offen

- Zweite Webcam (USB) und Windows: Regelwerte unter MSMF *ungeprüft*.
- adb zum Pixel: per Kabel brach die USB-Anmeldung ab (Kernel: „Cannot enable. Maybe the USB
  cable is bad?“, Fehler -71/-110), `adb pair` über WLAN brach mit „protocol fault“ ab
  (14.12.2026). Installiert wurde über den Browser; ohne adb gibt es kein Logcat.
- Lizenz für die Veröffentlichung (PySide6 LGPL, zeroconf LGPL, OpenCV Apache-2.0 erlauben
  eine freie Lizenz für den eigenen Code) — Bens Entscheidung, erst vor dem Veröffentlichen.
