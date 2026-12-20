package io.github.ben85keilert.multicam

import org.json.JSONArray
import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Prüft gegen protokoll/beispiele — dieselben Dateien wie tests/test_protokoll.py im Leitstand. */
class ProtokollTest {
    private val beispiele = File(System.getProperty("beispiele") ?: "../../protokoll/beispiele")
    private fun json(name: String) = JSONObject(File(beispiele, name).readText())

    @Test
    fun udpWieImBeispiel() {
        val u = json("uhr.json")
        val a = u.getJSONObject("anfrage")
        val b = u.getJSONObject("antwort")
        assertEquals(a.getString("hex"), hex(Protokoll.udpPaket(a.getLong("nummer"), a.getLong("t1_ns"))))
        val antwort = Protokoll.udpPaket(b.getLong("nummer"), b.getLong("t2_ns"))
        assertEquals(b.getString("hex"), hex(antwort))
        assertEquals(Pair(7L, 5000000123L), Protokoll.udpLesen(antwort))
        assertThrows(Protokoll.Fehler::class.java) { Protokoll.udpLesen(antwort.copyOf(15)) }
        val falsch = antwort.copyOf().also { it[0] = 'X'.code.toByte() }
        assertThrows(Protokoll.Fehler::class.java) { Protokoll.udpLesen(falsch) }
    }

    @Test
    fun befehleAusDenBeispielen() {
        val e = Protokoll.einstellenLesen(json("einstellen.json"))
        assertEquals(Protokoll.Einstellung("0", 1920, 1080, 30, 20000000, "messen_dann_fest", "messen_dann_fest"), e)
        val s = Protokoll.startLesen(json("start.json"))
        assertEquals("2026-12-14_153000", s.aufnahmeId)
        assertEquals(123456789000L, s.startNs)
        assertEquals("2026-12-14_153000", Protokoll.stopLesen(json("stop.json")))
        assertThrows(Protokoll.Fehler::class.java) {
            Protokoll.einstellenLesen(json("einstellen.json").put("fokus", "auto"))
        }
        val fest = Protokoll.einstellenLesen(json("einstellen_fokus_fest.json"))
        assertEquals("fest", fest.fokus)
        assertEquals(0.33, fest.fokusDioptrien!!, 1e-9)
        assertThrows("fest ohne Wert", Protokoll.Fehler::class.java) {
            Protokoll.einstellenLesen(json("einstellen_fokus_fest.json").apply { remove("fokus_dioptrien") })
        }
        assertThrows("negativ", Protokoll.Fehler::class.java) {
            Protokoll.einstellenLesen(json("einstellen_fokus_fest.json").put("fokus_dioptrien", -1))
        }
        assertThrows("Text", Protokoll.Fehler::class.java) {
            Protokoll.einstellenLesen(json("einstellen_fokus_fest.json").put("fokus_dioptrien", "0.3"))
        }
        assertThrows(Protokoll.Fehler::class.java) {
            Protokoll.startLesen(JSONObject().put("aufnahme_id", "a").put("start_ns", true))
        }
    }

    @Test
    fun freiwilligeFelderAbProtokoll2() {
        // fehlt ein Feld, gilt die Vorgabe des Vertrags
        val ohne = Protokoll.einstellenLesen(json("einstellen.json"))
        assertEquals(1.0, ohne.zoom, 0.0)
        assertEquals(null, ohne.belichtungMaxNs)
        assertEquals(0.0, ohne.belichtungKorrektur, 0.0)
        assertEquals(null, ohne.isoMax)
        assertEquals(640, ohne.vorschauBreite)
        assertEquals(0, ohne.vorschauAufnahmeJedes)
        assertEquals(900, ohne.ruheNachS)

        val alles = Protokoll.einstellenLesen(json("einstellen_alles.json"))
        assertEquals(0.5, alles.zoom, 0.0)
        assertEquals(5_000_000L, alles.belichtungMaxNs)
        assertEquals(0.5, alles.belichtungKorrektur, 0.0)
        assertEquals(3200, alles.isoMax)
        assertEquals(960, alles.vorschauBreite)
        assertEquals(10, alles.vorschauAufnahmeJedes)
        assertEquals(900, alles.ruheNachS)
        assertEquals(0.33, alles.fokusDioptrien!!, 1e-9)

        val falsch = listOf<Pair<String, Any>>(
            "zoom" to 0, "zoom" to -1.5, "zoom" to "weit",
            "belichtung_max_ns" to 0, "belichtung_max_ns" to 1.5,
            "belichtung_korrektur" to 4.5, "belichtung_korrektur" to -5, "belichtung_korrektur" to "hell",
            "iso_max" to 0, "iso_max" to 800.5,
            "vorschau_breite" to 159, "vorschau_breite" to 3841,
            "vorschau_aufnahme_jedes" to -1, "ruhe_nach_s" to -1, "ruhe_nach_s" to "nie")
        for ((feld, wert) in falsch) {
            assertThrows("$feld=$wert", Protokoll.Fehler::class.java) {
                Protokoll.einstellenLesen(json("einstellen_alles.json").put(feld, wert))
            }
        }
        // die Ränder gelten
        Protokoll.einstellenLesen(json("einstellen_alles.json").put("vorschau_breite", 160).put("ruhe_nach_s", 0)
            .put("vorschau_aufnahme_jedes", 0).put("zoom", 1).put("belichtung_korrektur", -4).put("iso_max", 1))
    }

    @Test
    fun kopplungWieImBeispiel() {
        val k = json("kopplung.json")
        val code = k.getString("code")
        val fingerabdruck = k.getString("fingerabdruck")
        assertEquals(code, Protokoll.codeNormal(k.getString("code_angezeigt")))
        assertEquals(code, Protokoll.codeNormal(" " + k.getString("code_angezeigt").lowercase() + "\n"))
        assertEquals(k.getString("code_angezeigt"), Protokoll.codeAnzeige(code))
        assertEquals(k.getString("schluessel_leitgeraet"), Protokoll.schluesselLeitgeraet(code, fingerabdruck))
        assertEquals(k.getString("beweis_agent"), Protokoll.beweisAgent(code, fingerabdruck))
        // so, wie ihn jemand abtippt, kommt dasselbe heraus
        assertEquals(k.getString("schluessel_leitgeraet"),
            Protokoll.schluesselLeitgeraet(k.getString("code_angezeigt").lowercase(), fingerabdruck))
        assertEquals(k.getString("kopf"), "Authorization: Multicam " + Protokoll.schluesselLeitgeraet(code, fingerabdruck))
        assertEquals(k.getString("beweis_agent"), json("kopplung_antwort.json").getString("beweis"))
    }

    @Test
    fun codeWirdAusDen32ZeichenGewuerfelt() {
        val codes = (1..50).map { Protokoll.codeWuerfeln() }
        for (c in codes) {
            assertEquals(16, c.length)
            assertTrue(c, c.all { it in Protokoll.CODE_ZEICHEN })
            assertEquals(c, Protokoll.codeNormal(Protokoll.codeAnzeige(c)))
        }
        assertEquals(32, Protokoll.CODE_ZEICHEN.toSet().size)
        assertTrue("ohne I, O, 0, 1", "IO01".none { it in Protokoll.CODE_ZEICHEN })
        assertEquals("jeder Wurf anders", 50, codes.toSet().size)
    }

    @Test
    fun zeitenWieImBeispiel() {
        val text = File(beispiele, "zeiten.csv").readText()
        assertEquals(text, Protokoll.zeitenCsv(listOf(123456789000L, 123490122333L, 123523455666L)))
    }

    @Test
    fun dateinamenWerdenAbgewiesen() {
        for (n in listOf("../x.mp4", "a b.mp4", "x.mov", "x_zeiten.txt", "", "a".repeat(65) + ".mp4", ".laufend.tmp")) {
            assertThrows(n, Protokoll.Fehler::class.java) { Protokoll.dateinamePruefen(n) }
        }
        Protokoll.dateinamePruefen("2026-12-14_153000_zeiten.csv")
    }

    @Test
    fun infoHatDieFelderDesBeispiels() {
        val geraet = Protokoll.GeraetInfo("Pixel 10", "Google", "Pixel 10", 16, "b3f1c2d4e5a60718", "dev-25")
        val info = Protokoll.info(
            geraet,
            listOf(Protokoll.KameraInfo("0", "hinten", "FULL", "REALTIME", true, true,
                listOf(Protokoll.Format(1920, 1080, listOf(30, 60))), "APPROXIMATE", 10.0, Pair(0.5, 8.0))),
            8766, "bereit")
        gleicherAufbau(json("info.json"), info, "info")
        assertEquals(2, info.getInt("protokoll"))
        assertEquals(json("info.json").getInt("protokoll"), info.getInt("protokoll"))
        assertEquals("b3f1c2d4e5a60718", info.getJSONObject("geraet").getString("kennung"))
        assertEquals("dev-25", info.getJSONObject("geraet").getString("app"))
        val bereich = info.getJSONArray("kameras").getJSONObject(0).getJSONArray("zoom_bereich")
        assertEquals(0.5, bereich.getDouble(0), 0.0)
        assertEquals(8.0, bereich.getDouble(1), 0.0)
        // nennt die Kamera keinen Bereich, fehlt das Feld (dann geht nur Zoom 1)
        val ohne = Protokoll.info(geraet, listOf(Protokoll.KameraInfo("0", "hinten", "FULL", "REALTIME", true, true,
            listOf(Protokoll.Format(1920, 1080, listOf(30))))), 8766, "bereit")
        assertTrue(!ohne.getJSONArray("kameras").getJSONObject(0).has("zoom_bereich"))
    }

    companion object {
        fun hex(b: ByteArray) = b.joinToString("") { "%02x".format(it) }

        /** Gleiche Schlüssel und Typen wie im Beispiel (Listen: erstes Element). */
        fun gleicherAufbau(soll: Any, ist: Any, wo: String) {
            when (soll) {
                is JSONObject -> {
                    assertTrue("$wo ist kein Objekt", ist is JSONObject)
                    ist as JSONObject
                    // keys() statt keySet(): übersetzt wird gegen das org.json von Android
                    val schluessel = soll.keys().asSequence().toSet()
                    assertEquals("$wo: Schlüssel", schluessel, ist.keys().asSequence().toSet())
                    for (k in schluessel) gleicherAufbau(soll.get(k), ist.get(k), "$wo.$k")
                }
                is JSONArray -> {
                    assertTrue("$wo ist keine Liste", ist is JSONArray)
                    ist as JSONArray
                    if (soll.length() > 0 && ist.length() > 0) gleicherAufbau(soll.get(0), ist.get(0), "$wo[0]")
                }
                is Number -> assertTrue("$wo ist keine Zahl: $ist", ist is Number)
                else -> assertEquals("$wo: Typ", soll.javaClass, ist.javaClass)
            }
        }
    }
}
