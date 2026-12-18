package io.github.ben85keilert.multicam

import org.json.JSONArray
import org.json.JSONObject
import java.io.File
import java.security.MessageDigest
import java.util.Locale

/** Was der Agent von der Kamera braucht; auf dem Handy [Kamera2], in Tests eine Attrappe. */
interface Kamera {
    /** Uhr der Zeitstempel je Bild (ns); dieselbe Uhr beantwortet die Uhr-Anfragen. */
    fun uhrNs(): Long
    fun infos(): List<Protokoll.KameraInfo>
    /** Legt Kamera, Format und Regler fest; blockiert, bis die Werte gemessen und gesperrt sind. */
    fun einstellen(e: Protokoll.Einstellung): JSONObject
    /** Nimmt ab [startNs] (Uhr [uhrNs]) auf; kehrt sofort zurück. */
    fun aufnehmen(startNs: Long, video: File, zeiten: File)
    /** Beendet die Aufnahme, schreibt beide Dateien zu Ende; gibt die Zahl der Bilder zurück. */
    fun beenden(): Int
    fun bilder(): Int
    fun laeuft(): Boolean
    fun fehler(): String?
    fun vorschauJpeg(): ByteArray?
    /** Schließt die Kamera zum Stromsparen; danach braucht es wieder [einstellen]. */
    fun ruhen()
    /** Wahr, wenn während der Aufnahme Vorschaubilder kommen (`vorschau_aufnahme_jedes` > 0 gilt). */
    fun vorschauInAufnahme(): Boolean
}

/**
 * Zustand und Befehle des Kamera-Agenten nach Protokoll 2; Netz und Kamera kommen von außen.
 *
 * [schluessel]: was im Kopf `Authorization: Multicam <hex>` stehen muss (`null` = keine Prüfung,
 * nur für Tests). [beweis]: Antwort auf `GET /v2/kopplung`. [uhrMs]: gleichmäßig laufende Uhr für
 * die Ruhe nach Zeit. [beiRuhe]: Rückruf mit `true`, wenn die Kamera in die Ruhe geht, mit `false`,
 * wenn `einstellen` sie weckt.
 */
class Agent(
    private val kamera: Kamera,
    private val ablage: Ablage,
    private val geraet: () -> Protokoll.GeraetInfo,
    private val udpPort: () -> Int,
    private val akku: () -> Double? = { null },
    private val schluessel: String? = null,
    private val beweis: String = "",
    private val uhrMs: () -> Long = { System.nanoTime() / 1_000_000 },
    private val akkuTemperatur: () -> Double? = { null },
    private val waerme: () -> Int? = { null },
    private val beiRuhe: (Boolean) -> Unit = {},
    /** Wartezeit vor „nicht gekoppelt“ (Vertrag: eine halbe Sekunde); Tests kürzen sie. */
    private val abweisenMs: Long = 500,
) {
    private var eingestellt = false
    private var inRuhe = false
    private var aufnahmeId: String? = null
    private var startNs: Long = 0
    private var ruheNachS = 0
    private var letzterBefehlMs = uhrMs()

    @Synchronized
    fun zustand(): String = when {
        kamera.fehler() != null -> "fehler"
        aufnahmeId != null && kamera.laeuft() && kamera.uhrNs() < startNs -> "wartet"
        aufnahmeId != null && kamera.laeuft() -> "aufnahme"
        eingestellt -> "eingestellt"
        inRuhe -> "ruhe"
        else -> "bereit"
    }

    fun bearbeiten(a: HttpServer.Anfrage): HttpServer.Antwort {
        val json = { j: JSONObject -> HttpServer.Antwort.json(200, j.toString()) }
        val w = Protokoll.WEG
        // offen ist nur `info`: Das Leitgerät muss sehen, wer da ist, bevor es koppelt
        if (a.methode == "GET" && a.weg == "$w/info") {
            return json(Protokoll.info(geraet(), kamera.infos(), udpPort(), zustand()))
        }
        if (!gekoppelt(a)) {
            // gegen Durchprobieren; außerhalb jeder Sperre, damit die übrigen Anfragen weiterlaufen
            if (abweisenMs > 0) Thread.sleep(abweisenMs)
            return HttpServer.Antwort.json(401, Protokoll.fehler("nicht gekoppelt").toString())
        }
        return when {
            a.methode == "GET" && a.weg == "$w/kopplung" -> json(Protokoll.ok().put("beweis", beweis))
            a.methode == "GET" && a.weg == "$w/zustand" -> json(zustandJson())
            a.methode == "POST" && a.weg == "$w/einstellen" -> json(einstellen(koerper(a)))
            a.methode == "POST" && a.weg == "$w/start" -> json(start(koerper(a)))
            a.methode == "POST" && a.weg == "$w/stop" -> json(stop(koerper(a)))
            a.methode == "POST" && a.weg == "$w/ruhe" -> json(ruhe())
            a.methode == "GET" && a.weg == "$w/vorschau.jpg" -> vorschau()
            a.methode == "GET" && a.weg == "$w/dateien" -> json(dateien())
            a.methode == "GET" && a.weg.startsWith("$w/dateien/") -> dateiHolen(a)
            a.methode == "DELETE" && a.weg.startsWith("$w/dateien/") -> {
                val name = Protokoll.dateinamePruefen(a.weg.removePrefix("$w/dateien/"))
                if (laufendeDatei(name) || !ablage.loeschen(name)) nichtDa() else {
                    befehlGesehen()
                    json(Protokoll.ok())
                }
            }
            else -> HttpServer.Antwort.json(404, Protokoll.fehler("unbekannter Weg").toString())
        }
    }

    /** Prüft den Kopf `Authorization: Multicam <Schlüssel>`; der Vergleich dauert immer gleich lang. */
    private fun gekoppelt(a: HttpServer.Anfrage): Boolean {
        val soll = schluessel ?: return true
        val kopf = a.kopf["authorization"] ?: return false
        val teile = kopf.trim().split(Regex("\\s+"), limit = 2)
        if (teile.size != 2 || !teile[0].equals("Multicam", ignoreCase = true)) return false
        return MessageDigest.isEqual(
            teile[1].trim().lowercase(Locale.ROOT).toByteArray(Charsets.US_ASCII),
            soll.lowercase(Locale.ROOT).toByteArray(Charsets.US_ASCII))
    }

    private fun nichtDa() = HttpServer.Antwort.json(404, Protokoll.fehler("keine solche Datei").toString())

    private fun vorschau(): HttpServer.Antwort {
        val z = zustand()
        val grund = when {
            z == "ruhe" -> "ruhe"
            z == "aufnahme" && !kamera.vorschauInAufnahme() -> "keine Vorschau"
            else -> null
        }
        val bild = if (grund == null) kamera.vorschauJpeg() else null
        return if (bild == null) HttpServer.Antwort.json(409, Protokoll.fehler(grund ?: "keine Vorschau").toString())
        else HttpServer.Antwort.bytes("image/jpeg", bild)
    }

    /** Ganze Datei oder, mit `Range: bytes=<n>-`, ihr Rest ab Byte n (Vertrag, „Datei holen ab einer Stelle“). */
    private fun dateiHolen(a: HttpServer.Anfrage): HttpServer.Antwort {
        val f = ablage.datei(a.weg.removePrefix("${Protokoll.WEG}/dateien/"))
        if (!f.isFile || laufendeDatei(f.name)) return nichtDa()
        befehlGesehen()
        val ab = a.kopf["range"]?.let { BEREICH.matchEntire(it.trim()) }?.groupValues?.get(1)?.toLong()
        val groesse = f.length()
        val antwort = when {
            ab == null -> HttpServer.Antwort.datei(f)  // kein oder ein anderer Range: ganze Datei
            ab >= groesse -> HttpServer.Antwort.json(416,
                Protokoll.fehler("Stelle $ab liegt hinter dem Ende ($groesse)").toString(),
                mapOf("Content-Range" to "bytes */$groesse"))
            else -> HttpServer.Antwort.dateiAb(f, ab)
        }
        // eine lange Übertragung zählt bis zu ihrem Ende als Befehl, nicht nur bis zu ihrem Anfang
        return antwort.mitDanach { befehlGesehen() }
    }

    /** Wahr von „start“ bis „stop“, auch solange der Start noch aussteht; dann bleibt der Dienst beim Wegwischen. */
    @Synchronized
    fun nimmtAuf(): Boolean = aufnahmeId != null

    @Synchronized
    private fun laufendeDatei(name: String): Boolean {
        val id = aufnahmeId ?: return false
        return name == "$id.mp4" || name == "${id}_zeiten.csv"
    }

    private fun koerper(a: HttpServer.Anfrage): JSONObject =
        try {
            JSONObject(String(a.koerper, Charsets.UTF_8))
        } catch (f: Exception) {
            throw Protokoll.Fehler("Körper ist kein JSON-Objekt")
        }

    // ------------------------------------------------------------------ Ruhe

    /** Ab hier zählt die Zeit bis zur Ruhe neu (Vertrag: einstellen, start, stop, Datei holen oder löschen). */
    @Synchronized
    private fun befehlGesehen() {
        letzterBefehlMs = uhrMs()
    }

    /** Sekunden bis zur Ruhe; `null`, wenn keine ansteht (nicht eingestellt, Aufnahme, `ruhe_nach_s` = 0). */
    @Synchronized
    fun ruheInS(): Int? {
        if (!eingestellt || aufnahmeId != null || ruheNachS <= 0) return null
        val restMs = letzterBefehlMs + ruheNachS * 1000L - uhrMs()
        return ((maxOf(0L, restMs) + 999) / 1000).toInt()
    }

    /** Vom Dienst alle paar Sekunden gerufen: schließt die Kamera, wenn lange kein Befehl kam. Wahr, wenn sie jetzt ruht. */
    @Synchronized
    fun ruhePruefen(): Boolean {
        if (ruheInS() != 0) return false
        schlafenLegen()
        return true
    }

    /**
     * Unter der Sperre des Agenten, wie das Wecken in [einstellen]: So überholt ein „ruht“ nie ein
     * „geweckt“. Der Rückruf [beiRuhe] darf deshalb den Agenten nicht selbst rufen.
     */
    private fun schlafenLegen() {
        kamera.ruhen()
        val vorher = inRuhe
        inRuhe = eingestellt || inRuhe
        eingestellt = false
        if (inRuhe && !vorher) beiRuhe(true)
    }

    /** `POST /v2/ruhe`: Kamera jetzt schließen. War sie eingestellt, heißt der Zustand danach `ruhe`, sonst weiter `bereit`. */
    @Synchronized
    fun ruhe(): JSONObject {
        if (aufnahmeId != null) throw Protokoll.Fehler("Aufnahme läuft")
        schlafenLegen()
        return Protokoll.ok()
    }

    // ------------------------------------------------------------------ Befehle

    @Synchronized
    fun zustandJson(): JSONObject = JSONObject()
        .put("zustand", zustand())
        .put("aufnahme_id", aufnahmeId ?: JSONObject.NULL)
        .put("bilder", kamera.bilder())
        .put("akku", akku() ?: JSONObject.NULL)
        .put("fehler", kamera.fehler() ?: JSONObject.NULL)
        .put("akku_temperatur_c", akkuTemperatur() ?: JSONObject.NULL)
        .put("waerme", waerme() ?: JSONObject.NULL)
        .put("ruhe_in_s", ruheInS() ?: JSONObject.NULL)

    @Synchronized
    fun einstellen(j: JSONObject): JSONObject {
        if (aufnahmeId != null) throw Protokoll.Fehler("Aufnahme läuft")
        val e = Protokoll.einstellenLesen(j)
        // Wecken: Die WLAN-Sperre soll gelten, bevor die Kamera aufgeht. Scheitert das Einstellen,
        // bleibt es bei der Ruhe.
        val geweckt = inRuhe
        if (geweckt) beiRuhe(false)
        val ist = try {
            kamera.einstellen(e)
        } catch (f: Exception) {
            if (geweckt) beiRuhe(true)
            throw f
        }
        eingestellt = true
        inRuhe = false
        ruheNachS = e.ruheNachS
        letzterBefehlMs = uhrMs()
        if (!ist.has("ruhe_nach_s")) ist.put("ruhe_nach_s", e.ruheNachS)
        return Protokoll.ok().put("einstellung", ist)
    }

    @Synchronized
    fun start(j: JSONObject): JSONObject {
        val s = Protokoll.startLesen(j)
        if (!eingestellt) throw Protokoll.Fehler("erst einstellen")
        if (aufnahmeId != null) throw Protokoll.Fehler("Aufnahme läuft schon")
        if (s.startNs <= kamera.uhrNs()) throw Protokoll.Fehler("start_ns liegt in der Vergangenheit")
        val video = ablage.datei("${s.aufnahmeId}.mp4")
        if (video.exists()) throw Protokoll.Fehler("Aufnahme ${s.aufnahmeId} gibt es schon")
        kamera.aufnehmen(s.startNs, video, ablage.datei("${s.aufnahmeId}_zeiten.csv"))
        aufnahmeId = s.aufnahmeId
        startNs = s.startNs
        letzterBefehlMs = uhrMs()
        return Protokoll.ok()
    }

    @Synchronized
    fun stop(j: JSONObject): JSONObject {
        val id = Protokoll.stopLesen(j)
        if (id != aufnahmeId) throw Protokoll.Fehler("keine Aufnahme $id")
        val bilder = kamera.beenden()
        aufnahmeId = null
        letzterBefehlMs = uhrMs()
        val namen = listOf("$id.mp4", "${id}_zeiten.csv")
        // Prüfsummen schon jetzt rechnen: Die Dateiliste, die der Leitstand gleich holt, wartet
        // sonst bei langen Aufnahmen so lange, wie das Lesen der ganzen Datei dauert
        Thread({
            for (name in namen) runCatching { ablage.datei(name).takeIf { it.isFile }?.let { ablage.pruefsumme(it) } }
        }, "pruefsummen").apply { isDaemon = true }.start()
        return Protokoll.ok().put("bilder", bilder).put("dateien", JSONArray(namen))
    }

    fun dateien(): JSONObject {
        val laufend = synchronized(this) { aufnahmeId }
        val liste = JSONArray()
        for ((name, groesse, sha) in ablage.liste(ausser = laufend)) {
            liste.put(JSONObject().put("name", name).put("groesse", groesse).put("sha256", sha))
        }
        return JSONObject().put("dateien", liste)
    }

    private companion object {
        /** Nur diese Form von `Range` gilt; höchstens 18 Ziffern, damit die Zahl in einen Long passt. */
        val BEREICH = Regex("bytes=(\\d{1,18})-")
    }
}
