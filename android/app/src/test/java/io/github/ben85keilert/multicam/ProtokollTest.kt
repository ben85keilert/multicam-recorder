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
        val info = Protokoll.info(
            Protokoll.GeraetInfo("Pixel 10", "Google", "Pixel 10", 16),
            listOf(Protokoll.KameraInfo("0", "hinten", "FULL", "REALTIME", true, true,
                listOf(Protokoll.Format(1920, 1080, listOf(30, 60))), "APPROXIMATE", 10.0)),
            8766, "bereit")
        gleicherAufbau(json("info.json"), info, "info")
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
