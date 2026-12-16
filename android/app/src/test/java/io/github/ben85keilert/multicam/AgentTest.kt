package io.github.ben85keilert.multicam

import org.json.JSONObject
import org.junit.After
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.HttpURLConnection
import java.net.InetAddress
import java.net.URL
import java.security.MessageDigest

/** Agent mit Attrappe der Kamera hinter dem echten HTTP-Server und der echten UDP-Uhr (JVM). */
class AgentTest {
    @get:Rule val tmp = TemporaryFolder()

    class KameraAttrappe : Kamera {
        var startNs = 0L
        var video: File? = null
        var zeiten: File? = null
        var geplant = false
        override fun uhrNs() = System.nanoTime() + 5_000_000_000L
        override fun infos() = listOf(Protokoll.KameraInfo("0", "hinten", "FULL", "REALTIME", true, true,
            listOf(Protokoll.Format(1920, 1080, listOf(30)))))
        override fun einstellen(e: Protokoll.Einstellung): JSONObject =
            JSONObject().put("kamera", e.kamera).put("breite", e.breite).put("hoehe", e.hoehe)
                .put("bildrate", e.bildrate).put("bitrate", e.bitrate).put("fokus", "fest")
                .put("fokus_dioptrien", 0.45).put("belichtung", "fest").put("belichtung_ns", 8000000)
                .put("iso", 400).put("stabilisierung", "aus").put("ton", "aus")
                .put("boost", 100).put("diagnose", JSONObject())
        override fun aufnehmen(startNs: Long, video: File, zeiten: File) {
            this.startNs = startNs; this.video = video; this.zeiten = zeiten; geplant = true
        }
        override fun beenden(): Int {
            video!!.writeBytes(ByteArray(1000) { it.toByte() })
            zeiten!!.writeText(Protokoll.zeitenCsv(listOf(startNs, startNs + 33_333_333)))
            geplant = false
            return 2
        }
        override fun bilder() = if (geplant) 0 else 2
        override fun laeuft() = geplant
        override fun fehler(): String? = null
        override fun vorschauJpeg(): ByteArray = byteArrayOf(0xFF.toByte(), 0xD8.toByte())
    }

    private lateinit var kamera: KameraAttrappe
    private lateinit var agent: Agent
    private lateinit var server: HttpServer
    private lateinit var uhr: UhrDienst
    private val beispiele = File(System.getProperty("beispiele") ?: "../../protokoll/beispiele")

    @Before
    fun auf() {
        kamera = KameraAttrappe()
        uhr = UhrDienst(0) { kamera.uhrNs() }.also { it.starten() }
        agent = Agent(kamera, Ablage(tmp.newFolder("aufnahmen")),
            geraet = { Protokoll.GeraetInfo("Test", "JVM", "Attrappe", 0) },
            udpPort = { uhr.gebundenerPort }, akku = { 0.81 })
        server = HttpServer(0) { agent.bearbeiten(it) }.also { it.starten() }
    }

    @After
    fun ab() {
        server.beenden()
        uhr.beenden()
    }

    private fun anfrage(methode: String, weg: String, koerper: String? = null): Pair<Int, ByteArray> {
        val v = URL("http://127.0.0.1:${server.gebundenerPort}$weg").openConnection() as HttpURLConnection
        v.requestMethod = methode
        if (koerper != null) {
            v.doOutput = true
            v.setRequestProperty("Content-Type", "application/json")
            v.outputStream.use { it.write(koerper.toByteArray()) }
        }
        val status = v.responseCode
        val daten = (if (status < 400) v.inputStream else v.errorStream).use { it.readBytes() }
        return Pair(status, daten)
    }

    private fun json(methode: String, weg: String, koerper: String? = null): Pair<Int, JSONObject> =
        anfrage(methode, weg, koerper).let { (s, d) -> Pair(s, JSONObject(String(d))) }

    private fun beispiel(name: String) = File(beispiele, name).readText()

    @Test
    fun ganzerAblauf() {
        val (s1, info) = json("GET", "/v1/info")
        assertEquals(200, s1)
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("info.json")), info, "info")
        assertEquals("bereit", info.getString("zustand"))

        val (s2, eingestellt) = json("POST", "/v1/einstellen", beispiel("einstellen.json"))
        assertEquals(200, s2)
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("einstellen_antwort.json")), eingestellt, "einstellen")

        val vergangen = JSONObject().put("aufnahme_id", "probe_1").put("start_ns", 1L).toString()
        val (s3, f) = json("POST", "/v1/start", vergangen)
        assertEquals(409, s3)
        assertEquals("start_ns liegt in der Vergangenheit", f.getString("fehler"))

        val start = kamera.uhrNs() + 2_000_000_000L
        assertFalse(agent.nimmtAuf())
        val (s4, _) = json("POST", "/v1/start", JSONObject().put("aufnahme_id", "probe_1").put("start_ns", start).toString())
        assertEquals(200, s4)
        assertTrue(agent.nimmtAuf())  // schon beim Warten: Wegwischen beendet den Dienst nicht
        assertEquals(start, kamera.startNs)
        val (_, z) = json("GET", "/v1/zustand")
        assertEquals("wartet", z.getString("zustand"))
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("zustand.json")), z, "zustand")
        assertEquals(0, json("GET", "/v1/dateien").second.getJSONArray("dateien").length())  // laufende fehlen

        val (s5, stop) = json("POST", "/v1/stop", beispiel("stop.json").replace("2026-12-14_153000", "probe_1"))
        assertEquals(200, s5)
        assertFalse(agent.nimmtAuf())
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("stop_antwort.json")), stop, "stop")

        val dateien = json("GET", "/v1/dateien").second
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("dateien.json")), dateien, "dateien")
        val video = (0 until dateien.getJSONArray("dateien").length())
            .map { dateien.getJSONArray("dateien").getJSONObject(it) }.first { it.getString("name") == "probe_1.mp4" }
        val (s6, daten) = anfrage("GET", "/v1/dateien/probe_1.mp4")
        assertEquals(200, s6)
        val sha = MessageDigest.getInstance("SHA-256").digest(daten).joinToString("") { "%02x".format(it) }
        assertEquals(video.getString("sha256"), sha)
        assertEquals(1000, daten.size)

        assertEquals(409, anfrage("GET", "/v1/dateien/..%2Fx.mp4").first)  // Name verstößt gegen das Protokoll
        assertEquals(200, json("DELETE", "/v1/dateien/probe_1.mp4").first)
        assertEquals(404, anfrage("GET", "/v1/dateien/probe_1.mp4").first)
        assertEquals(404, anfrage("GET", "/v1/gibtsnicht").first)
    }

    @Test
    fun uhrAntwortetMitEigenerZeit() {
        DatagramSocket().use { s ->
            s.soTimeout = 2000
            val vorher = kamera.uhrNs()
            val anfrage = Protokoll.udpPaket(42, 0)
            s.send(DatagramPacket(anfrage, anfrage.size, InetAddress.getLoopbackAddress(), uhr.gebundenerPort))
            val puffer = ByteArray(64)
            val p = DatagramPacket(puffer, puffer.size)
            s.receive(p)
            val (nummer, zeit) = Protokoll.udpLesen(puffer, p.length)
            assertEquals(42L, nummer)
            assertTrue(zeit >= vorher && zeit <= kamera.uhrNs())
        }
    }
}
