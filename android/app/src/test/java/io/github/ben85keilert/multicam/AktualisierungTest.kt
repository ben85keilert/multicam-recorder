package io.github.ben85keilert.multicam

import org.json.JSONObject
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertThrows
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder

/** Release auf GitHub lesen und entscheiden, ob es neuer ist (README „Aktualisieren“). */
class AktualisierungTest {
    @get:Rule val tmp = TemporaryFolder()

    private fun json(name: String) =
        JSONObject(javaClass.getResource("/aktualisierung/$name")!!.readText())

    @Test
    fun angebotAusDemRelease() {
        val release = json("release.json")
        assertTrue(Aktualisierung.beschreibungUrl(release).endsWith("/v0.2.0/aktualisierung.json"))
        val a = Aktualisierung.angebot(release, json("aktualisierung.json"))
        assertEquals(42, a.versionCode)
        assertEquals("0.2.0", a.versionName)
        assertTrue(a.apkUrl.endsWith("/v0.2.0/multicam-agent.apk"))
        assertTrue(Aktualisierung.istNeuer(a, 41))
        assertFalse(Aktualisierung.istNeuer(a, 42))
        assertFalse(Aktualisierung.istNeuer(a, 50))
    }

    @Test
    fun kaputteAngabenWerdenAbgewiesen() {
        val release = json("release.json")
        for (aendern in listOf<(JSONObject) -> Unit>(
            { it.remove("sha256") }, { it.put("sha256", "abc") },
            { it.remove("version_code") }, { it.put("version_code", "42") }, { it.put("version_code", 0) },
        )) {
            val b = json("aktualisierung.json").also(aendern)
            assertThrows(Aktualisierung.Fehler::class.java) { Aktualisierung.angebot(release, b) }
        }
        val ohneApk = json("release.json").apply { getJSONArray("assets").remove(0) }
        assertThrows(Aktualisierung.Fehler::class.java) { Aktualisierung.angebot(ohneApk, json("aktualisierung.json")) }
        val leer = JSONObject().put("tag_name", "v0")
        assertThrows(Aktualisierung.Fehler::class.java) { Aktualisierung.beschreibungUrl(leer) }
    }

    @Test
    fun pruefsumme() {
        val f = tmp.newFile("x.bin").apply { writeText("abc") }
        // SHA-256 von "abc" (FIPS 180-2, Anhang B.1)
        assertEquals("ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad", Aktualisierung.sha256(f))
    }

    @Test
    fun nieWaehrendDerAufnahme() {
        val lange = 60 * 60_000L
        assertTrue(Aktualisierung.darfJetzt("bereit", lange))
        assertTrue(Aktualisierung.darfJetzt("eingestellt", lange))
        assertFalse(Aktualisierung.darfJetzt("aufnahme", lange))
        assertFalse(Aktualisierung.darfJetzt("wartet", lange))
        assertFalse("Leitstand gerade aktiv", Aktualisierung.darfJetzt("bereit", 60_000L))
    }
}
