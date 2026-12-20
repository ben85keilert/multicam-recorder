# Plan

Grundlage: Machbarkeitsanalyse in simulation-research,
`mocap/mehrkamera/machbarkeit-app.md` (Stand 14.12.2026). Hier steht, was davon gebaut wird, in
welcher Reihenfolge und wie weit es ist.

## Ziele (Ben, 16.12.2026)

Wofür das Repo am Ende gebraucht wird, und wo jedes Ziel gebaut wird. Dieses Repo liefert die
Aufnahme und den Schritt bis zur `.trc`; die Figur und alles in Blender liegen in
simulation-research (`mocap/README.md`).

| # | Ziel | Wo | Stand 16.12.2026 | Was fehlt |
|---|---|---|---|---|
| 1 | Videoaufnahme aus mehreren Perspektiven | hier, M1/M2 | zwei Handys + Laptop-Kamera gleichzeitig, im selben Bild (Prüfliste 8) | **Kalibrierung** (M4a), Fokus fest vorgeben, wenig Licht (Prüfliste 10) |
| 2 | Bewegung in eine Blender-Datei | hier M4b bis `.trc`, dann simulation-research `mocap/trc_nach_blender.py` | Weg geht für Sports2D (2D, zwei getrennte Aufnahmen, 02.12.2026); Pose2Sim noch nie mit echten Daten gelaufen | erste Qigong-Bewegung durch Pose2Sim; im Skript Beine, Becken, Drehung des Unterarms (`arm_drei`) |
| 3 | Bessere Erkennung — eigenes Deep-Learning-Modell? | erst messen, dann entscheiden (unten) | Erkennung ist schon ein Netz (RTMPose über rtmlib, `mode = 'balanced'`) | Messung, wo der Fehler liegt |
| 4 | Figur (Mesh) anpassen, damit die Bewegung besser aussieht | simulation-research `figur/`, `vorlage/` | Kostentafel dort („Was ein Umbau der Figur kosten würde“) | erst an einer echten 3D-Bewegung sehen, wo die Figur bricht |
| 5 | Erklärvideos aus Bens Bewegungen | simulation-research (Blender, Faceit) + hier M7 | Rendern geht, ohne Gesicht und Finger | **Ton** (die Agenten nehmen bewusst keinen auf), Nahkamera fürs Gesicht, jedes Bild statt Schlüsselhaltungen |

**Zu Ziel 3, eigenes Modell** (*Deutung*, nichts gemessen): Jetzt nicht. Ein Netz von Grund auf
braucht zehntausende beschriftete Bilder und eine Grafikkarte; der Rechner hat eine Intel UHD 620
(simulation-research `mocap/README.md`, „Der Rechner“). Die größeren Hebel kommen vorher und
kosten nur Einstellungen: Kalibrierung, eine dritte und vierte Kamera, die Hände größer im Bild,
`mode = 'performance'` statt `'balanced'` (Pose2Sim 0.10.50, `Config.toml` Zeile 58, in
`~/.venvs/mocap`), Filter und die Knochenlängen aus OpenSim. Danach die Frage neu stellen, mit
Zahlen: Rückprojektionsfehler je Punkt aus der Triangulation, Streuung bei fünf Wiederholungen
derselben Bewegung. Lohnen könnte sich später ein **Nachtrainieren an den eigenen Aufnahmen**:
Die triangulierten 3D-Punkte, in jede Kamera zurückgerechnet, sind Beschriftungen, die nichts
kosten („Multiview Bootstrapping“ für Hände, Simon u. a. 2017 — *aus dem Gedächtnis, ungeprüft*).
Das passt zu Bens PyTorch-Kurs und gäbe Gewichte mit klarer Herkunft (Lizenzfrage `Body_with_feet`,
simulation-research `mocap/README.md`, „Zweiter Durchgang“). Rechenzeit auf der CPU *ungeprüft*.

**Zu Ziel 4:** „Video-Mesh“ hier gelesen als die eigene Figur. Gemeint sein könnten auch Verfahren,
die aus dem Video gleich ein Körper-Mesh schätzen (GVHMR, WHAM): die sind verworfen (SMPL-Lizenz
nicht kommerziell, brauchen NVIDIA; simulation-research `mocap/README.md`, „Entschieden“ 3).

## Entscheidungen

| Was | Entscheidung | Wer, wann |
|---|---|---|
| Geräte | Webcams und Android; iPhone zurückgestellt (Weg C) | Ben, 14.12.2026 |
| Handy-App | ganz in Kotlin (Camera2), auch die Rolle Leitgerät; kein Flet | Ben, 14.12.2026 („ja, (a) als entschieden eintragen“) |
| Leitstand | Python 3.12, PySide6 (LGPL), OpenCV, python-zeroconf (LGPL) | Machbarkeit, Abschnitt 4.1; Ben kennt PySide6 |
| Repo | `multicam-recorder`, öffentlich; vorher Verlauf bereinigt (Mail von GitHub statt der eigenen, Paket `io.github.ben85keilert.multicam`) | Ben, 14.12.2026 (privat), 16.12.2026 (öffentlich) |
| Uhr | Das Leitgerät misst den Versatz zum Agenten, der Agent rechnet nichts um | Claude, 14.12.2026, `protokoll/vertrag.md` (*Deutung*: Agent bleibt klein, Leitlogik einmal je Leitgerät) |
| Updates der App | holt Releases selbst von GitHub (öffentliches Repo, ohne Token), installiert über den PackageInstaller; ein Release stößt `android/veroeffentlichen.sh` an (Tag); gebaut und signiert wird auf GitHub (`.github/workflows/app-release.yml`), nur bei einem Tag, nie bei einem Push. Eigener Schlüssel `~/.android/multicam-agent.jks`, dafür als Secrets im Repo | Ben, 16.12.2026 (Wunsch), Weg A nach dem Veröffentlichen des Repos; Bau auf GitHub: Ben, 18.12.2026 („richte den Git built nach release an“); `android/README.md`, „Aktualisieren“ |
| Ablage | `roh/` unverändert, `videos/` auf ein gemeinsames Raster zugeschnitten (Pose2Sim) | Claude, 14.12.2026, `protokoll/vertrag.md` |
| Lage der Kameras | Blatt durch den Raum tragen (kein Ausmessen und Anklicken), weil an wechselnden Orten und draußen aufgenommen wird; auf A4, darum ein großer Code statt Schachbrett (Simulation 17.12.2026 in `kern/tafel.py`: Schachbrett auf A4 bis etwa 2 m erkannt, ein Code bis 4–5 m; an keinem Handy geprüft) | Ben, 17.12.2026 („Weg 3 wäre gut, aber geht das mit einem A4 Blatt?“); Bauweise Claude |
| Fokus und Optik an mehreren Orten | Orte mit Namen: je Ort eigener Fokus, eigene Optik, eigene Lagen; im Fenster wird der Ort vor der Aufnahme gewählt. Anlass: im Büro 1–1,5 m Abstand, im Raum 3–4 m; ein gemerkter Fokus je Handy passt nicht für beides. Verworfen: ein mittlerer Fokus für alle Orte (*ungeprüft*, ob dann beides scharf genug wäre) | Ben, 17.12.2026 („ja, bau A“) |
| Schutz der Handys im WLAN | Protokoll 2: verschlüsselt (TLS mit einem Zertifikat, das die App selbst erzeugt; der Leitstand merkt sich den Fingerabdruck) und Kopplung über einen Code, den die App zeigt. Ohne Code geht nur `info`. Die alte App (Protokoll 1) bedient der Leitstand weiter und meldet sie als ungesichert | Ben, 18.12.2026 („mach gleich B“); Bauweise mit Kopplungscode Claude, `protokoll/vertrag.md`, „Sicherheit“ |
| Video-Codec | H.264 bleibt, die Datenrate ist wählbar (20 oder 10 Mbit/s). HEVC nicht: Leitstand, Prüfung und Zuschnitt lesen es zwar (Probe 18.12.2026: ffmpeg 8.1.4, OpenCV 5.1.0, erzeugtes Testvideo), aber zur Wirkung auf die Posenschätzung gibt es nur Zahlen für H.264 (Hardy u. a. 2026, CVBW-Workshop, Volltext gelesen, https://cvbw2026.github.io/assets/papers/4.pdf: Pose2Sim mit RTMPose, QP 21/26/34, Kompression mit dem kleinsten Einfluss, Bildrate mit dem größten) | Ben, 18.12.2026 („Falls das zu Qualitätsverlusten … führt, lieber bei H.264 bleiben“, „Baue auch alle deine übrigen Empfehlungen ein“) |
| Draußen, ohne Rechner | vorerst nicht; grundsätzlich draußen aufnehmen können. Erst der Laptop draußen (M6a), das Handy als Leitgerät (M6) bleibt zurückgestellt | Ben, 16.12.2026 („ersteinmal nicht, grundsätzlich möchte ich aber draußen aufnehmen können“) |

## Schritte

| Schritt | Inhalt | Stand |
|---|---|---|
| **M0 Proben ohne Code** | Blackmagic Camera auf Pixel 10 und Handy 2: REST vom Rechner, Handy als Controller, feste Bildrate, wohin die Dateien gehen; Geräteliste | **offen, Ben am Gerät.** Entscheidet nur noch über M6 (eigene Leitrolle auf dem Handy oder Blackmagic); M1 und M2 hängen nicht mehr daran |
| **M1 Leitstand + Webcams + Einsammeln** | Protokoll, Kern ohne Oberfläche, Webcams mit festen Reglern, Uhrenabgleich, Einsammeln, Prüfen, Zuschnitt, Fenster | **gebaut 14.12.2026**, an der Laptop-Kamera und mit Attrappen geprüft (unten). Offen: zweite Webcam (USB), Windows |
| **M2 Android-Agent** | Kotlin-App: Camera2 mit fester Bildrate, Fokus und Belichtung gesperrt, Stabilisierung und Ton aus; Zeit je Bild; UDP-Uhr; HTTP; mDNS; Vordergrunddienst; Speicher nur in der App | **gebaut 14.12.2026, läuft am Pixel 10:** 30 s in 1920 × 1080 mit 30 Bilder/s, 850 Bilder ohne Lücke, Bildzahl im Video = Zeiten. Handy 2 (Xiaomi 21081111RG, Android 14) am 14.12.2026 abends: 901 Bilder ohne Lücke, 30,016 Bilder/s. Punkt 8 mit beiden Handys bestanden (22:16). Punkt 6 (gesperrt) und 9 (aufgeräumt) an beiden bestanden. Punkt 10: Bildrate hält im Dunkeln, aber Bild schwarz, Pixel nur ISO 537 (offen, `android/README.md`) |
| **M3 iPhone** | zurückgestellt (Weg C) | — |
| **M2b Agent fertig für Pose2Sim** (neu 16.12.2026) | Fokus fest auf einen vorgegebenen Wert (`fokus: "fest"`, bisher nur `"messen_dann_fest"`); wenig Licht (Prüfliste 10); Wahl der Kamera im Fenster | **Fokus fest und Boost im Dunkeln gebaut 16.12.2026**, nur auf der JVM und mit Attrappe geprüft; am Gerät offen: Prüfliste 10 und 11 (`android/README.md`). Wahl der Kamera offen. *Deutung:* Die Optik wird je Handy einmal kalibriert; ändert sich der Fokus von Sitzung zu Sitzung, ändert sich die Brennweite ein wenig mit, und die Kalibrierung passt nicht mehr. Darum vor M4a |
| **M4a Kalibrieren** (neu 16.12.2026) | Optik je Handy und Ort einmal (ChArUco-Tafel auf A4 vor der Kamera bewegen), Lage der Kameras bei jedem Aufbau: ein A4-Blatt mit einem großen Code durch den Raum tragen, alle Kameras filmen gleichzeitig; ein zweites Blatt liegt an drei Stellen am Boden (Nullpunkt, Senkrechte). Ergebnis je Aufnahme: `calibration/Calib_multicam.toml` im Format von Pose2Sim und `kalibrierung.json` mit den Fehlern. Orte mit Namen: Fokus, Optik und Lagen liegen je Ort in `<Ablage>/orte/<Ort>/`; jede Aufnahme bekommt die letzte Lage ihres Orts, die vor ihr aufgenommen wurde | **Rechnung gebaut 17.12.2026, nur an künstlichen Daten geprüft** (`src/leitstand/kern/tafel.py`, `kalibrieren.py`, `tests/test_tafel.py`, `tests/test_kalibrieren.py`); Vorlagen zum Drucken in `docs/tafeln/`. Orte gebaut 17.12.2026 (`kern/orte.py`, `tests/test_orte.py`; Auswahl im Fenster, Zuordnen beim Einsammeln und nach dem Rechnen einer Lage), ebenfalls nur an Attrappen und künstlichen Daten geprüft. **Kalibrierfenster gebaut 20.12.2026** (Ben: „bau das Kalibrierfenster mit den kurzen Aufnahmen“; `oberflaeche/kalibrierfenster.py`, `tests/test_kalibrierfenster.py`): ein Knopf je Schritt (Fokus, Optik je Kamera, Lage, Boden), dahinter je eine kurze Aufnahme, die geholt, gerechnet und gelöscht wird; der Boden ist ein eigener Schritt nach der Lage (`boden_aus_aufnahme`); der Stand je Ort steht im Hauptfenster, sperrt aber nichts (Ben, 20.12.2026: Aufnahmen zur Dokumentation ohne Digitalisierung sollen weiter gehen). Verworfen: aus den Vorschaubildern rechnen, ohne Video (kleiner, ohne Zeit je Bild; für die Lage nicht brauchbar). Nur mit Attrappen und gezeichneten Videos geprüft. Von der Kommandozeile geht es weiter (README). An echten Aufnahmen offen: Prüfliste 14 und 15 (`android/README.md`); *ungemessen*, wie lange ein Schritt an den Handys vom Ende der Aufnahme bis zum Ergebnis braucht. Offen auch: Ausgleich über alle Kameras zugleich (bisher Paare verkettet); Optik aus der Lage-Aufnahme nachbessern, falls die Tafel nah vor der Kamera bei festem Fokus zu unscharf ist (*ungeprüft*). Pose2Sim 0.10.50 selbst kann für die Lage nur `'scene'` (Punkte anklicken), `'chess_static'` und `'charuco_static'` (`Config.toml` Zeile 166 in `~/.venvs/mocap`); die bewegte Tafel ist dort `NotImplementedError` (`calibration.py` Zeile 914) |
| **M4b Auswertung im Leitstand** | Pose2Sim (und Sports2D für eine Kamera) aus dem Leitstand starten: Projektordner mit `Config.toml` (`frame_rate` fest, Abgleich aus, weil die Videos schon auf einem Raster liegen), Bericht je Aufnahme | offen. Pose2Sim 0.10.50 und OpenSim 4.6 liegen schon in `~/.venvs/mocap` (`ls site-packages`, 16.12.2026); der Leitstand ruft es dort als eigenen Prozess auf |
| **M6 Handy als Leitgerät** | Rolle Leitgerät in der Kotlin-App (LocalOnlyHotspot, Leitlogik gegen dieselben Beispiele) | **zurückgestellt** (Ben, 16.12.2026: vorerst keine Aufnahmen ohne Rechner). Wieder aufnehmen, wenn draußen ohne Laptop gefilmt werden soll und Blackmagic Camera (M0) es nicht leistet. 2–4 Sitzungen (Machbarkeit, Abschnitt 8, *Augenmaß*) |
| **M6a Draußen mit dem Laptop** (neu 16.12.2026) | Ohne Router: der Laptop öffnet selbst ein WLAN (`nmcli device wifi hotspot`, NetworkManager 1.56.1; die WLAN-Karte kann den Modus `AP` laut `iw list`), oder ein Handy öffnet einen Hotspot und Laptop wie zweites Handy treten bei. Prüfen: findet mDNS die Handys darin, bleibt das WLAN ohne Internet verbunden, wenn Mobilfunk an ist (Machbarkeit, Abschnitt 10), läuft der Akku des Laptops eine Sitzung lang | offen; *ungeprüft*, ob es ohne Änderung am Code geht. Eine Probe, kein Bau. Licht ist draußen kein Problem (Prüfliste 10), eher Gegenlicht und wechselnde Sonne bei gesperrter Belichtung |
| **M7 Ton und Gesicht** (neu 16.12.2026) | Für Erklärvideos: Ton am Leitgerät mit Zeit (Mikrofon des Laptops, gegen dieselbe Uhr), dritte Kamera nah am Gesicht für Face Landmark Link → Faceit | offen; erst, wenn Erklärvideos anstehen |

## Reihenfolge ab 16.12.2026 (Vorschlag, von Ben nicht entschieden)

Leitgedanke: zuerst **eine** Qigong-Bewegung ganz durch die Kette bis in Blender (Ziele 1 und 2),
mit dem Laptop als Leitgerät, das schon läuft. Erst an diesem Ergebnis zeigt sich, was an
Erkennung (Ziel 3) und Figur (Ziel 4) wirklich fehlt.

1. **M2b:** Prüfliste 10 abschließen, Fokus fest vorgeben (Vertrag + Beispiele + Agent).
2. **M4a:** die drei Vorlagen aus `docs/tafeln/` in 100 % drucken und auf festen Karton kleben;
   im Fenster einen Ort anlegen, dort den Fokus messen und merken, an Pixel und Xiaomi die Optik
   kalibrieren, dann die Lage (Ben am Gerät, Prüfliste 14 und 15). Die Rechnung ist gebaut
   (17.12.2026), das Kalibrierfenster dazu auch (20.12.2026).
3. **Erste echte Aufnahme** nach der Merkliste (simulation-research `mocap/README.md`): vorn und
   45° seitlich, Hüfthöhe, Stativplätze markieren, Lage kalibrieren, eine Qigong-Bewegung.
4. **M4b:** Pose2Sim aus dem Leitstand; `.trc` → `trc_nach_blender.py` (ohne Angleichen, weil
   echtes 3D). Prüfen: Kontrollvideo mit Punkten, Rückprojektionsfehler, Figur in Blender.
5. **Messen:** dieselbe Bewegung 5×, Streuung je Winkel; dritte Kamera dazu (Laptop-Kamera oder
   Tablet), Unterschied ansehen. Daraus die Entscheidung zu Ziel 3.
6. In simulation-research: Übertragung erweitern (Beine, Becken, `arm_drei`), Figur nur dort
   ändern, wo die echte Bewegung es zeigt (Ziel 4).
7. Danach, je nach Bedarf: M6a (Probe draußen mit dem Laptop), M7 (Erklärvideos).
   M6 bleibt zurückgestellt (Ben, 16.12.2026).

**Was Ben unabhängig davon tun kann:** M0 (Blackmagic Camera, eine Sitzung am Gerät) — sie
entscheidet, ob M6 überhaupt gebaut wird.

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
- Kalibrieren (17.12.2026): künstliche Kameras mit bekannter Optik und Lage. Die Optik kommt aus
  60 Lagen der Tafel auf 0,5 % der Brennweite wieder heraus; drei Kameras in rund 3 m, Blatt
  24 s getragen, Ecken mit 0,3 px Rauschen, Kameras um 13 und 21 ms versetzt auslösend: Orte auf
  unter 2 cm, Richtung auf unter 0,4°, Höhe über dem Boden auf unter 1,5 cm. Dazu ein Durchlauf
  mit gezeichneten Videos von der Aufnahme bis zur Datei für Pose2Sim. Erkennbarkeit der Blätter
  nur simuliert: flach liegendes Bodenblatt bei Kamerahöhe 1 m bis 2 m sicher, bei 3 m unsicher.
- Orte (17.12.2026): Fokus je Ort gemerkt und vorgegeben (Attrappe); eine Aufnahme mit zwei
  Attrappen bekommt beim Einsammeln die abgelegte Lage ihres Orts, auch wenn die Handys in
  anderer Reihenfolge stehen; Aufnahmen vor der Lage, an einem anderen Ort, mit anderem Handy
  oder anderer Auflösung bekommen keine; im Fenster: Ort anlegen, wählen, Start erst nach
  „Einstellen“ für den gewählten Ort.
- Kalibrierfenster (20.12.2026, `tests/test_kalibrierfenster.py`, `tests/test_kalibrieren.py`): zwei
  Attrappen schreiben gezeichnete Blätter ins Video (540 × 960). Über die Knöpfe: Fokus messen;
  Optik einer Kamera (endet von selbst nach der Abdeckung im Vorschaubild, Brennweite auf 3 %);
  Lage (beide nehmen auf, ohne neu einzustellen, Zähler aus den Vorschaubildern); Boden über
  „Stopp“ im Hauptfenster (Ebene durch 3 Stellen, Orte der Kameras auf unter 12 cm). Von den
  kurzen Aufnahmen bleibt nichts liegen, weder in der Ablage noch auf den Geräten; eine Aufnahme
  danach bekommt die Kalibrierung und verlangt vorher „Einstellen“. Ein Schritt ohne Tafel im
  Video meldet den Fehler, bleibt offen, und die Aufnahme bleibt nur mit dem Haken „behalten“.
  Boden für sich an Dateien: Lage ohne Bodenblatt, dann Boden, Orte der Kameras auf unter 8 cm;
  ohne Blatt im Bild Fehler, die Lage bleibt. Stand überholt bei anderer Auflösung, neu gemessenem
  Fokus, neu gerechneter Optik. Orte löschen: nicht während der Aufnahme, Aufnahmen bleiben;
  Aufnahme ohne Kalibrierung geht wie zuvor.
- Nach der ersten Probe von Lage und Boden an Handys (20.12.2026, misslungen: `android/README.md`,
  Prüfliste 15): Die Lage beginnt zweimal (Epipolargeometrie und Lage des Blatts vor jeder
  Kamera) und nimmt die bessere Lösung; aus jedem zweiten oder dritten Bild einer guten
  künstlichen Aufnahme kommt derselbe Abstand heraus, vorher einmal 0,45 m statt 2,02 m. Ein
  Blatt, das nur an einem Fleck gesehen wurde, gibt die Warnung „Die Lage ist unsicher“
  (`tests/test_kalibrieren.py`). Abbrechen eines Schritts während Aufnahme, Holen und Rechnung
  und des Zuschnitts im Hauptfenster; eine Attrappe mit schwachem Sensor bekommt beim
  Kalibrieren allein eine längere Belichtung (`tests/test_kalibrierfenster.py`,
  `tests/test_ablauf.py`). Einstellungen je Kamera (Belichtung, Helligkeit, Verstärkung, Fokus)
  über das Fenster, gemerkt in der Geräteliste (`tests/test_kamerafenster.py`); in der App die
  Wahl von Belichtung, ISO und Boost als eigene Funktion (`BelichtungTest`, JVM).
- Blätter schneller suchen (20.12.2026, `kalibrieren.CodeSuche`): Für Lage und Boden wird zuerst um
  die letzte Fundstelle gesucht, im ganzen Bild nur, wenn dort nichts ist, und jedes 15. Bild,
  solange nur eines der beiden Blätter gefunden ist. Mit gezeichneten Bildern (540 × 960,
  `tests/test_kalibrieren.py`): getragenes Blatt mit Sprung und vier verdeckten Bildern in jedem
  Bild wie bei der Suche im ganzen Bild, Ecken auf unter 0,1 px; ein zweites Blatt, das dazukommt,
  fehlt höchstens 14 Bilder. An echten Videos (Laptop, 8 Kerne, OpenCV 5.1.0; Aufnahme
  `2026-12-18_175904_Optik`, Pixel 10 und Xiaomi, 1080 × 1920, in der das Boden-Blatt ruhig im
  Bild lag; Skript nicht im Repo): vorher rund 10 ms je Bild fürs Dekodieren und 17–21 ms fürs
  Suchen; zwei Videos von 73 s zugleich 75 s. Mit der neuen Suche Pixel (Blatt in 620 von 634
  Bildern) 9,0 statt 23,3 s, Xiaomi (310 von 638) 12,4 statt 17,3 s, dieselben Bilder, Ecken
  gleich. Gewonnen wird nur, solange ein Blatt im Bild ist. *Offen:* ein getragenes Blatt in
  3–5 m an echten Aufnahmen (Prüfliste 15, mit „Videos der Schritte behalten“). Nicht gebaut:
  Graubild direkt aus dem Dekoder (6,6 statt 11 ms je Bild, aber OpenCV warnt dabei); niedrigere
  Bildrate (das Umrechnen der zweiten Kamera auf die Zeit der ersten wird ungenauer; *eigene
  Rechnung*, nicht gemessen) oder Bitrate (spart fast nur Übertragung: Dekodieren 2,5 statt
  3,7 ms je Bild bei 5 statt 20 Mbit/s, am mit x264 neu kodierten Xiaomi-Video).
- Gedrehte Videos (Hochformat vom Handy): erzeugtes Video mit `-display_rotation 90` wird
  hochkant zugeschnitten (`tests/test_zuschnitt.py`).
- Fenster (18.12.2026, `tests/test_oberflaeche.py`, Attrappe und Testbild, ohne Bildschirm):
  Protokoll in Abschnitten mit Datum und Uhrzeit; die Zeile über dem Protokoll nennt, was im
  Hintergrund läuft, mit Fortschritt und Dauer; abgewählte Kamera zeigt kein Bild und bekommt
  keine Anfragen, die Webcam wird freigegeben und verlangt danach „Einstellen“; Schließen während
  des Einsammelns wartet, bis es fertig ist. Anlass: Am 18.12.2026 wurde das Fenster während des
  Zuschnitts geschlossen, weil es eingefroren schien; die Aufnahme blieb ohne `aufnahme.json`.
  Gemessen am selben Tag (Attrappe und Testbild, 1920 × 1080, 8 Kerne): Die Ereignisschleife des
  Fensters stockt beim Einsammeln höchstens 50 ms; der Zuschnitt braucht für 120 Bilder ein bis
  zwei Sekunden, für eine Minute Aufnahme mit drei Kameras also grob eine bis anderthalb Minuten
  (*hochgerechnet*).
  An echten Kameras *ungeprüft*.
- Protokoll 2 (18.12.2026, `tests/test_sicherheit.py`, `tests/test_oberflaeche.py`, Attrappe mit
  TLS; die Attrappe lässt ihr Zertifikat von `openssl` erzeugen): ohne Schlüssel nur `info`, sonst
  401; Kopplung mit Code (falscher Code, richtiger Code, Ablage nur für den Benutzer lesbar);
  anderes Zertifikat verlangt den Code neu, und der Schlüssel geht dann nicht hinaus; abgerissene
  Übertragung wird ab der Abbruchstelle fortgesetzt und am Ende über die ganze Datei geprüft;
  Ruhe auf Befehl und nach Zeit (Zustand, Vorschau und Dateiliste halten nicht wach), Wecken durch
  „Einstellen“; Vorschau während der Aufnahme; Objektivwahl mit eigenem Schlüssel für Fokus und
  Optik; Uhr wird auch nach gescheitertem Stopp gemessen; neue Adresse bei gleicher Kennung; die
  alte App (Attrappe mit Protokoll 1) läuft von Einstellen bis Zuschnitt weiter durch. Im Fenster:
  Koppeln über den Knopf, Großbild mit erkannter Tafel und Abdeckung während der Aufnahme,
  Akku-Spalte, Ruhe verlangt „Einstellen“. Erkennen der Tafel im Vorschaubild 960 × 540: rund
  6 ms je Bild (8 Kerne).
  An echten Handys *ungeprüft*; was dort zu prüfen ist: `android/README.md`, Prüfliste ab 16.

## Offen

- **Protokoll 2 an den Handys** (18.12.2026): gebaut und auf der JVM geprüft, an keinem Handy
  gelaufen. Am ehesten heikel: Vorschau während der Aufnahme (ein drittes Ziel in der
  Kamerasitzung; ob der Bildtakt hält, zeigt die Lückenprüfung nach der Aufnahme), Weitwinkel
  über den Zoom, TLS-Handshake je Anfrage (Vorschau dreimal je Sekunde), Ruhe und Wecken.
  Leitstand und App müssen zusammen wechseln: Die neue App spricht nur Protokoll 2, ein
  Leitstand vor diesem Stand erreicht sie nicht mehr; der neue Leitstand bedient die alte App
  weiter.
- Die Uhr (UDP) ist nicht geschützt (`protokoll/vertrag.md`, „Sicherheit“): Wer im WLAN ist,
  kann eine Zeitantwort fälschen und damit den Versatz einer Aufnahme verderben, aber nichts
  holen oder löschen.
- Meldet sich ein Handy nach einem Wechsel des WLAN neu an? Die App kündigt sich einmal an;
  ob Android die Ankündigung nach einem Netzwechsel von selbst erneuert, ist *ungeprüft*
  (`android/README.md`, Prüfliste). Der Leitstand führt die Adresse nach, wenn die Ankündigung
  kommt (gleiche Kennung).
- Dauer von Stopp und Dateiliste bei langen Aufnahmen: *ungemessen*. Der Leitstand wartet jetzt
  60 s auf den Stopp und 120 s auf die Dateiliste (vorher je 5 s; daran scheiterte am 18.12.2026
  vermutlich die Aufnahme `2026-12-18_140205`, die ohne `aufnahme.json` liegen blieb, *Deutung*).

- Zweite Webcam (USB) und Windows: Regelwerte unter MSMF *ungeprüft*.
- Abgewähltes Handy: schließt mit der neuen App seine Kamera (Befehl `ruhe`, Protokoll 2). Mit
  der alten App bleibt sie offen.
- Xiaomi: Fokus fest bei 5,5 (Prüfliste 3) ist **keine** Dioptrienzahl: Das Xiaomi meldet
  `fokus_kalibrierung` `UNCALIBRATED` (17.12.2026, `aufnahme.json` von `2026-12-17_124611_dunkel`),
  der Wert hat also keine physikalische Einheit (Android-Doku). Ob das Bild scharf ist, bleibt vor
  M4a anzusehen. Das Pixel meldet `APPROXIMATE` (Dioptrien).
- Ton: Die Agenten nehmen keinen Ton auf (Vertrag, „Einstellen“). Für Erklärvideos (M7) muss er
  anders dazukommen.
- adb zum Pixel: per Kabel brach die USB-Anmeldung ab (Kernel: „Cannot enable. Maybe the USB
  cable is bad?“, Fehler -71/-110), `adb pair` über WLAN brach mit „protocol fault“ ab
  (14.12.2026). Installiert wurde über den Browser; ohne adb gibt es kein Logcat.
- Lizenz für die Veröffentlichung (PySide6 LGPL, zeroconf LGPL, OpenCV Apache-2.0 erlauben
  eine freie Lizenz für den eigenen Code) — Bens Entscheidung, erst vor dem Veröffentlichen.
