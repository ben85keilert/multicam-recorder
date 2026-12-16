package io.github.ben85keilert.multicam

import org.json.JSONObject
import java.io.File
import java.security.MessageDigest

/**
 * Was ein Release auf GitHub enthält und ob es neuer ist als die laufende App
 * (android/README.md, „Aktualisieren“). Ohne Android-Klassen außer org.json, damit die Tests auf
 * der JVM laufen; Netz und Installation liegen in [Selbstaktualisierung].
 *
 * Ein Release (Tag `v<version>`, angelegt mit `android/veroeffentlichen.sh`) trägt zwei Dateien:
 * [APK] und [BESCHREIBUNG] = `{"version_code": 42, "version_name": "0.2.0", "sha256": "…"}`.
 */
object Aktualisierung {
    const val REPO = "ben85keilert/multicam-recorder"
    const val NEUESTES = "https://api.github.com/repos/$REPO/releases/latest"
    const val APK = "multicam-agent.apk"
    const val BESCHREIBUNG = "aktualisierung.json"

    class Fehler(text: String) : Exception(text)

    data class Angebot(val versionCode: Int, val versionName: String, val sha256: String, val apkUrl: String)

    /** Adressen der Dateien aus der Antwort von `releases/latest` (Name → browser_download_url). */
    fun dateien(release: JSONObject): Map<String, String> {
        val liste = release.optJSONArray("assets") ?: throw Fehler("Release ohne Dateien")
        return (0 until liste.length()).associate { i ->
            val a = liste.getJSONObject(i)
            a.getString("name") to a.getString("browser_download_url")
        }
    }

    fun beschreibungUrl(release: JSONObject): String =
        dateien(release)[BESCHREIBUNG] ?: throw Fehler("Release ohne $BESCHREIBUNG")

    fun angebot(release: JSONObject, beschreibung: JSONObject): Angebot {
        val apk = dateien(release)[APK] ?: throw Fehler("Release ohne $APK")
        val sha = beschreibung.optString("sha256").lowercase()
        if (!Regex("^[0-9a-f]{64}$").matches(sha)) throw Fehler("sha256 fehlt oder ist ungültig")
        val code = beschreibung.opt("version_code")
        if (code !is Int || code <= 0) throw Fehler("version_code fehlt oder ist ungültig")
        return Angebot(code, beschreibung.optString("version_name", "?"), sha, apk)
    }

    /** Nur echte Updates: Android lehnt ein älteres oder gleiches versionCode ohnehin ab. */
    fun istNeuer(angebot: Angebot, installiert: Int): Boolean = angebot.versionCode > installiert

    fun sha256(datei: File): String {
        val md = MessageDigest.getInstance("SHA-256")
        datei.inputStream().use { ein ->
            val puffer = ByteArray(1 shl 16)
            while (true) {
                val n = ein.read(puffer)
                if (n < 0) break
                md.update(puffer, 0, n)
            }
        }
        return md.digest().joinToString("") { "%02x".format(it) }
    }

    /** Nicht während einer Aufnahme und nicht, solange der Leitstand gerade arbeitet. */
    fun darfJetzt(zustand: String, msSeitLetzterAnfrage: Long, ruheMs: Long = 15 * 60_000L): Boolean =
        zustand !in setOf("wartet", "aufnahme") && msSeitLetzterAnfrage >= ruheMs
}
