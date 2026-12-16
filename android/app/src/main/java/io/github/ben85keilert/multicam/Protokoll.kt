package io.github.ben85keilert.multicam

import org.json.JSONArray
import org.json.JSONObject
import java.nio.ByteBuffer
import java.nio.ByteOrder

/**
 * Protokoll 1 zwischen Leitgerät und Kamera-Agent (protokoll/vertrag.md).
 * Ohne Android-Klassen außer org.json, damit die Tests auf der JVM laufen.
 */
object Protokoll {
    const val NUMMER = 1
    const val DIENST = "_multicam._tcp."
    const val HTTP_PORT = 8765
    const val UDP_PORT = 8766
    const val UDP_LAENGE = 16
    private val MAGIE = byteArrayOf('M'.code.toByte(), 'C'.code.toByte(), 'U'.code.toByte(), '1'.code.toByte())
    private val ID = Regex("^[A-Za-z0-9_-]{1,64}$")
    val FEST_ODER_MESSEN = setOf("fest", "messen_dann_fest")

    class Fehler(text: String) : IllegalArgumentException(text)

    // ------------------------------------------------------------------ UDP-Uhr

    fun udpPaket(nummer: Long, zeitNs: Long): ByteArray =
        ByteBuffer.allocate(UDP_LAENGE).order(ByteOrder.BIG_ENDIAN)
            .put(MAGIE).putInt(nummer.toInt()).putLong(zeitNs).array()

    /** (Nummer, Zeit) aus einem Paket; Nummer als vorzeichenlose 32 Bit. */
    fun udpLesen(paket: ByteArray, laenge: Int = paket.size): Pair<Long, Long> {
        if (laenge != UDP_LAENGE) throw Fehler("UDP-Paket hat $laenge statt $UDP_LAENGE Byte")
        val b = ByteBuffer.wrap(paket, 0, laenge).order(ByteOrder.BIG_ENDIAN)
        val magie = ByteArray(4).also { b.get(it) }
        if (!magie.contentEquals(MAGIE)) throw Fehler("UDP-Paket ohne Kennung MCU1")
        return Pair(b.int.toLong() and 0xFFFFFFFFL, b.long)
    }

    // ------------------------------------------------------------------ Namen

    fun aufnahmeIdPruefen(id: String): String {
        if (!ID.matches(id)) throw Fehler("ungültige aufnahme_id: $id")
        return id
    }

    fun dateinamePruefen(name: String): String {
        when {
            name.endsWith("_zeiten.csv") -> aufnahmeIdPruefen(name.removeSuffix("_zeiten.csv"))
            name.endsWith(".mp4") -> aufnahmeIdPruefen(name.removeSuffix(".mp4"))
            else -> throw Fehler("unerwarteter Dateiname: $name")
        }
        return name
    }

    // ------------------------------------------------------------------ Befehle

    data class Einstellung(
        val kamera: String,
        val breite: Int,
        val hoehe: Int,
        val bildrate: Int,
        val bitrate: Int,
        val fokus: String,
        val belichtung: String,
        /** Nur bei fokus = "fest": Wert für LENS_FOCUS_DISTANCE, Einheit nach `fokus_kalibrierung`. */
        val fokusDioptrien: Double? = null,
    )

    data class Start(val aufnahmeId: String, val startNs: Long)

    private fun JSONObject.text(feld: String): String {
        if (!has(feld)) throw Fehler("Feld $feld fehlt")
        val w = get(feld)
        if (w !is String) throw Fehler("$feld ist kein Text")
        return w
    }

    private fun JSONObject.ganz(feld: String): Long {
        if (!has(feld)) throw Fehler("Feld $feld fehlt")
        return when (val w = get(feld)) {
            is Int -> w.toLong()
            is Long -> w
            is java.math.BigInteger -> w.toLong()
            else -> throw Fehler("$feld ist keine ganze Zahl")
        }
    }

    private fun JSONObject.zahl(feld: String): Double {
        if (!has(feld)) throw Fehler("Feld $feld fehlt")
        val w = get(feld)
        if (w !is Number) throw Fehler("$feld ist keine Zahl")
        val d = w.toDouble()
        if (d.isNaN() || d.isInfinite()) throw Fehler("$feld ist keine endliche Zahl")
        return d
    }

    fun einstellenLesen(j: JSONObject): Einstellung {
        val e = Einstellung(
            kamera = j.text("kamera"),
            breite = j.ganz("breite").toInt(),
            hoehe = j.ganz("hoehe").toInt(),
            bildrate = j.ganz("bildrate").toInt(),
            bitrate = if (j.has("bitrate")) j.ganz("bitrate").toInt() else 20_000_000,
            fokus = j.text("fokus"),
            belichtung = j.text("belichtung"),
            fokusDioptrien = if (j.optString("fokus") == "fest") j.zahl("fokus_dioptrien") else null,
        )
        if (e.fokusDioptrien != null && e.fokusDioptrien < 0) throw Fehler("fokus_dioptrien < 0")
        if (e.fokus !in FEST_ODER_MESSEN) throw Fehler("fokus=${e.fokus}")
        if (e.belichtung !in FEST_ODER_MESSEN) throw Fehler("belichtung=${e.belichtung}")
        if (e.breite <= 0 || e.hoehe <= 0 || e.bildrate <= 0) throw Fehler("Größe oder Bildrate ungültig")
        return e
    }

    fun startLesen(j: JSONObject): Start =
        Start(aufnahmeIdPruefen(j.text("aufnahme_id")), j.ganz("start_ns"))

    fun stopLesen(j: JSONObject): String = aufnahmeIdPruefen(j.text("aufnahme_id"))

    fun ok(): JSONObject = JSONObject().put("ok", true)

    fun fehler(text: String): JSONObject = JSONObject().put("ok", false).put("fehler", text)

    // ------------------------------------------------------------------ Antworten

    data class Format(val breite: Int, val hoehe: Int, val bildraten: List<Int>)

    data class KameraInfo(
        val id: String,
        val richtung: String,
        val stufe: String,
        val zeitquelle: String,
        val stabilisierungAbschaltbar: Boolean,
        val fokusFestMoeglich: Boolean,
        val formate: List<Format>,
        /** LENS_INFO_FOCUS_DISTANCE_CALIBRATION: UNCALIBRATED, APPROXIMATE oder CALIBRATED. */
        val fokusKalibrierung: String = "UNCALIBRATED",
        /** LENS_INFO_MINIMUM_FOCUS_DISTANCE, nächster Fokus in derselben Einheit; 0 = Fixfokus. */
        val fokusNaechster: Double = 0.0,
    )

    data class GeraetInfo(val name: String, val hersteller: String, val modell: String, val android: Int)

    fun info(geraet: GeraetInfo, kameras: List<KameraInfo>, udpPort: Int, zustand: String): JSONObject {
        val liste = JSONArray()
        for (k in kameras) {
            val formate = JSONArray()
            for (f in k.formate) {
                formate.put(JSONObject().put("breite", f.breite).put("hoehe", f.hoehe)
                    .put("bildraten", JSONArray(f.bildraten)))
            }
            liste.put(JSONObject()
                .put("id", k.id).put("richtung", k.richtung).put("stufe", k.stufe)
                .put("zeitquelle", k.zeitquelle)
                .put("stabilisierung_abschaltbar", k.stabilisierungAbschaltbar)
                .put("fokus_fest_moeglich", k.fokusFestMoeglich)
                .put("fokus_kalibrierung", k.fokusKalibrierung)
                .put("fokus_naechster", k.fokusNaechster)
                .put("formate", formate))
        }
        return JSONObject()
            .put("protokoll", NUMMER)
            .put("geraet", JSONObject().put("name", geraet.name).put("hersteller", geraet.hersteller)
                .put("modell", geraet.modell).put("android", geraet.android))
            .put("uhr_udp_port", udpPort)
            .put("zustand", zustand)
            .put("kameras", liste)
    }

    fun zeitenCsv(zeiten: List<Long>): String {
        val sb = StringBuilder("bild,zeit_ns\n")
        zeiten.forEachIndexed { i, t -> sb.append(i).append(',').append(t).append('\n') }
        return sb.toString()
    }
}
