# CLAUDE.md — multicam-recorder

Leitstand (Python, PySide6) und Android-Kamera-Agent (Kotlin) für Aufnahmen mit mehreren
Kameras, offline. **Öffentlich.** Aufbau: `README.md`; Plan, Entscheidungen, Stand: `docs/plan.md`;
Protokoll: `protokoll/vertrag.md`.

## Befehle

```bash
uv run pytest                                   # alle Prüfungen (≈ 1 min)
uv run leitstand                                # Fenster
uv run python -m leitstand.kern.attrappe        # Attrappe eines Handys
uv run python -m leitstand.kern.tafel docs/tafeln   # Vorlagen neu schreiben (nach Änderung in tafel.py)
cd android && ./gradlew assembleDebug testDebugUnitTest   # App bauen und prüfen
```

## Regeln

1. **Nie Videos, Zeiten je Bild, Bewegungsdaten oder Schlüssel committen** (`.gitignore`,
   `.githooks/pre-commit`). Proben mit echten Kameras nur mit Bens Zustimmung, in den Scratchpad,
   danach löschen.
2. **Protokoll:** Wer den Vertrag ändert, ändert die Beispiele in `protokoll/beispiele/` mit;
   Python (`tests/test_protokoll.py`) und Kotlin (`android/app/src/test/`) prüfen gegen dieselben
   Dateien. Unverträgliches erhöht die Nummer des Protokolls.
3. **Zeitkritisches im Agenten nativ** (Zeit je Bild, Start zur vereinbarten Zeit, Antwort der
   Uhr); umgerechnet wird nur im Leitgerät.
4. **Aussagen über Geräte** (Bildrate, Regler, Zeitquelle) nennen, woran sie geprüft sind:
   Gerät, Datum, Befehl. Was nur übersetzt, aber auf keinem Gerät lief, steht so da.
5. Preise, Lizenzen und Versionen nicht aus dem Gedächtnis: nachsehen, Quelle dazu.

## Arbeitsweise

Deutsch — Code, Kommentare, Texte, Commit-Nachrichten. Direkt auf `main`. Tests und Commit
getrennt; nach einem fertigen Auftrag committen und pushen, nur die eigenen Dateien einzeln
genannt. Commit-Nachrichten behalten `Co-Authored-By` und den Link auf die Sitzung.
