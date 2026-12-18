package io.github.ben85keilert.multicam

import java.io.File
import java.security.MessageDigest

/** Dateien der Aufnahmen im App-eigenen Speicher; Namen nur nach Protokoll (kein Pfad von außen). */
class Ablage(val ordner: File) {
    private data class Merk(val groesse: Long, val geaendert: Long, val sha256: String)
    private val pruefsummen = HashMap<String, Merk>()

    init {
        ordner.mkdirs()
    }

    fun datei(name: String): File = File(ordner, Protokoll.dateinamePruefen(name))

    /** Je Datei eine Sperre: Zwei Fäden rechnen dieselbe Datei nicht doppelt, verschiedene nebeneinander. */
    private val sperren = java.util.concurrent.ConcurrentHashMap<String, Any>()

    private fun gemerkt(datei: File): String? = synchronized(this) {
        pruefsummen[datei.name]?.takeIf { it.groesse == datei.length() && it.geaendert == datei.lastModified() }?.sha256
    }

    /** Wahr, wenn die Prüfsumme dieser Datei schon gerechnet ist (für die Prüfung des Vorrechnens). */
    fun hatPruefsumme(datei: File): Boolean = gemerkt(datei) != null

    /**
     * SHA-256 der Datei, einmal gerechnet und gemerkt. Gerechnet wird außerhalb der Sperre der
     * Ablage, damit Löschen und andere Dateien nicht so lange warten, wie eine große Datei braucht.
     */
    fun pruefsumme(datei: File): String = synchronized(sperren.getOrPut(datei.name) { Any() }) {
        gemerkt(datei)?.let { return it }
        val groesse = datei.length()
        val geaendert = datei.lastModified()
        val md = MessageDigest.getInstance("SHA-256")
        datei.inputStream().use { ein ->
            val puffer = ByteArray(1 shl 16)
            while (true) {
                val n = ein.read(puffer)
                if (n < 0) break
                md.update(puffer, 0, n)
            }
        }
        val hex = md.digest().joinToString("") { "%02x".format(it) }
        synchronized(this) { pruefsummen[datei.name] = Merk(groesse, geaendert, hex) }
        hex
    }

    /** Fertige Dateien; die Dateien der laufenden Aufnahme `ausser` fehlen in der Liste. */
    fun liste(ausser: String? = null): List<Triple<String, Long, String>> =
        (ordner.listFiles() ?: emptyArray())
            .filter { f ->
                f.isFile && runCatching { Protokoll.dateinamePruefen(f.name) }.isSuccess &&
                    (ausser == null || (f.name != "$ausser.mp4" && f.name != "${ausser}_zeiten.csv"))
            }
            .sortedBy { it.name }
            .map { Triple(it.name, it.length(), pruefsumme(it)) }

    @Synchronized
    fun loeschen(name: String): Boolean {
        pruefsummen.remove(name)
        return datei(name).delete()
    }
}
