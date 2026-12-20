# Kamera-Agent für Android

Kotlin, Camera2, ohne Bibliotheken zur Laufzeit. Nimmt auf Befehl des Leitstands auf: feste
Bildrate, Fokus und Belichtung gesperrt, Stabilisierung und Ton aus, je Bild die Sensorzeit.
Die Dateien bleiben im Speicher der App (`filesDir/aufnahmen`), nicht in der Galerie, nicht in
der Sicherung; der Leitstand holt sie ab und löscht sie danach. Protokoll:
[`../protokoll/vertrag.md`](../protokoll/vertrag.md).

**Stand 18.12.2026: Protokoll 2 gebaut, übersetzt und auf der JVM geprüft, an keinem Handy
gelaufen.** Neu: HTTPS mit eigenem Zertifikat und Kopplungscode, Ruhe (Kamera zu nach Zeit oder auf
Befehl), Vorschau während der Aufnahme, Zoom (Weitwinkel), Obergrenze der Belichtung, Größe der
Vorschau, Datei holen ab einer Stelle, Akku-Temperatur und Wärmestufe im Zustand, Kennung des
Geräts. Geprüft mit `./gradlew assembleDebug testDebugUnitTest` (25 Prüfungen, davon die
Gegenprobe übersprungen) und einmal von Hand gegen Python/OpenSSL (Abschnitt „Gegenprobe“). Am
Gerät offen: Prüfliste 16–24. **Ein Leitstand vor diesem Stand erreicht die neue App nicht mehr**
(er spricht unverschlüsselt und `/v1`), und der neue Leitstand erreicht eine App vor diesem Stand
nur, soweit er Protokoll 1 noch kann. Die Ergebnisse der Prüfliste 1–11 stammen von App-Ständen
mit Protokoll 1.

**Stand 14.12.2026 abends (Protokoll 1): läuft am Pixel 10 (Android 37).** Punkte 1–8 (8 mit Laptop-Kamera und mit Handy 2)
der Prüfliste bestanden; 10: Bildrate hält, Bild bei einer Lampe schwarz, Pixel nutzt nur ISO 537 (offen). **Handy 2 (Xiaomi 21081111RG, Android 14):** Punkte 1–8 bestanden (8 mit dem Pixel). Tablet noch nicht.

**Befund Bildrate:** Das Pixel hält die Bildrate in jeder Aufnahme exakt, aber nicht immer genau 30:
33,339 ms (29,995 Bilder/s, Belichtung 30 ms) und 33,44 ms (29,904 Bilder/s, Belichtung 10 ms,
ISO 673; ebenso 33,441 ms bei 11 ms und ISO 185 am 14.12.2026, 22:16; aber wieder 33,339 ms bei 2,7 ms und ISO 250 um 22:38 — an der Länge der Belichtung liegt es also nicht). Warum, ist offen (gelieferte `SENSOR_FRAME_DURATION` noch nicht ausgelesen). Der
Zuschnitt gleicht es aus: 1 doppeltes Bild auf 11 s, Rest ≤ ½ Bild. Das Xiaomi taktet ebenso fest, aber etwas schneller (33,316 ms, 30,016 Bilder/s); dort fällt beim Zuschnitt etwa jede Minute ein Bild weg (*Rechnung*: 0,017 ms × 1800 Bilder ≈ 30 ms ≈ 1 Bild).

## Bauen und installieren

Wie die Sonden in hrv-watch und hrv-research: Android-SDK und JDK 17, Pfade außerhalb des Repos
(`sdk.dir` in der nicht committeten `local.properties`, `org.gradle.java.home` in
`~/.gradle/gradle.properties`).

```bash
cd android
./gradlew assembleDebug testDebugUnitTest
adb install -r app/build/outputs/apk/debug/app-debug.apk
```

Ohne adb: die APK aufs Handy bringen und dort öffnen. Beim ersten Start fragt die App nach
Kamera und Benachrichtigungen; danach läuft der Agent als Dienst (Benachrichtigung
„Multicam-Agent bereit“) und zeigt den Kopplungscode und seine Adressen (`IP:8765`) für den
Leitstand.

## Kopplung und Verschlüsselung (Protokoll 2)

Vertrag: [`../protokoll/vertrag.md`](../protokoll/vertrag.md), Abschnitt „Sicherheit“.

- **Zertifikat:** Beim ersten Start erzeugt die App ein Schlüsselpaar (EC P-256) und ein selbst
  unterschriebenes Zertifikat, von Hand in DER gesetzt (`Zertifikat.kt`, ohne Bibliothek), und legt
  beides in `filesDir/agent.p12` ab. Der Fingerabdruck ist SHA-256 über das Zertifikat.
- **Kopplungscode** und **Kennung** werden einmal gewürfelt und liegen in den Einstellungen `agent`
  der App. Der Code steht groß auf dem Bildschirm, in Vierergruppen.
- Alle drei bleiben, bis die App deinstalliert wird oder ihre Daten gelöscht werden; dann müssen
  alle Leitgeräte neu koppeln. Einen Knopf „neuer Code“ gibt es nicht. Sie liegen nur im privaten
  Speicher der App und nicht in der Sicherung (`allowBackup` aus). *Ungeprüft am Gerät:* dass sie
  ein Update der App überstehen.
- Ohne den Schlüssel aus Code und Fingerabdruck beantwortet der Agent nur `GET /v2/info`; alles
  andere nach einer halben Sekunde mit 401.

## Gegenprobe mit dem Leitstand (ohne Handy)

`GegenprobeTest` startet den echten Server des Agenten (TLS, Kopplung, UDP-Uhr) mit einer Attrappe
der Kamera auf dem Rechner. Sie schreibt beim Stopp ein „Video“ von gut 3 MB und 60 Zeiten. Der
Test läuft nur, wenn `MULTICAM_GEGENPROBE` den Pfad einer JSON-Datei nennt; dorthin schreibt er
`http_port`, `udp_port`, `kennung`, `code`, `fingerabdruck` (Adresse `127.0.0.1`). Er endet nach
`MULTICAM_GEGENPROBE_S` Sekunden (Vorgabe 90) oder sobald die Datei gelöscht wird.

```bash
cd android
MULTICAM_GEGENPROBE=/pfad/gegenprobe.json MULTICAM_GEGENPROBE_S=90 \
  ./gradlew cleanTestDebugUnitTest testDebugUnitTest --tests 'io.github.ben85keilert.multicam.GegenprobeTest'
```

`cleanTestDebugUnitTest` muss dabeistehen: Gradle hält den Test sonst für erledigt und startet
nichts. **18.12.2026, Rechner (Fedora, Java des Gradle-Laufs), von Hand mit Python `ssl` und
`http.client`:** TLS 1.3, Fingerabdruck gleich, `openssl verify -check_ss_sig` auf das Zertifikat
„OK“; `info` ohne Schlüssel 200, `zustand` ohne Schlüssel 401 nach 0,51 s, Beweis der Kopplung
stimmt; einstellen, Uhr, start, stop; Dateiliste 15 ms nach dem Stopp (Prüfsummen vorgerechnet);
Datei ganz und ab Byte 1 000 000 (206, `Content-Range: bytes 1000000-3150048/3150049`), beides
zusammen mit richtiger Prüfsumme; hinter dem Ende 416; mit `ruhe_nach_s` = 5 nach 6,5 s Zustand
`ruhe`, Vorschau dann 409 `ruhe`.

**Am selben Tag mit dem Leitstand selbst** (`AgentKamera` aus `src/leitstand/kern/geraete.py`,
Skript nicht im Repo): ohne Code „noch nicht gekoppelt“, falscher Code nach 0,53 s abgewiesen,
mit Code gekoppelt und danach ohne Code aus der Ablage verbunden; Einstellen mit allen neuen
Feldern, Versatz 5 s auf 5 µs getroffen (Laufzeit 234 µs), Start, Zustand `wartet` und
`aufnahme`, Vorschau während der Aufnahme, Stopp, Dateien geholt und geprüft, Rest ab Byte
1 000 000 gleich dem Ende der Datei, 416 hinter dem Ende, gelöscht; Ruhe auf Befehl, Start in der
Ruhe abgewiesen („erst einstellen“), Einstellen weckt.

## Aktualisieren

Die App holt neue Versionen selbst aus den Releases dieses Repos auf GitHub (Ben, 16.12.2026).

- **Veröffentlichen:** `android/veroeffentlichen.sh 0.2.0` — nur von gepushtem `main`;
  prüft auf der JVM und setzt den Tag `v0.2.0`. Den Rest macht GitHub
  (`.github/workflows/app-release.yml`): prüfen, bauen, signieren, Release mit
  `multicam-agent.apk` und `aktualisierung.json` (`version_code`, `version_name`, `sha256`)
  anlegen; rund zweieinhalb Minuten. Zusehen: `gh run watch`. Mit `--lokal` baut und
  veröffentlicht das Skript wie früher vom Rechner. Ein Push ohne Tag baut nichts: Sonst käme
  jeder Zwischenstand auf die Handys.
- **Bau auf GitHub (Ben, 18.12.2026):** Der Lauf signiert mit dem eigenen Schlüssel, der dafür
  als Secrets im Repo liegt, und bricht ab, wenn die fertige APK nicht dessen Zertifikat trägt
  (SHA-256 `c2446bc3…c021be`, steht im Workflow). Fremde Actions sind auf einen Commit festgelegt
  (`actions/checkout` v7.0.1, `actions/setup-java` v6.3.0; nachgesehen am 18.12.2026 mit
  `gh api repos/<action>/releases/latest`). Von Hand gestartet (`gh workflow run app-release.yml`)
  ist es eine Probe ohne Release. Secrets neu setzen, etwa nach einem neuen Schlüssel:

  ```bash
  base64 -w0 ~/.android/multicam-agent.jks | gh secret set MULTICAM_KEYSTORE_B64
  grep -v '^storeFile' ~/.android/multicam-agent.properties | gh secret set MULTICAM_PROPERTIES
  ```

  Probe am 18.12.2026 (Lauf 50351969470): Prüfungen, Bau und Signatur grün, Zertifikat wie
  erwartet. Erstes Release `v0.2.0` am 19.12.2026 (Lauf 50491402545, 2 min 19 s): alle Schritte
  grün, auch „Release anlegen“. Nachgesehen am Rechner: `releases/latest` nennt `v0.2.0` mit
  beiden Dateien, `sha256` der geladenen APK wie in `aktualisierung.json`, `apksigner` zeigt das
  eigene Zertifikat, `aapt2` Paket `io.github.ben85keilert.multicam`, `versionCode` 30.
- **Suchen:** 30 s nach dem Start des Agenten und dann alle 6 Stunden, dazu der Knopf „Nach Update
  suchen“. Gefragt wird `api.github.com/repos/ben85keilert/multicam-recorder/releases/latest`
  ohne Anmeldung (das Repo ist öffentlich). Neuer ist ein Release, wenn sein `version_code` größer
  ist als der der App.
- **Installieren** nur, wenn keine Aufnahme läuft oder wartet und der Leitstand seit 15 min nichts
  gefragt hat (von Hand: nur keine Aufnahme). Die Prüfsumme muss stimmen; Android selbst nimmt das
  Update nur mit demselben Schlüssel an.
- **Ohne Rückfrage** geht es laut Android-Doku (`PackageInstaller.SessionParams.setRequireUserAction`)
  nur, wenn die App sich selbst aktualisiert, „Unbekannte Apps installieren“ für sie erlaubt ist,
  `UPDATE_PACKAGES_WITHOUT_USER_ACTION` im Manifest steht und `targetSdk` neu genug ist (Android 16:
  ab 34; hier 36). Fragt Android doch nach, kommt eine Benachrichtigung zum Antippen. Einmal je
  Handy: Knopf „Updates erlauben“ in der App.
- **Danach** ist der Agent aus: Den Kamera-Dienst darf nur die sichtbare App starten
  (`AgentDienst.kt`). Eine Benachrichtigung „aktualisiert, antippen“ öffnet die App, die ihn startet.
- **Versionsnummer** = Zahl der Commits (`git rev-list --count HEAD`), `versionName` = `dev-<Zahl>`
  oder die Version des Releases. Ein Bau vom Rechner ist damit nie älter als das Release davor.
- **Schlüssel:** `~/.android/multicam-agent.jks` und `~/.android/multicam-agent.properties`
  (angelegt 16.12.2026, nicht im Repo, Regel 1). Debug- und Release-Bau signieren damit, sonst passen
  Bau vom Rechner und Release nicht zueinander. **Geht der Schlüssel verloren, nimmt kein Handy mehr
  ein Update an**; dann einmal deinstallieren. Darum beide Dateien sichern (außerhalb des Rechners).
- **Stand 19.12.2026:** gebaut und auf der JVM geprüft (`AktualisierungTest`); Release `v0.2.0`
  liegt auf GitHub. Dass ein Handy es holt und installiert, ist noch an keinem Gerät gelaufen.
  Prüfliste 13.

## Aufbau

| Datei | Was |
|---|---|
| `Protokoll.kt` | Vertrag: UDP-Pakete, Namen, Befehle lesen, Antworten bauen, Kopplungscode und Schlüssel rechnen (JVM-prüfbar) |
| `Zertifikat.kt` | Schlüsselpaar und selbst unterschriebenes Zertifikat (DER von Hand), Ablage als PKCS12, Fingerabdruck, `SSLContext` für den Server (JVM-prüfbar) |
| `HttpServer.kt` | kleiner HTTP/1.1-Server, mit TLS, eine Anfrage je Verbindung, Datei ab einer Stelle (JVM-prüfbar) |
| `UhrDienst.kt` | Antwort auf Uhr-Anfragen mit der eigenen Zeit (JVM-prüfbar) |
| `Ablage.kt` | Dateien der Aufnahmen, Prüfsummen, je Datei einmal gerechnet (JVM-prüfbar) |
| `Agent.kt` | Zustände und Befehle, Prüfung des Schlüssels, Ruhe; Schnittstelle `Kamera` (JVM-prüfbar mit Attrappe) |
| `Kamera2.kt` | Camera2 + MediaRecorder: Einstellen, Sperren, Zoom, Aufnahme, Zeit je Bild, Vorschau (auch während der Aufnahme), Ruhe |
| `AgentDienst.kt` | Vordergrunddienst „camera“, Wach- und WLAN-Sperre, mDNS-Ankündigung, Kennung, Code, Takt der Ruhe, Akku-Temperatur und Wärmestufe |
| `MainActivity.kt` | ein Bildschirm: Name, Kopplungscode, Adressen, Zustand, Vorschau, Stand des Updates |
| `Aktualisierung.kt` | Release lesen, Version vergleichen, Prüfsumme, wann installiert werden darf (JVM-prüfbar) |
| `Selbstaktualisierung.kt` | Suchen, Laden, Installieren über den PackageInstaller; Benachrichtigungen |

Uhr des Agenten: die Uhr der Sensorzeit — `elapsedRealtimeNanos` bei Zeitquelle `REALTIME`,
sonst `System.nanoTime` (*ungeprüft*, ob das bei `UNKNOWN` stimmt; der Leitstand warnt dann).

## Prüfliste am Handy

Erst Pixel 10, dann Handy 2. Jede Zeile mit Datum und Ergebnis eintragen.

| # | Prüfen | Wie | Ergebnis |
|---|---|---|---|
| 1 | App startet, Dienst läuft, Adresse wird gezeigt | installieren, öffnen, Erlaubnisse geben | **Pixel 10, 14.12.2026: ja** (installiert über den Browser, adb ging weder per Kabel noch per WLAN); **Xiaomi 21081111RG (Android 14, API 34), 14.12.2026 abends: ja**, über den Browser; Rückkamera LEVEL_3, Zeitquelle REALTIME, Fokus fest möglich, höchstens 30 Bilder/s. Auffällig: Die App zeigte 192.168.2.105, erreichbar war sie unter 192.168.2.199 (mDNS; das Pixel ebenso unter .31 statt .104 vom Vortag); Grund offen |
| 2 | Leitstand findet das Handy | `uv run leitstand`: erscheint von selbst (mDNS), sonst „Adresse …“ | **Pixel 10: ja**, mDNS findet `Google Pixel 10` trotz Fedora-Firewall (Zone ohne Dienst `mdns`); **Xiaomi: angekündigt** (`avahi-browse -rpt _multicam._tcp` zeigt `Xiaomi 21081111RG` auf 192.168.2.199:8765, `/v1/info` antwortet); im Fenster des Leitstands noch nicht gesehen |
| 3 | Einstellen | 1920 × 1080, 30 Bilder/s, „Einstellen“: Protokoll im Leitstand zeigt `belichtung: fest` und ISO, `fokus: fest`; Vorschau erscheint | **Pixel 10: ja**, in 2,5 s: Belichtung fest 30,0 ms (auf 0,9 Bilddauer begrenzt), ISO 537, Fokus fest 0,33 dpt, Stabilisierung aus; Vorschau 360 × 640. **Xiaomi, 14.12.2026, 22 Uhr (vom Laptop gestartet, Zimmer abends): ja**, Belichtung fest 30,0 ms (auf 0,9 Bilddauer begrenzt), ISO 6400, Fokus fest 5,5 dpt, Stabilisierung aus |
| 4 | Aufnahme 30 s | Start, Stopp: keine Warnung im Leitstand; `aufnahme.json`: Bilder im Video = Zeiten, Bildrate 30,0, keine Lücken, Drift in ppm | **Pixel 10: ja**, 850 Bilder im Video = 850 Zeiten, Abstand 33,339 ms bei jedem Bild (Median = größter), 29,995 Bilder/s, keine Lücke; Uhr: Laufzeit 3,6 ms im WLAN, Streuung 0,34 ms, Drift 6,9 ppm; Zuschnitt Rest ≤ 5,0 ms. **Xiaomi: ja**, 901 Bilder im Video = 901 Zeiten, Abstand 33,316 ms bei jedem Bild (Median = größter), 30,016 Bilder/s, keine Lücke; Uhr: Laufzeit 4,6 ms, Streuung 0,43 ms, Drift −3,1 ppm; nach dem Einsammeln auf dem Handy keine Datei mehr (`/v1/dateien` leer); Zuschnitt 900 Bilder, Rest ≤ 15,8 ms, kein Bild doppelt |
| 5 | feste Bildrate im Video | `ffprobe` auf `roh/cam0N.mp4`: `r_frame_rate` = `avg_frame_rate` | **Pixel 10: ja** im Rahmen: `30/1` gegen `187500/6251` (29,995; der Sensor taktet 33,339 statt 33,333 ms). **Xiaomi: ja** im Rahmen: `30/1` gegen `1689375/56281` (30,016; der Sensor taktet 33,316 ms, also etwas schneller als 30) |
| 6 | Bildschirm aus während der Aufnahme | Handy sperren, 30 s, Stopp | **Pixel 10 + Xiaomi, 14.12.2026, 22:38: ja**, schwerster Fall: beide gesperrt und 2 min liegen gelassen, *dann* vom Laptop eingestellt (2,4 s), 30 s aufgenommen, alle 5 s Zustand abgefragt, eingesammelt. Pixel 869, Xiaomi 870 Bilder, Bilder im Video = Zeiten, keine Lücke; Uhr: Drift 0,9 und −6,7 ppm; Zuschnitt 869 Bilder, Rest ≤ 3,9 und 15,1 ms, kein Bild doppelt. Videos nicht schwarz (Helligkeit je Bild Pixel 25–40, Xiaomi 89–96 von 255; Streuung im Bild 34 und 71), Bild nicht angesehen. Xiaomi ohne Änderung an den Akku-Einstellungen |
| 7 | Hochformat | Handy hochkant: `videos/cam0N.mp4` steht aufrecht | **Pixel 10: ja** — `roh/` 1920 × 1080 mit Drehung −90° in den Metadaten, `videos/` 1080 × 1920 und aufrecht (angesehen in der Klatschaufnahme 14.12.2026, 18:12); **Xiaomi: Drehung −90° in den Metadaten, `videos/` 1080 × 1920** (Bild nicht angesehen) |
| 8 | Zwei Handys + Webcam zugleich | Klatschen oder Arm fallen lassen: in `videos/` im selben Bild (± 1) | **Pixel 10 + Laptop-Kamera, 14.12.2026 (18:12, Ben klatscht mehrmals): ja.** Bilder angesehen: Die Hände treffen sich in beiden Videos in Bild 261, der höchste Punkt der Arme liegt in beiden bei 252–254. Rechnerisch (`python -m leitstand.kern.versatz`, Kreuzkorrelation der Bewegung) +0,8 Bilder, Korrelation 0,65 — die Kurve ist breit (0,64 bei 0, 0,65 bei +1), also nur grob. **Pixel 10 + Xiaomi, 14.12.2026 (22:16, Ben klatscht, Arme über den Kopf, Laptop als Leitgerät): ja.** Beide 366 Bilder ohne Lücke, Zuschnitt 365 Bilder, Rest Pixel ≤ 16,7 ms (1 Bild doppelt), Xiaomi ≤ 6,4 ms. Rechnerisch −0,17 Bilder, Korrelation 0,79; die stärksten Bewegungen liegen in beiden bei Bild 158–164 und 184–190. Bilder 155–165 und 182–192 nebeneinander angesehen (danach gelöscht): Öffnen und Schließen der Hände laufen in beiden Videos Bild für Bild gleich, ein Versatz von einem Bild ist nicht zu erkennen. Beide Videos stehen aufrecht (Punkt 7 am Xiaomi damit auch angesehen). **Vorstufe, 18:05:** Ben aus dem Fenster mit Laptop-Kamera + Pixel 10, ≈ 11 s: beide ohne Lücke (324 und 327 Bilder), Zuschnitt 322 Bilder, Rest Webcam ≤ 8,1 ms, Pixel ≤ 1,8 ms; ob ein Ereignis im selben Bild liegt, nicht angesehen |
| 9 | Aufgeräumt | nach dem Einsammeln: App-Info → Speicher klein; nichts in Google Fotos | **Pixel 10 + Xiaomi, 14.12.2026 abends: ja.** App-Info → Speicher: Pixel 1,10 MB, Xiaomi 3,64 MB (Angabe Ben); in Google Fotos und der Xiaomi-Galerie nichts. **Vorbefund, behoben:** Auf dem Pixel lagen noch `2026-12-14_181143.mp4` (0 Byte) und `…_zeiten.csv` (nur Kopf), Reste einer Aufnahme um 18:11, die nicht eingesammelt wurde; der Leitstand räumte abgebrochene Aufnahmen nicht ab. Seitdem löscht er bei misslungenem Start die Dateien gleich, und vor dem Einstellen und nach dem Einsammeln leere Reste auf allen Handys; Aufnahmen mit Bildern meldet er nur (`Sitzung.reste_abraeumen`, `tests/test_reste.py`). Xiaomi leer |
| 10 | Wenig Licht | Abend, Lampe: Bildrate bleibt 30 (Belichtung höchstens 0,9 Bilddauer, ISO gleicht aus) | **Pixel 10 + Xiaomi, 14.12.2026, spätabends (Raum dunkel, eine Lampe, nicht im Bild): Bildrate ja, Bild nein.** Pixel 848, Xiaomi 850 Bilder ohne Lücke, Abstand fest 33,34 und 33,316 ms; Belichtung bei beiden 30,0 ms (Grenze 0,9 Bilddauer). Aber praktisch schwarz: Helligkeit je Bild Pixel 1,1–1,8, Xiaomi 3,7–4,7 von 255, hellster Bildpunkt 16 und 15. Xiaomi am Anschlag ISO 6400; **das Pixel nur ISO 537** — derselbe Wert wie bei der ersten Probe (30 ms), also nimmt die Automatik des Pixel bei 30 ms offenbar nicht mehr als 537 (*Deutung, ungeprüft*: Rest der Verstärkung über `CONTROL_POST_RAW_SENSITIVITY_BOOST` oder digital, das beim Sperren mit `AE_MODE_OFF` verloren geht; `SENSOR_INFO_SENSITIVITY_RANGE` und `SENSOR_MAX_ANALOG_SENSITIVITY` des Pixel nicht ausgelesen). Folge für Aufnahmen: Licht wie bei Tag oder Lampen nötig. **16.12.2026 gebaut, am Gerät offen:** Beim Sperren übernimmt der Agent jetzt auch die Verstärkung nach dem Sensor (`CONTROL_POST_RAW_SENSITIVITY_BOOST`; wirkt laut Android-Doku nur, wenn AE oder `CONTROL_MODE` aus ist, hier AE aus) und meldet in `diagnose` die Bereiche von ISO und Boost und die Werte vor und nach dem Sperren. Nochmal prüfen: gleicher Raum, Antwort auf „Einstellen“ im Protokoll des Leitstands (`boost`, `diagnose`) und Helligkeit im Video. **17.12.2026, 12:46, anderer Raum, dunkel (Angabe Ben), `dev-17`, Aufnahme `2026-12-17_124611_dunkel`: Boost wird übernommen.** Pixel 10: Automatik 20,0 ms, ISO 482, Boost 288; nach dem Sperren meldet die Kamera (`diagnose.gesperrt`, AE aus) dieselben Werte, Boost 288 also angenommen (Bereich 100–1599, ISO bis 7518, analog bis 1927). Xiaomi: kein Boost möglich (Bereich 100–100), ISO 6275 von 6400, 20,0 ms. Helligkeit je Bild (Mittel des Graubilds, jedes 15. Bild, OpenCV): Pixel 71,6–71,9, Xiaomi 126,4–126,9 von 255; beide 0 Lücken, 852 und 851 Bilder. **Grenzfall offen:** Die Automatik blieb bei 20 ms, unter der Grenze von 30 ms; der Raum war also heller als am 14.12. (damals 30 ms am Anschlag). Ob das Pixel im ganz dunklen Raum jetzt hell genug wird, ist ungeprüft |
| 11 | Fokus fest | Person am Platz, Fokus „messen und merken“, Einstellen: Protokoll zeigt „Fokus … gemerkt“ und `fokus_kalibrierung`. Dann Person weg, Fokus „gemerkten Wert nehmen“, Einstellen: `fokus_dioptrien` gleich, `diagnose.fokus_quelle` = `vorgegeben`, `diagnose.gesperrt.fokus` gleich; Vorschau scharf, wenn die Person zurückkommt. Am Xiaomi zusätzlich ansehen, ob 5,5 (Punkt 3) scharf ist | **Pixel 10 + Xiaomi, 17.12.2026, `dev-17`: ja.** A = `2026-12-17_125459_Test11` (Ben am Platz, messen und merken), B = `…_125716_Test11B` (Ben erst weg, gemerkten Wert nehmen). Vorgegeben und nach dem Sperren gemeldet derselbe Wert wie in A: Pixel 0,2651 dpt (`APPROXIMATE`, ≈ 3,8 m), Xiaomi 0,8179 (`UNCALIBRATED`, ohne Einheit); in B `fokus_quelle` = `vorgegeben`, Autofokus schon beim Messen aus (`af_modus` 0). Schärfe (Varianz des Laplace-Filters, Graubild, jedes 10. Bild, Median) A gegen B: Pixel 35,0 / 35,9, Xiaomi 40,6 / 40,5 — gleich. Ob das Bild an sich scharf ist, sagt das Maß nicht; nicht angesehen. Nebenbefunde: In B war das Bild dunkler (Pixel 76 → 64, Xiaomi 122 → 100 von 255), weil die Belichtung ohne Ben gemessen wurde (Pixel 30,0 → 20,0 ms). Das Xiaomi wollte ISO 6945 und bekam 6400 (Grenze des Bereichs). `aufnahme.json` nannte `fokus_werte` leer; seit 17.12.2026 behoben (`tests/test_oberflaeche.py`) |
| 12 | Beenden bleibt beendet | a) „Agent beenden“: App verschwindet auch aus der Übersicht, Benachrichtigung weg, Leitstand findet das Handy nicht mehr; App übers Symbol öffnen: Agent läuft wieder. b) Benachrichtigung → „Beenden“: Agent aus, App schließt sich, auch wenn sie offen war. c) App in der Übersicht wegwischen, ohne Aufnahme: Agent aus. d) Wegwischen während einer Aufnahme: Agent nimmt weiter auf, Leitstand kann stoppen und einsammeln | offen (gebaut 16.12.2026, nur übersetzt; vorher startete `onResume` den Dienst bei jeder Rückkehr in die App neu) |
| 13 | Update | App mit `dev`-Version installiert; Ben legt ein Release an (`veroeffentlichen.sh`), dessen Nummer höher ist; in der App „Updates erlauben“, dann „Nach Update suchen“: Stand zeigt „installiere …“, App ist danach die neue Version (Zeile unten in der App), Benachrichtigung „aktualisiert“. Fragt Android nach? Am Xiaomi ebenso | offen (gebaut 16.12.2026). **Vorstufe 17.12.2026:** `dev-17` (Paket `io.github.ben85keilert.multicam`, eigener Schlüssel) an Pixel 10 und Xiaomi installiert, über den Browser (Angabe Ben); alte App mit `praxisebert` ersetzt. Für die Probe braucht es ein Release mit Nummer > 17 |
| 14 | Optik kalibrieren | `docs/tafeln/tafel_optik.pdf` in 100 % gedruckt (Strich = 100 mm), auf Karton. Im Fenster den Ort wählen (die Optik gilt je Ort, weil der Fokus je Ort gemerkt ist). „Kalibrieren …“: „1 Fokus“ messen und merken, dann „2 Optik“ je Handy: Tafel 30–40 s langsam vor der Kamera bewegen, 0,6–1 m entfernt, in alle Bildecken, dabei kippen; der Schritt endet von selbst. Ergebnis in der Zeile des Schritts: Fehler unter 0,5 px, Bildfläche über 70 %; Brennweite im Protokoll. Dabei notieren: wie lange es vom Ende der Aufnahme bis zum Ergebnis dauert, ob das große Vorschaubild die Tafel erkennt, ob das Bild bei 5 ms Belichtung hell genug ist. Gelingt der Schritt nicht: Haken „Videos der Schritte behalten“ und wiederholen, die Aufnahme liegt dann als `…_kal_optik` in der Ablage | **teilweise, 20.12.2026 (Ben, Kalibrierfenster, Ort „Wohnzimmer1“, 1920 × 1080 hochkant; Zahlen aus `orte/Wohnzimmer1/optik.json` und aus `aufnahme.json` der behaltenen Aufnahmen `…_kal_optik` in Bens Ablage):** **Pixel 10** (Protokoll 2): der Schritt endete von selbst nach 30,3 s (drei behaltene Aufnahmen, je 910 Bilder, 5,0 ms, ISO 1654, Boost 145); Optik aus `2026-12-20_095625_kal_optik`: Brennweite 1498 px, Fehler 0,72 px, 59 Bilder, Bildfläche 100 %, Tafel in 0,37–0,92 m. **Xiaomi 21081111RG mit der alten App** (Protokoll 1): kein Vorschaubild während der Aufnahme, das große Bild blieb schwarz (Angabe Ben); 10,0 ms, ISO 6355 (`2026-12-20_095401_kal_optik`); Optik aus `2026-12-20_095755_kal_optik`: Brennweite 1754 px, Fehler 0,88 px, 33 Bilder, Bildfläche 54 %, Tafel in 0,54–1,48 m, also wiederholen. Vom Knopf bis zum Ergebnis am Pixel 75 s, am Xiaomi 163 s (Zeitstempel von Aufnahme und Ergebnis; Aufnahmedauer am Xiaomi unbekannt). Offen: Fehler unter 0,5 px, Xiaomi mit der neuen App. Seit 20.12.2026 sagt das Fenster vorher, wenn ein Handy kein Vorschaubild liefert (nur an der Attrappe geprüft). Rechnung gebaut 17.12.2026, Kalibrierfenster 20.12.2026. *Ungeprüft:* ob die Tafel so nah bei festem Fokus scharf genug ist |
| 15 | Lage kalibrieren | `tafel_lage.pdf` und `tafel_boden.pdf` gedruckt, auf Karton. Ort im Fenster gewählt, Kameras stehen wie für die Aufnahme. Im Kalibrierfenster „3 Lage“: das Lage-Blatt 40 s langsam durch den ganzen Bewegungsraum tragen, Vorderseite zu den Kameras, vom Boden bis über Kopf (der Schritt läuft 60 s). Ergebnis: Fehler im Bild unter 1 px, Abstand der Kameras gegen das Maßband. Dann „4 Boden“: Bodenblatt an drei Stellen im Dreieck je 3 s flach hinlegen (dort, wo beide Kameras es gut sehen, eher 2 m als 4 m entfernt). Ergebnis: „Ebene durch 3 Stellen“; im Protokoll die Höhe jeder Kamera über dem Boden, gegen das Maßband. Dabei notieren: Dauer bis zum Ergebnis, ob der Zähler „in zwei Kameras zugleich gesehen“ läuft. Danach im Hauptfenster „Einstellen“ und eine kurze Aufnahme am selben Ort: Protokoll zeigt „Kalibrierung: Lage aus … zugeordnet“, in ihrem Ordner liegt `calibration/Calib_multicam.toml` | **misslungen, 20.12.2026 (Ben, Ort „Wohnzimmer1“, Pixel 10 und Xiaomi 21081111RG, beide Protokoll 2, 1080 × 1920; Zahlen aus `orte/Wohnzimmer1/lagen/2026-12-20_100735_kal_lage.json` in Bens Ablage, die Aufnahmen selbst sind gelöscht):** Lage: Fehler im Bild 0,15 px, aber Abstand der Kameras 0,13 m; gemessen stehen sie in der Höhe allein 38 cm auseinander (54 cm und etwa 92 cm, Angabe Ben). Boden danach: nur 1 Stelle, das Bodenblatt misst 199,5 mm statt 168. Das Vorschaubild des Xiaomi war bei 5 ms sehr dunkel (Bildschirmfoto Ben). *Deutung, an der Aufnahme nicht belegt:* Das Blatt wurde am Xiaomi nur an wenigen Stellen erkannt, und die Rechnung nahm eine falsche Lösung. Seither (20.12.2026, nur an künstlichen Daten und Attrappen geprüft): zweiter Anfang der Rechnung aus der Lage des Blatts, Warnung „Die Lage ist unsicher“, längere Belichtung nur für das zu dunkle Handy. Wiederholen mit dem Haken „Videos der Schritte behalten“. Rechnung gebaut 17.12.2026, Kalibrierfenster und Boden als eigener Schritt 20.12.2026 |
| 16 | Kopplung und Verschlüsselung | App neu installiert: Bildschirm zeigt den Kopplungscode (4 × 4 Zeichen). Im Leitstand koppeln (Code eingeben): `info`, Einstellen, Aufnahme, Einsammeln gehen. Gegenproben: falscher Code → Leitstand meldet „der Kopplungscode stimmt nicht“; `curl -k https://<IP>:8765/v2/zustand` ohne Kopf → 401 nach etwa ½ s; `curl http://<IP>:8765/v1/info` → keine Antwort; App beenden und neu öffnen → Code und Fingerabdruck gleich, Leitstand muss nicht neu koppeln. Am Xiaomi (Android 14) ebenso: dort ist die TLS-Bibliothek eine andere als am Pixel | offen (gebaut 18.12.2026; auf der JVM geprüft: `ZertifikatTest`, `AgentTest`, Gegenprobe mit Python/OpenSSL). *Ungeprüft am Gerät:* ob Android das von Hand gesetzte Zertifikat und die PKCS12-Datei annimmt; scheitert es, zeigt die App „Fehler beim Start: …“ |
| 17 | Ruhe nach Zeit und Wecken | Einstellen mit `ruhe_nach_s` = 60, dann nichts tun, Leitstand offen lassen: App zeigt „Ruhe in … s“ herunterzählend, nach 60–70 s Zustand `ruhe`, Vorschau im Leitstand weg (409 `ruhe`), der grüne Kamera-Punkt von Android aus. Dann „Einstellen“: Zustand `eingestellt`, Vorschau wieder da, Aufnahme geht. Ebenso mit Bildschirm aus und nach 10 min Ruhe: ist das Handy noch erreichbar, wie lange dauert die erste Antwort? Ruhe per Befehl (`POST /v2/ruhe`) ebenso. Während einer Aufnahme von 2 min mit `ruhe_nach_s` = 60: keine Ruhe | offen (gebaut 18.12.2026; Ablauf auf der JVM geprüft mit gestellter Uhr, `AgentTest.ruheNachZeit`). *Ungeprüft:* ob das Schließen der Kamera am Gerät Strom spart (Akku-Verlauf über 1 h mit und ohne Ruhe vergleichen) und ob das WLAN ohne Sperre erreichbar bleibt |
| 18 | Vorschau während der Aufnahme hält den Bildtakt | Je 60 s aufnehmen mit `vorschau_aufnahme_jedes` = 0, 10 und 1, dabei die Vorschau im Leitstand offen. Vergleichen in `aufnahme.json`: Bilder im Video = Zeiten, keine Lücke, größter Abstand = Median (wie Punkt 4). Vorschau im Leitstand bewegt sich während der Aufnahme (bei 10: etwa 3 Bilder/s). Antwort auf „Einstellen“ nennt `vorschau_aufnahme_jedes`, wie es gilt. An beiden Handys; am Xiaomi zuerst, es ist das schwächere | **Pixel 10, 20.12.2026, nur mit 10:** drei Aufnahmen von 30 s im Schritt Optik (`aufnahme.json` von `2026-12-20_095014_kal_optik`, `…_095131_…`, `…_095250_…` in Bens Ablage): je 910 Bilder im Video = Zeiten, keine Lücke, größter Abstand = Median 33,339 ms; Antwort nennt `vorschau_aufnahme_jedes` 10. Offen: 0 und 1, 60 s, Xiaomi (dort lief die alte App). Gebaut 18.12.2026. *Ungeprüft am Xiaomi:* ob ein Bild, das an Rekorder und Leser zugleich geht, den Takt stört (Machbarkeit, Risiken: Vorschau und Aufnahme zugleich); wenn ja, bei 0 bleiben und die Tafel vor der Aufnahme ausrichten |
| 19 | Weitwinkel über Zoom | `info` nennt `zoom_bereich` (unter 1 = Weitwinkel vorhanden). Einstellen mit `zoom` = kleinster Wert: Vorschau zeigt mehr Raum; Antwort nennt `zoom`; `diagnose.automatik.aktive_kamera` und `diagnose.gesperrt.aktive_kamera` nennen dieselbe Kamera (bleibt sie nach dem Sperren?). 30 s aufnehmen: Bildtakt wie Punkt 4, Bildausschnitt im Video = Vorschau. Fokus: mit „messen“ und mit gemerktem Wert | offen (gebaut 18.12.2026, nur übersetzt). *Ungeprüft:* ob das Weitwinkel die Formate und Bildraten der Hauptkamera hält, ob ein vorgegebener Fokus dort etwas bewirkt (oft Fixfokus) und ob das Handy bei wenig Licht von selbst auf die Hauptkamera zurückschaltet |
| 20 | Obergrenze der Belichtung | Einstellen mit `belichtung_max_ns` = 5 000 000 bei Zimmerlicht: Antwort nennt `belichtung_ns` ≤ 5 ms, höhere `iso` (und `boost`) als ohne Grenze, `belichtung_max_ns`; `diagnose.gesperrt` zeigt dieselben Werte. Helligkeit der Vorschau etwa wie ohne Grenze; bewegte Tafel im Video schärfer. Dann 2 000 000: ab wann wird das Bild dunkel (ISO am Anschlag)? | offen (gebaut 18.12.2026, nur übersetzt) |
| 21 | Fortsetzen einer abgebrochenen Übertragung | Aufnahme 2 min, beim Einsammeln das WLAN am Handy kurz aus- und wieder einschalten: Leitstand setzt fort (höchstens vier Anläufe je Datei), Prüfsumme stimmt, Datei auf dem Handy danach gelöscht | offen (gebaut 18.12.2026; auf der JVM geprüft: `AgentTest.dateiAbEinerStelle`, Gegenprobe mit 3 MB) |
| 22 | Angezeigte Adressen | App zeigt alle Adressen des WLANs untereinander und nach der ersten Anfrage „zuletzt erreicht über …“. Vergleichen mit der Adresse, unter der der Leitstand das Handy führt (am 14.12.2026 zeigte die App eine andere, Punkt 1). Von Hand im Leitstand mit jeder gezeigten Adresse verbinden | offen (gebaut 18.12.2026, nur übersetzt) |
| 23 | Wärme und Akku im Zustand | `zustand` nennt `akku_temperatur_c` (plausibel, 20–45) und `waerme` (0 im Ruhezustand). Aufnahme 10 min bei 1080p: Verlauf von beiden und vom Akku; steigt `waerme`, hält der Bildtakt dann noch? | offen (gebaut 18.12.2026, nur übersetzt) |
| 24 | Dauer von Stopp und Dateiliste bei langen Aufnahmen | Aufnahme 5 min und 10 min: Wie lange dauert die Antwort auf „Stopp“, wie lange die Dateiliste direkt danach (die Prüfsummen rechnet der Agent nach dem Stopp von selbst vor; die Liste wartet, bis sie fertig sind)? Reicht die Wartezeit des Leitstands? | offen (gebaut 18.12.2026; das Vorrechnen auf der JVM geprüft, die Dauer am Gerät nicht) |
| 25 | Helligkeit je Kamera | App ab v0.3.0 auf beiden Handys. Im Leitstand „je Kamera …“: (a) Helligkeit +1, „Übernehmen und einstellen“: Vorschau sichtbar heller, Spalte „zuletzt eingestellt“ nennt etwa doppelte ISO (oder längere Belichtung) und „Helligkeit 100%“; (b) Helligkeit −1: dunkler; (c) Verstärkung „ISO 800“ bei Zimmerlicht: Belichtung länger, ISO × Boost ≤ 800; (d) Belichtung „höchstens 2 ms“ bei Zimmerlicht: Zustand „zu dunkel (… %)“ und die Meldung dazu, Vorschau passt dazu; (e) Kalibrierfenster, Schritt Optik am Xiaomi bei Zimmerlicht: Protokoll nennt „nur diese Kamera belichtet jetzt bis … ms“, die Vorschau ist hell genug, das Pixel bleibt bei 5 ms. Dabei notieren: `iso_bereich` des Xiaomi (`aufnahme.json`, `diagnose`), ob das Blatt bei der längeren Belichtung noch erkannt wird | offen (gebaut 20.12.2026, Release v0.3.0 vom selben Tag, Lauf 50614013754; Rechnung auf der JVM geprüft, `BelichtungTest`, an keinem Handy gelaufen) |
| 26 | Abbrechen | Kalibrierfenster, Schritt Lage: (a) während der Aufnahme „✕ Abbrechen“: Schritt endet in wenigen Sekunden, auf den Handys liegt danach keine Datei der Aufnahme (nächstes „Einstellen“ meldet keinen Rest); (b) während „Blätter in den Videos suchen“: endet in wenigen Sekunden, der Stand des Orts ist unverändert. Hauptfenster: nach einer Aufnahme von 2 min während „zuschneiden“ abbrechen: `roh/` und `aufnahme.json` sind da, `videos/` fehlt, auf den Handys ist gelöscht | offen (gebaut 20.12.2026, an Attrappen geprüft) |

## Bekannte Grenzen

- **Protokoll 2 (18.12.2026):** Die Uhr (UDP) ist nicht geschützt (Vertrag). Wer im selben WLAN ist,
  kann ohne Code nichts aufnehmen, holen oder löschen, aber den Dienst bremsen: Der Server hat
  8 Fäden, eine Verbindung, die schweigt, hält einen davon bis zu 10 s.
- Code, Kennung und Zertifikat lassen sich in der App nicht neu würfeln (nur über „Daten löschen“).
- `vorschau_aufnahme_jedes` gilt höchstens in Höhe der Bildrate (mindestens ein Vorschaubild je
  Sekunde); sonst liefen nach dem Stopp noch zu viele Bilder der letzten Runde nach. Mehr als
  10 JPEG je Sekunde macht der Agent nie, auch bei 1.
- `zoom` geht nur ab Android 11 und nur, wenn die Kamera `zoom_bereich` nennt; sonst gilt 1, und die
  Antwort sagt das. Formate und Bildraten in `info` sind die der Kamera bei Zoom 1.
- `belichtung_max_ns` wirkt nur mit `MANUAL_SENSOR` und gemessener Belichtung; sonst steht in
  `diagnose`, dass es nicht anwendbar war.
- In der Ruhe ist die WLAN-Sperre frei; die erste Antwort danach kann länger dauern (Prüfliste 17).
- Eine leere Datei (Aufnahme ohne Bilder) mit `Range: bytes=0-` ergibt 416, wie der Vertrag es
  sagt; ohne `Range` kommt sie mit 200 und 0 Byte.
- `akku_temperatur_c` ist die Temperatur des Akkus, nicht die des Kamerasensors.

- `belichtung` = `"fest"` mit vorgegebenen Werten ist nicht gebaut. `fokus` = `"fest"` geht seit
  16.12.2026 (Punkt 11); der Leitstand schickt dann den Wert, den er sich je Gerät gemerkt hat.
- Webcams: „gemerkten Wert nehmen“ sperrt nur den Fokus, den die Webcam gerade hat (die
  Laptop-Kamera hat keinen Autofokus).
- Der Leitstand nimmt die erste Kamera aus `info` (meist die hintere, Id `0`); eine Wahl im
  Fenster fehlt.
- Ohne Vorschau-Strom (wenn das Gerät Rekorder + YUV nicht zugleich kann) wird die Belichtung
  nicht gemessen und läuft automatisch im festen Bildratenbereich.
- Rolle Leitgerät (M6) fehlt.
