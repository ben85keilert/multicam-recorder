# Mitwirken

Danke für dein Interesse! Bitte lies vor einem Pull Request die folgenden Punkte.

## Lizenzvereinbarung für Beiträge (CLA)

Dieses Projekt steht unter der [AGPL-3.0](LICENSE), soll aber für den Projektinhaber **dual-lizenzierbar** bleiben (z. B. für eine kommerzielle Lizenz). Deshalb gilt:

**Mit dem Einreichen eines Beitrags (Pull Request, Patch) erklärst du dich einverstanden, dass:**

1. dein Beitrag unter der AGPL-3.0 veröffentlicht wird, **und**
2. du dem Projektinhaber (Benjamin Ebert) ein unwiderrufliches, weltweites, unentgeltliches Recht einräumst, deinen Beitrag auch **unter anderen Lizenzbedingungen** zu verwenden und weiterzulizenzieren (Dual Licensing),
3. du bestätigst, dass du der Urheber des Beitrags bist bzw. das Recht hast, ihn unter diesen Bedingungen einzureichen.

Wer damit nicht einverstanden ist, kann das Projekt selbstverständlich trotzdem unter den Bedingungen der AGPL-3.0 forken.

## Technische Konventionen

- **Nie Videos, Zeiten je Bild, Bewegungsdaten oder Schlüssel committen**, weder eigene noch
  die anderer Personen (README, „Was nie ins Repo kommt“). Nach dem Klonen einmal
  `git config core.hooksPath .githooks` setzen; der Hook hält solche Dateien draußen. Tests
  erzeugen ihre Bilder selbst.
- **Protokoll:** Wer `protokoll/vertrag.md` ändert, ändert die Beispiele in
  `protokoll/beispiele/` mit. Python (`tests/test_protokoll.py`) und Kotlin
  (`android/app/src/test/`) prüfen gegen dieselben Dateien. Unverträgliches erhöht die Nummer
  des Protokolls.
- **Zeitkritisches läuft im Agenten nativ** (Zeit je Bild, Start zur vereinbarten Zeit, Antwort
  der Uhr); umgerechnet wird nur im Leitgerät.
- **Aussagen über Geräte** (Bildrate, Regler, Zeitquelle) nennen, woran sie geprüft sind: Gerät,
  Datum, Befehl. Was nur übersetzt, aber auf keinem Gerät lief, steht so da.
- **Sprache:** Deutsch, auch Code, Kommentare und Commit-Nachrichten.

## Vor dem Pull Request

```bash
uv run pytest
cd android && ./gradlew assembleDebug testDebugUnitTest
```
