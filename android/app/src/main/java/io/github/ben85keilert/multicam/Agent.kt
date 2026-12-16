package io.github.ben85keilert.multicam

import org.json.JSONArray
import org.json.JSONObject
import java.io.File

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
}

/** Zustand und Befehle des Kamera-Agenten nach Protokoll 1; Netz und Kamera kommen von außen. */
class Agent(
    private val kamera: Kamera,
    private val ablage: Ablage,
    private val geraet: () -> Protokoll.GeraetInfo,
    private val udpPort: () -> Int,
    private val akku: () -> Double? = { null },
) {
    private var eingestellt = false
    private var aufnahmeId: String? = null
    private var startNs: Long = 0

    @Synchronized
    fun zustand(): String = when {
        kamera.fehler() != null -> "fehler"
        aufnahmeId != null && kamera.laeuft() && kamera.uhrNs() < startNs -> "wartet"
        aufnahmeId != null && kamera.laeuft() -> "aufnahme"
        eingestellt -> "eingestellt"
        else -> "bereit"
    }

    fun bearbeiten(a: HttpServer.Anfrage): HttpServer.Antwort {
        val json = { j: JSONObject -> HttpServer.Antwort.json(200, j.toString()) }
        return when {
            a.methode == "GET" && a.weg == "/v1/info" ->
                json(Protokoll.info(geraet(), kamera.infos(), udpPort(), zustand()))
            a.methode == "GET" && a.weg == "/v1/zustand" -> json(zustandJson())
            a.methode == "POST" && a.weg == "/v1/einstellen" -> json(einstellen(koerper(a)))
            a.methode == "POST" && a.weg == "/v1/start" -> json(start(koerper(a)))
            a.methode == "POST" && a.weg == "/v1/stop" -> json(stop(koerper(a)))
            a.methode == "GET" && a.weg == "/v1/vorschau.jpg" -> {
                val bild = if (zustand() == "aufnahme") null else kamera.vorschauJpeg()
                if (bild == null) HttpServer.Antwort.json(409, Protokoll.fehler("keine Vorschau").toString())
                else HttpServer.Antwort.bytes("image/jpeg", bild)
            }
            a.methode == "GET" && a.weg == "/v1/dateien" -> json(dateien())
            a.methode == "GET" && a.weg.startsWith("/v1/dateien/") -> {
                val f = ablage.datei(a.weg.removePrefix("/v1/dateien/"))
                if (!f.isFile || laufendeDatei(f.name)) nichtDa() else HttpServer.Antwort.datei(f)
            }
            a.methode == "DELETE" && a.weg.startsWith("/v1/dateien/") -> {
                val name = Protokoll.dateinamePruefen(a.weg.removePrefix("/v1/dateien/"))
                if (laufendeDatei(name) || !ablage.loeschen(name)) nichtDa() else json(Protokoll.ok())
            }
            else -> HttpServer.Antwort.json(404, Protokoll.fehler("unbekannter Weg").toString())
        }
    }

    private fun nichtDa() = HttpServer.Antwort.json(404, Protokoll.fehler("keine solche Datei").toString())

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

    @Synchronized
    fun zustandJson(): JSONObject = JSONObject()
        .put("zustand", zustand())
        .put("aufnahme_id", aufnahmeId ?: JSONObject.NULL)
        .put("bilder", kamera.bilder())
        .put("akku", akku() ?: JSONObject.NULL)
        .put("fehler", kamera.fehler() ?: JSONObject.NULL)

    @Synchronized
    fun einstellen(j: JSONObject): JSONObject {
        if (aufnahmeId != null) throw Protokoll.Fehler("Aufnahme läuft")
        val e = Protokoll.einstellenLesen(j)
        val ist = kamera.einstellen(e)
        eingestellt = true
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
        return Protokoll.ok()
    }

    @Synchronized
    fun stop(j: JSONObject): JSONObject {
        val id = Protokoll.stopLesen(j)
        if (id != aufnahmeId) throw Protokoll.Fehler("keine Aufnahme $id")
        val bilder = kamera.beenden()
        aufnahmeId = null
        return Protokoll.ok().put("bilder", bilder)
            .put("dateien", JSONArray(listOf("$id.mp4", "${id}_zeiten.csv")))
    }

    fun dateien(): JSONObject {
        val laufend = synchronized(this) { aufnahmeId }
        val liste = JSONArray()
        for ((name, groesse, sha) in ablage.liste(ausser = laufend)) {
            liste.put(JSONObject().put("name", name).put("groesse", groesse).put("sha256", sha))
        }
        return JSONObject().put("dateien", liste)
    }
}
