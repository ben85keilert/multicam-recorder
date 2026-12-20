package io.github.ben85keilert.multicam

import org.json.JSONObject
import org.junit.After
import org.junit.Assert.assertArrayEquals
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Before
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetAddress
import java.security.MessageDigest

/**
 * Agent mit Attrappe der Kamera hinter dem echten HTTPS-Server und der echten UDP-Uhr (JVM):
 * Protokoll 2 mit Zertifikat, Kopplung und Schlüssel im Kopf.
 */
class AgentTest {
    @get:Rule val tmp = TemporaryFolder()

    /** Kamera ohne Kamera: merkt sich, was der Agent ruft, und schreibt beim Stopp Dateien der gewünschten Größe. */
    class KameraAttrappe(private val videoBytes: Int = 1000, private val bilderPlan: Int = 2) : Kamera {
        var startNs = 0L
        var video: File? = null
        var zeiten: File? = null
        var geplant = false
        /** Vorsprung der Kamera-Uhr; ein Test stellt sie vor, damit aus „wartet“ „aufnahme“ wird. */
        @Volatile var versatzNs = 5_000_000_000L
        @Volatile var vorschauJedes = 0
        @Volatile var offen = false
        @Volatile var ruhen = 0
        @Volatile var eingestellt = 0
        private var geschrieben = 0

        override fun uhrNs() = System.nanoTime() + versatzNs
        override fun infos() = listOf(Protokoll.KameraInfo("0", "hinten", "FULL", "REALTIME", true, true,
            listOf(Protokoll.Format(1920, 1080, listOf(30))), "APPROXIMATE", 10.0, Pair(0.5, 8.0)))
        override fun einstellen(e: Protokoll.Einstellung): JSONObject {
            if (e.kamera != "0") throw Protokoll.Fehler("keine Kamera ${e.kamera}")
            offen = true
            eingestellt++
            vorschauJedes = e.vorschauAufnahmeJedes
            return JSONObject().put("kamera", e.kamera).put("breite", e.breite).put("hoehe", e.hoehe)
                .put("bildrate", e.bildrate).put("bitrate", e.bitrate).put("fokus", "fest")
                .put("fokus_dioptrien", 0.45).put("belichtung", "fest").put("belichtung_ns", 8000000)
                .put("iso", 400).put("stabilisierung", "aus").put("ton", "aus")
                .put("boost", 100).put("zoom", e.zoom).put("vorschau_aufnahme_jedes", e.vorschauAufnahmeJedes)
                .put("belichtung_korrektur", e.belichtungKorrektur).put("helligkeit", 1.0)
                .put("diagnose", JSONObject())
        }
        override fun aufnehmen(startNs: Long, video: File, zeiten: File) {
            this.startNs = startNs; this.video = video; this.zeiten = zeiten; geplant = true
        }
        override fun beenden(): Int {
            // beliebige, aber nicht gleichförmige Bytes: Ein Fehler beim Fortsetzen fiele an der Prüfsumme auf
            video!!.writeBytes(ByteArray(videoBytes) { (it * 31 + it / 251).toByte() })
            zeiten!!.writeText(Protokoll.zeitenCsv(List(bilderPlan) { startNs + it * 33_333_333L }))
            geplant = false
            geschrieben = bilderPlan
            return bilderPlan
        }
        override fun bilder() = if (geplant) 0 else geschrieben
        override fun laeuft() = geplant
        override fun fehler(): String? = null
        override fun vorschauJpeg(): ByteArray? = if (offen) byteArrayOf(0xFF.toByte(), 0xD8.toByte()) else null
        override fun ruhen() { offen = false; ruhen++ }
        override fun vorschauInAufnahme() = vorschauJedes > 0
    }

    class Erhalten(val status: Int, val daten: ByteArray, val kopf: Map<String, String>) {
        val json: JSONObject get() = JSONObject(String(daten))
    }

    private lateinit var kamera: KameraAttrappe
    private lateinit var ablage: Ablage
    private lateinit var agent: Agent
    private lateinit var server: HttpServer
    private lateinit var uhr: UhrDienst
    private lateinit var zertifikat: Zertifikat
    private lateinit var schluessel: String
    private val code = "ABCDEFGHJKLMNPQR"
    private val merker = ZertifikatTest.Merker()
    private val beispiele = File(System.getProperty("beispiele") ?: "../../protokoll/beispiele")
    /** Die Uhr der Ruhe steht, bis ein Test sie stellt. */
    @Volatile private var jetztMs = 0L
    private val ruheRufe = java.util.Collections.synchronizedList(ArrayList<Boolean>())

    @Before
    fun auf() {
        kamera = KameraAttrappe()
        uhr = UhrDienst(0) { kamera.uhrNs() }.also { it.starten() }
        zertifikat = Zertifikat.erzeugen()
        schluessel = Protokoll.schluesselLeitgeraet(code, zertifikat.fingerabdruck)
        ablage = Ablage(tmp.newFolder("aufnahmen"))
        agent = Agent(kamera, ablage,
            geraet = { Protokoll.GeraetInfo("Test", "JVM", "Attrappe", 0, "00112233445566ff", "dev-0") },
            udpPort = { uhr.gebundenerPort }, akku = { 0.81 },
            schluessel = schluessel, beweis = Protokoll.beweisAgent(code, zertifikat.fingerabdruck),
            uhrMs = { jetztMs }, akkuTemperatur = { 31.5 }, waerme = { 0 },
            beiRuhe = { ruheRufe.add(it) })
        server = HttpServer(0, zertifikat.sslContext()) { agent.bearbeiten(it) }.also { it.starten() }
    }

    @After
    fun ab() {
        server.beenden()
        uhr.beenden()
    }

    private val mitSchluessel get() = mapOf("Authorization" to "Multicam $schluessel")

    private fun anfrage(methode: String, weg: String, koerper: String? = null,
                        kopf: Map<String, String> = mitSchluessel): Erhalten {
        val v = ZertifikatTest.oeffnen(server.gebundenerPort, weg, merker)
        v.requestMethod = methode
        for ((name, wert) in kopf) v.setRequestProperty(name, wert)
        if (koerper != null) {
            v.doOutput = true
            v.setRequestProperty("Content-Type", "application/json")
            v.outputStream.use { it.write(koerper.toByteArray()) }
        }
        val status = v.responseCode
        val daten = (if (status < 400) v.inputStream else v.errorStream).use { it.readBytes() }
        val zeilen = v.headerFields.filterKeys { it != null }.map { (k, w) -> k.lowercase() to w.joinToString(",") }.toMap()
        return Erhalten(status, daten, zeilen)
    }

    private fun beispiel(name: String) = File(beispiele, name).readText()

    private fun einstellen(mehr: (JSONObject) -> Unit = {}): Erhalten =
        anfrage("POST", "/v2/einstellen", JSONObject(beispiel("einstellen.json")).also(mehr).toString())

    private fun starten(id: String, inNs: Long = 2_000_000_000L): Erhalten =
        anfrage("POST", "/v2/start", JSONObject().put("aufnahme_id", id).put("start_ns", kamera.uhrNs() + inNs).toString())

    private fun stoppen(id: String): Erhalten =
        anfrage("POST", "/v2/stop", JSONObject().put("aufnahme_id", id).toString())

    private fun zustand(): String = anfrage("GET", "/v2/zustand").json.getString("zustand")

    @Test
    fun ganzerAblauf() {
        val info = anfrage("GET", "/v2/info")
        assertEquals(200, info.status)
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("info.json")), info.json, "info")
        assertEquals("bereit", info.json.getString("zustand"))
        assertEquals(2, info.json.getInt("protokoll"))
        assertEquals(zertifikat.fingerabdruck, merker.fingerabdruck())

        val eingestellt = einstellen()
        assertEquals(200, eingestellt.status)
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("einstellen_antwort.json")), eingestellt.json, "einstellen")
        val einstellung = eingestellt.json.getJSONObject("einstellung")
        assertEquals(1.0, einstellung.getDouble("zoom"), 0.0)
        assertEquals(0, einstellung.getInt("vorschau_aufnahme_jedes"))
        assertEquals(900, einstellung.getInt("ruhe_nach_s"))

        val alles = anfrage("POST", "/v2/einstellen", beispiel("einstellen_alles.json"))
        assertEquals(200, alles.status)
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("einstellen_antwort.json")), alles.json, "einstellen_alles")
        assertEquals(0.5, alles.json.getJSONObject("einstellung").getDouble("zoom"), 0.0)
        assertEquals(10, alles.json.getJSONObject("einstellung").getInt("vorschau_aufnahme_jedes"))

        val vergangen = JSONObject().put("aufnahme_id", "probe_1").put("start_ns", 1L).toString()
        val f = anfrage("POST", "/v2/start", vergangen)
        assertEquals(409, f.status)
        assertEquals("start_ns liegt in der Vergangenheit", f.json.getString("fehler"))
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("fehler.json")), f.json, "fehler")

        val start = kamera.uhrNs() + 2_000_000_000L
        assertFalse(agent.nimmtAuf())
        val s4 = anfrage("POST", "/v2/start", JSONObject().put("aufnahme_id", "probe_1").put("start_ns", start).toString())
        assertEquals(200, s4.status)
        assertTrue(agent.nimmtAuf())  // schon beim Warten: Wegwischen beendet den Dienst nicht
        assertEquals(start, kamera.startNs)
        val z = anfrage("GET", "/v2/zustand").json
        assertEquals("wartet", z.getString("zustand"))
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("zustand.json")), z, "zustand")
        assertEquals(31.5, z.getDouble("akku_temperatur_c"), 0.0)
        assertTrue("keine Ruhe, solange eine Aufnahme ansteht", z.isNull("ruhe_in_s"))
        assertEquals(0, anfrage("GET", "/v2/dateien").json.getJSONArray("dateien").length())  // laufende fehlen

        val stop = anfrage("POST", "/v2/stop", beispiel("stop.json").replace("2026-12-14_153000", "probe_1"))
        assertEquals(200, stop.status)
        assertFalse(agent.nimmtAuf())
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("stop_antwort.json")), stop.json, "stop")
        assertEquals("eingestellt", zustand())

        // die Prüfsummen rechnet der Agent nach dem Stopp von selbst vor
        val frist = System.nanoTime() + 5_000_000_000L
        while (!(ablage.hatPruefsumme(ablage.datei("probe_1.mp4")) && ablage.hatPruefsumme(ablage.datei("probe_1_zeiten.csv")))) {
            assertTrue("Prüfsummen nicht vorgerechnet", System.nanoTime() < frist)
            Thread.sleep(20)
        }

        val dateien = anfrage("GET", "/v2/dateien").json
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("dateien.json")), dateien, "dateien")
        val video = (0 until dateien.getJSONArray("dateien").length())
            .map { dateien.getJSONArray("dateien").getJSONObject(it) }.first { it.getString("name") == "probe_1.mp4" }
        val geholt = anfrage("GET", "/v2/dateien/probe_1.mp4")
        assertEquals(200, geholt.status)
        val sha = MessageDigest.getInstance("SHA-256").digest(geholt.daten).joinToString("") { "%02x".format(it) }
        assertEquals(video.getString("sha256"), sha)
        assertEquals(1000, geholt.daten.size)

        assertEquals(409, anfrage("GET", "/v2/dateien/..%2Fx.mp4").status)  // Name verstößt gegen das Protokoll
        val geloescht = anfrage("DELETE", "/v2/dateien/probe_1.mp4")
        assertEquals(200, geloescht.status)
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("ok.json")), geloescht.json, "ok")
        assertEquals(404, anfrage("GET", "/v2/dateien/probe_1.mp4").status)
        assertEquals(404, anfrage("GET", "/v2/gibtsnicht").status)
        assertEquals("Protokoll 1 gibt es nicht mehr", 404, anfrage("GET", "/v1/zustand").status)
    }

    @Test
    fun ohneSchluesselGehtNurInfo() {
        assertEquals(200, anfrage("GET", "/v2/info", kopf = emptyMap()).status)

        val anfang = System.nanoTime()
        val ohne = anfrage("GET", "/v2/zustand", kopf = emptyMap())
        val dauerMs = (System.nanoTime() - anfang) / 1_000_000
        assertEquals(401, ohne.status)
        assertEquals("nicht gekoppelt", ohne.json.getString("fehler"))
        assertFalse(ohne.json.getBoolean("ok"))
        assertTrue("Antwort erst nach einer halben Sekunde ($dauerMs ms)", dauerMs >= 450)

        val falsch = schluessel.dropLast(1) + (if (schluessel.last() == '0') '1' else '0')
        val abgewiesen = listOf(
            mapOf("Authorization" to "Multicam $falsch"),
            mapOf("Authorization" to "Multicam ${schluessel.dropLast(2)}"),
            mapOf("Authorization" to "Multicam"),
            mapOf("Authorization" to "Bearer $schluessel"),
            mapOf("Authorization" to schluessel),
            // der Code selbst ist nicht der Schlüssel
            mapOf("Authorization" to "Multicam $code"))
        for (kopf in abgewiesen) {
            assertEquals(kopf.toString(), 401, anfrage("GET", "/v2/kopplung", kopf = kopf).status)
        }
        // auch Befehle, Dateien und unbekannte Wege: erst der Schlüssel, dann alles andere
        assertEquals(401, anfrage("POST", "/v2/einstellen", beispiel("einstellen.json"), kopf = emptyMap()).status)
        assertEquals(0, kamera.eingestellt)
        assertEquals(401, anfrage("GET", "/v2/dateien", kopf = emptyMap()).status)
        assertEquals(401, anfrage("GET", "/v2/vorschau.jpg", kopf = emptyMap()).status)
        assertEquals(401, anfrage("DELETE", "/v2/dateien/x.mp4", kopf = emptyMap()).status)
        assertEquals(401, anfrage("POST", "/v2/ruhe", "{}", kopf = emptyMap()).status)
        assertEquals(401, anfrage("GET", "/v2/gibtsnicht", kopf = emptyMap()).status)
        assertEquals("bereit", zustand())
        // Groß- und Kleinschreibung des Hex-Texts ist gleich
        assertEquals(200, anfrage("GET", "/v2/zustand", kopf = mapOf("Authorization" to "Multicam ${schluessel.uppercase()}")).status)
    }

    @Test
    fun kopplungWieDasLeitgeraetSieMacht() {
        // 1. ohne Schlüssel: wer ist da, und welches Zertifikat zeigt er?
        val frisch = ZertifikatTest.Merker()
        val v = ZertifikatTest.oeffnen(server.gebundenerPort, "/v2/info", frisch)
        assertEquals(200, v.responseCode)
        val kennung = JSONObject(String(v.inputStream.use { it.readBytes() })).getJSONObject("geraet").getString("kennung")
        assertEquals("00112233445566ff", kennung)
        val fingerabdruck = frisch.fingerabdruck()
        // 2. aus dem abgetippten Code und dem Fingerabdruck den Schlüssel rechnen
        val getippt = "abcd-efgh jklm-npqr"
        val eigener = Protokoll.schluesselLeitgeraet(getippt, fingerabdruck)
        val antwort = anfrage("GET", "/v2/kopplung", kopf = mapOf("Authorization" to "Multicam $eigener"))
        assertEquals(200, antwort.status)
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("kopplung_antwort.json")), antwort.json, "kopplung")
        // 3. der Agent beweist, dass er den Code kennt
        assertEquals(Protokoll.beweisAgent(getippt, fingerabdruck), antwort.json.getString("beweis"))
        // ein falscher Code scheitert schon am Schlüssel
        val falscherCode = Protokoll.schluesselLeitgeraet("ABCDEFGHJKLMNPQS", fingerabdruck)
        assertEquals(401, anfrage("GET", "/v2/kopplung", kopf = mapOf("Authorization" to "Multicam $falscherCode")).status)
        // und der Schlüssel zu einem anderen Zertifikat nützt hier nichts
        val fremd = Protokoll.schluesselLeitgeraet(code, Zertifikat.erzeugen().fingerabdruck)
        assertEquals(401, anfrage("GET", "/v2/kopplung", kopf = mapOf("Authorization" to "Multicam $fremd")).status)
    }

    @Test
    fun dateiAbEinerStelle() {
        einstellen()
        assertEquals(200, starten("probe_2").status)
        assertEquals(200, stoppen("probe_2").status)
        val ganz = anfrage("GET", "/v2/dateien/probe_2.mp4")
        assertEquals(200, ganz.status)
        assertEquals(1000, ganz.daten.size)
        assertNull(ganz.kopf["content-range"])

        val rest = anfrage("GET", "/v2/dateien/probe_2.mp4", kopf = mitSchluessel + ("Range" to "bytes=400-"))
        assertEquals(206, rest.status)
        assertEquals("bytes 400-999/1000", rest.kopf["content-range"])
        assertEquals("600", rest.kopf["content-length"])
        assertArrayEquals(ganz.daten.copyOfRange(400, 1000), rest.daten)

        val letztes = anfrage("GET", "/v2/dateien/probe_2.mp4", kopf = mitSchluessel + ("Range" to "bytes=999-"))
        assertEquals(206, letztes.status)
        assertEquals("bytes 999-999/1000", letztes.kopf["content-range"])
        assertArrayEquals(ganz.daten.copyOfRange(999, 1000), letztes.daten)

        val vonVorn = anfrage("GET", "/v2/dateien/probe_2.mp4", kopf = mitSchluessel + ("Range" to "bytes=0-"))
        assertEquals(206, vonVorn.status)
        assertArrayEquals(ganz.daten, vonVorn.daten)

        for (hinten in listOf("bytes=1000-", "bytes=5000-")) {
            val zuWeit = anfrage("GET", "/v2/dateien/probe_2.mp4", kopf = mitSchluessel + ("Range" to hinten))
            assertEquals(hinten, 416, zuWeit.status)
            assertEquals("bytes */1000", zuWeit.kopf["content-range"])
            assertFalse(zuWeit.json.getBoolean("ok"))
        }
        // andere Formen von Range beachtet der Agent nicht: ganze Datei
        for (andere in listOf("bytes=0-99", "bytes=-100", "bytes=10-20,30-40", "zeilen=3-")) {
            val a = anfrage("GET", "/v2/dateien/probe_2.mp4", kopf = mitSchluessel + ("Range" to andere))
            assertEquals(andere, 200, a.status)
            assertArrayEquals(andere, ganz.daten, a.daten)
        }
        // die Zeiten-Datei genauso
        val zeiten = anfrage("GET", "/v2/dateien/probe_2_zeiten.csv")
        val zeitenRest = anfrage("GET", "/v2/dateien/probe_2_zeiten.csv", kopf = mitSchluessel + ("Range" to "bytes=7-"))
        assertEquals(206, zeitenRest.status)
        assertArrayEquals(zeiten.daten.copyOfRange(7, zeiten.daten.size), zeitenRest.daten)
    }

    @Test
    fun ruhePerBefehl() {
        // nicht eingestellt: Kamera zu, Zustand bleibt „bereit“
        val r0 = anfrage("POST", "/v2/ruhe", "{}")
        assertEquals(200, r0.status)
        ProtokollTest.gleicherAufbau(JSONObject(beispiel("ok.json")), r0.json, "ruhe")
        assertEquals("bereit", zustand())
        assertTrue(ruheRufe.isEmpty())

        einstellen()
        assertEquals("eingestellt", zustand())
        assertEquals(200, anfrage("GET", "/v2/vorschau.jpg").status)
        assertEquals(200, anfrage("POST", "/v2/ruhe", "{}").status)
        assertEquals("ruhe", zustand())
        assertFalse(kamera.offen)
        assertEquals(listOf(true), ruheRufe.toList())
        assertTrue(anfrage("GET", "/v2/zustand").json.isNull("ruhe_in_s"))
        assertEquals("ruhe", anfrage("GET", "/v2/info").json.getString("zustand"))
        // nochmal Ruhe ändert nichts
        assertEquals(200, anfrage("POST", "/v2/ruhe", "{}").status)
        assertEquals(listOf(true), ruheRufe.toList())

        val vorschau = anfrage("GET", "/v2/vorschau.jpg")
        assertEquals(409, vorschau.status)
        assertEquals("ruhe", vorschau.json.getString("fehler"))

        val start = starten("probe_3")
        assertEquals(409, start.status)
        assertEquals("erst einstellen", start.json.getString("fehler"))
        assertFalse(agent.nimmtAuf())

        // ein Einstellen, das scheitert, weckt nicht
        assertEquals(409, einstellen { it.put("kamera", "7") }.status)
        assertEquals("ruhe", zustand())
        assertEquals(listOf(true, false, true), ruheRufe.toList())

        // einstellen weckt
        assertEquals(200, einstellen().status)
        assertEquals("eingestellt", zustand())
        assertTrue(kamera.offen)
        assertEquals(listOf(true, false, true, false), ruheRufe.toList())
        assertEquals(200, anfrage("GET", "/v2/vorschau.jpg").status)

        // nie während „wartet“ oder „aufnahme“
        assertEquals(200, starten("probe_3").status)
        assertEquals("wartet", zustand())
        val abgelehnt = anfrage("POST", "/v2/ruhe", "{}")
        assertEquals(409, abgelehnt.status)
        assertEquals("Aufnahme läuft", abgelehnt.json.getString("fehler"))
        kamera.versatzNs += 3_000_000_000L
        assertEquals("aufnahme", zustand())
        assertEquals(409, anfrage("POST", "/v2/ruhe", "{}").status)
        assertTrue(kamera.offen)
        assertEquals(200, stoppen("probe_3").status)
        assertEquals("eingestellt", zustand())
    }

    /** Ohne Server, damit die gestellte Uhr und die Befehle in fester Reihenfolge laufen. */
    private fun direkt(methode: String, weg: String, koerper: String = "", range: String? = null): HttpServer.Antwort {
        val kopf = HashMap<String, String>()
        kopf["authorization"] = "Multicam $schluessel"
        if (range != null) kopf["range"] = range
        val antwort = agent.bearbeiten(HttpServer.Anfrage(methode, weg, koerper.toByteArray(), kopf, "127.0.0.1"))
        antwort.danach?.invoke()
        return antwort
    }

    private fun ruheInS(): Any = agent.zustandJson().get("ruhe_in_s")

    @Test
    fun ruheNachZeit() {
        val mit60 = JSONObject(beispiel("einstellen.json")).put("ruhe_nach_s", 60).toString()
        assertFalse("nicht eingestellt: nichts zu schließen", agent.ruhePruefen())
        assertEquals(JSONObject.NULL, ruheInS())

        jetztMs = 1_000_000
        assertEquals(200, direkt("POST", "/v2/einstellen", mit60).status)
        assertEquals(60, JSONObject(String(direkt("POST", "/v2/einstellen", mit60).daten!!))
            .getJSONObject("einstellung").getInt("ruhe_nach_s"))
        assertEquals(60, ruheInS())

        // was nicht zählt: info, zustand, vorschau, Dateiliste, kopplung
        jetztMs += 59_000
        for (weg in listOf("/v2/info", "/v2/zustand", "/v2/vorschau.jpg", "/v2/dateien", "/v2/kopplung")) {
            assertEquals(weg, 200, direkt("GET", weg).status)
        }
        assertEquals(1, ruheInS())
        assertFalse(agent.ruhePruefen())
        assertEquals("eingestellt", agent.zustand())
        jetztMs += 1_000
        assertEquals(0, ruheInS())
        assertTrue(agent.ruhePruefen())
        assertEquals("ruhe", agent.zustand())
        assertFalse(kamera.offen)
        assertEquals(1, kamera.ruhen)
        assertEquals(listOf(true), ruheRufe.toList())
        assertEquals(JSONObject.NULL, ruheInS())
        assertFalse("ruht schon", agent.ruhePruefen())
        assertEquals(1, kamera.ruhen)

        // was zählt: einstellen, start, stop, Datei holen, Datei löschen
        assertEquals(200, direkt("POST", "/v2/einstellen", mit60).status)
        assertEquals("eingestellt", agent.zustand())
        assertEquals(listOf(true, false), ruheRufe.toList())
        jetztMs += 50_000
        val start = JSONObject().put("aufnahme_id", "probe_4").put("start_ns", kamera.uhrNs() + 2_000_000_000L)
        assertEquals(200, direkt("POST", "/v2/start", start.toString()).status)
        // nie während „wartet“ oder „aufnahme“, wie lange es auch dauert
        jetztMs += 3_600_000
        assertEquals(JSONObject.NULL, ruheInS())
        assertFalse(agent.ruhePruefen())
        kamera.versatzNs += 3_000_000_000L
        assertEquals("aufnahme", agent.zustand())
        assertFalse(agent.ruhePruefen())
        assertEquals(200, direkt("POST", "/v2/stop", JSONObject().put("aufnahme_id", "probe_4").toString()).status)
        assertEquals("nach dem Stopp zählt es neu", 60, ruheInS())

        jetztMs += 50_000
        assertEquals(10, ruheInS())
        assertEquals(200, direkt("GET", "/v2/dateien/probe_4.mp4").status)
        assertEquals(60, ruheInS())
        jetztMs += 50_000
        assertEquals(206, direkt("GET", "/v2/dateien/probe_4.mp4", range = "bytes=10-").status)
        assertEquals(60, ruheInS())
        jetztMs += 50_000
        assertEquals(404, direkt("GET", "/v2/dateien/gibtsnicht.mp4").status)
        assertEquals("eine Datei, die es nicht gibt, zählt nicht", 10, ruheInS())
        assertEquals(200, direkt("DELETE", "/v2/dateien/probe_4.mp4").status)
        assertEquals(60, ruheInS())
        jetztMs += 60_000
        assertTrue(agent.ruhePruefen())
        assertEquals("ruhe", agent.zustand())

        // 0 = nie
        val nie = JSONObject(beispiel("einstellen.json")).put("ruhe_nach_s", 0).toString()
        assertEquals(200, direkt("POST", "/v2/einstellen", nie).status)
        jetztMs += 24L * 3600_000
        assertEquals(JSONObject.NULL, ruheInS())
        assertFalse(agent.ruhePruefen())
        assertEquals("eingestellt", agent.zustand())
    }

    @Test
    fun vorschauNurWennDieKameraSieLiefert() {
        // nicht eingestellt: kein Bild
        val vorher = anfrage("GET", "/v2/vorschau.jpg")
        assertEquals(409, vorher.status)
        assertEquals("keine Vorschau", vorher.json.getString("fehler"))

        einstellen()
        val bild = anfrage("GET", "/v2/vorschau.jpg")
        assertEquals(200, bild.status)
        assertEquals("image/jpeg", bild.kopf["content-type"])
        assertEquals(2, bild.daten.size)

        // während der Aufnahme ohne vorschau_aufnahme_jedes: 409
        assertEquals(200, starten("probe_5").status)
        assertEquals("beim Warten läuft die Vorschau weiter", 200, anfrage("GET", "/v2/vorschau.jpg").status)
        kamera.versatzNs += 3_000_000_000L
        assertEquals("aufnahme", zustand())
        val keine = anfrage("GET", "/v2/vorschau.jpg")
        assertEquals(409, keine.status)
        assertEquals("keine Vorschau", keine.json.getString("fehler"))
        assertEquals(200, stoppen("probe_5").status)

        // mit vorschau_aufnahme_jedes > 0: auch während der Aufnahme
        assertEquals(200, einstellen { it.put("vorschau_aufnahme_jedes", 10) }.status)
        assertEquals(200, starten("probe_6").status)
        kamera.versatzNs += 3_000_000_000L
        assertEquals("aufnahme", zustand())
        assertEquals(200, anfrage("GET", "/v2/vorschau.jpg").status)
        assertEquals(200, stoppen("probe_6").status)

        // in der Ruhe: 409 mit „ruhe“
        assertEquals(200, anfrage("POST", "/v2/ruhe", "{}").status)
        val ruht = anfrage("GET", "/v2/vorschau.jpg")
        assertEquals(409, ruht.status)
        assertEquals("ruhe", ruht.json.getString("fehler"))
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
