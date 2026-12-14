# Kamera-Agent für Android

Kotlin, Camera2, ohne Bibliotheken zur Laufzeit. Nimmt auf Befehl des Leitstands auf: feste
Bildrate, Fokus und Belichtung gesperrt, Stabilisierung und Ton aus, je Bild die Sensorzeit.
Die Dateien bleiben im Speicher der App (`filesDir/aufnahmen`), nicht in der Galerie, nicht in
der Sicherung; der Leitstand holt sie ab und löscht sie danach. Protokoll:
[`../protokoll/vertrag.md`](../protokoll/vertrag.md).

**Stand 14.12.2026: übersetzt (`assembleDebug`, Lint ohne Fehler), Tests auf der JVM grün,
gegen den Python-Leitstand auf der JVM geprüft (Kamera dort als Attrappe). Auf keinem Handy
gelaufen.** Alles, was Camera2, MediaRecorder, Drehung und Dienst betrifft, ist erst mit der
Prüfliste unten belegt.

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
„Multicam-Agent bereit“) und zeigt groß `IP:8765` für den Leitstand.

## Aufbau

| Datei | Was |
|---|---|
| `Protokoll.kt` | Vertrag: UDP-Pakete, Namen, Befehle lesen, Antworten bauen (JVM-prüfbar) |
| `HttpServer.kt` | kleiner HTTP/1.1-Server, eine Anfrage je Verbindung (JVM-prüfbar) |
| `UhrDienst.kt` | Antwort auf Uhr-Anfragen mit der eigenen Zeit (JVM-prüfbar) |
| `Ablage.kt` | Dateien der Aufnahmen, Prüfsummen (JVM-prüfbar) |
| `Agent.kt` | Zustände und Befehle; Schnittstelle `Kamera` (JVM-prüfbar mit Attrappe) |
| `Kamera2.kt` | Camera2 + MediaRecorder: Einstellen, Sperren, Aufnahme, Zeit je Bild, Vorschau |
| `AgentDienst.kt` | Vordergrunddienst „camera“, Wach- und WLAN-Sperre, mDNS-Ankündigung |
| `MainActivity.kt` | ein Bildschirm: Name, Adresse, Zustand, Vorschau |

Uhr des Agenten: die Uhr der Sensorzeit — `elapsedRealtimeNanos` bei Zeitquelle `REALTIME`,
sonst `System.nanoTime` (*ungeprüft*, ob das bei `UNKNOWN` stimmt; der Leitstand warnt dann).

## Prüfliste am Handy

Erst Pixel 10, dann Handy 2. Jede Zeile mit Datum und Ergebnis eintragen.

| # | Prüfen | Wie | Ergebnis |
|---|---|---|---|
| 1 | App startet, Dienst läuft, Adresse wird gezeigt | installieren, öffnen, Erlaubnisse geben | |
| 2 | Leitstand findet das Handy | `uv run leitstand`: erscheint von selbst (mDNS), sonst „Adresse …“ | |
| 3 | Einstellen | 1920 × 1080, 30 Bilder/s, „Einstellen“: Protokoll im Leitstand zeigt `belichtung: fest` und ISO, `fokus: fest`; Vorschau erscheint | |
| 4 | Aufnahme 30 s | Start, Stopp: keine Warnung im Leitstand; `aufnahme.json`: Bilder im Video = Zeiten, Bildrate 30,0, keine Lücken, Drift in ppm | |
| 5 | feste Bildrate im Video | `ffprobe` auf `roh/cam0N.mp4`: `r_frame_rate` = `avg_frame_rate` | |
| 6 | Bildschirm aus während der Aufnahme | Handy sperren, 30 s, Stopp | |
| 7 | Hochformat | Handy hochkant: `videos/cam0N.mp4` steht aufrecht | |
| 8 | Zwei Handys + Webcam zugleich | Klatschen oder Arm fallen lassen: in `videos/` im selben Bild (± 1) | |
| 9 | Aufgeräumt | nach dem Einsammeln: App-Info → Speicher klein; nichts in Google Fotos | |
| 10 | Wenig Licht | Abend, Lampe: Bildrate bleibt 30 (Belichtung höchstens 0,9 Bilddauer, ISO gleicht aus) | |

## Bekannte Grenzen

- `fokus`/`belichtung` = `"fest"` mit vorgegebenen Werten ist nicht gebaut; der Leitstand schickt
  immer `"messen_dann_fest"`.
- Der Leitstand nimmt die erste Kamera aus `info` (meist die hintere, Id `0`); eine Wahl im
  Fenster fehlt.
- Ohne Vorschau-Strom (wenn das Gerät Rekorder + YUV nicht zugleich kann) wird die Belichtung
  nicht gemessen und läuft automatisch im festen Bildratenbereich.
- Rolle Leitgerät (M6) fehlt.
