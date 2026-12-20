package io.github.ben85keilert.multicam

import org.junit.Assert.assertEquals
import org.junit.Assert.assertTrue
import org.junit.Test

class BelichtungTest {
    private val ms = 1_000_000L
    private val grenze = 30 * ms      // 0,9 Bilddauer bei 30 Bildern/s
    private val iso = Pair(50, 6400)

    @Test
    fun ohneVorgabeBleibtEsBeiDerAutomatik() {
        val w = Belichtung.waehlen(10 * ms, 800, null, grenze, 100_000, iso, null)
        assertEquals(Belichtung.Wahl(10 * ms, 800, null, 1.0), w)
        // mit Boost: ISO wie gemessen, der Boost auch (Pixel 10, android/README.md Punkt 10)
        val pixel = Belichtung.waehlen(10 * ms, 1654, 145, grenze, 100_000, Pair(50, 12800), Pair(100, 3200))
        assertEquals(10 * ms, pixel.belichtungNs)
        assertEquals(1654, pixel.iso)
        assertEquals(145, pixel.boost)
        assertEquals(1.0, pixel.helligkeit, 0.01)
    }

    @Test
    fun kurzeBelichtungGleichtDieIsoAus() {
        val w = Belichtung.waehlen(10 * ms, 800, null, 5 * ms, 100_000, iso, null)
        assertEquals(5 * ms, w.belichtungNs)
        assertEquals(1600, w.iso)
        assertEquals(1.0, w.helligkeit, 0.01)
    }

    @Test
    fun amAnschlagDerIsoWirdDasBildDunklerUndDieAntwortSagtEs() {
        // wie am Xiaomi am 20.12.2026 (Deutung): 10 ms bei ISO 6355 gemessen, Grenze 5 ms, ISO bis 6400
        val w = Belichtung.waehlen(10 * ms, 6355, null, 5 * ms, 100_000, iso, null)
        assertEquals(5 * ms, w.belichtungNs)
        assertEquals(6400, w.iso)
        assertEquals(0.50, w.helligkeit, 0.01)
        // mit Boost trägt der den Rest
        val mit = Belichtung.waehlen(10 * ms, 6355, 100, 5 * ms, 100_000, iso, Pair(100, 800))
        assertEquals(6400, mit.iso)
        assertEquals(199, mit.boost)
        assertEquals(1.0, mit.helligkeit, 0.01)
    }

    @Test
    fun korrekturMachtHellerUndDunkler() {
        val heller = Belichtung.waehlen(10 * ms, 800, null, grenze, 100_000, iso, null, korrektur = 1.0)
        assertEquals(10 * ms, heller.belichtungNs)
        assertEquals(1600, heller.iso)
        assertEquals(1.0, heller.helligkeit, 0.01)
        val dunkler = Belichtung.waehlen(10 * ms, 800, null, grenze, 100_000, iso, null, korrektur = -1.0)
        assertEquals(10 * ms, dunkler.belichtungNs)
        assertEquals(400, dunkler.iso)
        // reicht die ISO nicht, wird länger belichtet, aber nie über die Grenze
        val lang = Belichtung.waehlen(10 * ms, 3200, null, grenze, 100_000, iso, null, korrektur = 2.0)
        assertEquals(20 * ms, lang.belichtungNs)
        assertEquals(6400, lang.iso)
        assertEquals(1.0, lang.helligkeit, 0.01)
        val zuviel = Belichtung.waehlen(20 * ms, 6400, null, grenze, 100_000, iso, null, korrektur = 2.0)
        assertEquals(grenze, zuviel.belichtungNs)
        assertEquals(6400, zuviel.iso)
        assertEquals(0.375, zuviel.helligkeit, 0.01)
        // ganz unten: ISO am kleinsten Wert, dann kürzer belichten
        val hellerTag = Belichtung.waehlen(1 * ms, 50, null, grenze, 100_000, iso, null, korrektur = -1.0)
        assertEquals(500_000L, hellerTag.belichtungNs)
        assertEquals(50, hellerTag.iso)
    }

    @Test
    fun isoMaxBegrenztDieGanzeVerstaerkung() {
        // lieber länger belichten als rauschen
        val w = Belichtung.waehlen(10 * ms, 3200, null, grenze, 100_000, iso, null, isoMax = 1600)
        assertEquals(20 * ms, w.belichtungNs)
        assertEquals(1600, w.iso)
        assertEquals(1.0, w.helligkeit, 0.01)
        // auch der Boost zählt zur Verstärkung
        val mit = Belichtung.waehlen(10 * ms, 1654, 145, grenze, 100_000, Pair(50, 12800), Pair(100, 3200), isoMax = 800)
        assertEquals(29_978_750L, mit.belichtungNs)      // 10 ms × 1654 × 1,45 / 800
        assertTrue("ISO ${mit.iso} × Boost ${mit.boost}", mit.iso * (mit.boost ?: 100) / 100 <= 800)
        assertEquals(1.0, mit.helligkeit, 0.02)
        // an der Grenze der Belichtung bleibt das Bild dunkler
        val knapp = Belichtung.waehlen(10 * ms, 3200, null, 5 * ms, 100_000, iso, null, isoMax = 1600)
        assertEquals(5 * ms, knapp.belichtungNs)
        assertEquals(1600, knapp.iso)
        assertEquals(0.25, knapp.helligkeit, 0.01)
    }

    @Test
    fun ohneBereicheUndAnDenRaendern() {
        val w = Belichtung.waehlen(10 * ms, 800, null, 5 * ms, 0, null, null)
        assertEquals(Belichtung.Wahl(5 * ms, 1600, null, 1.0), w)
        // die kürzeste Belichtung des Sensors liegt über der Grenze: dann gilt die kürzeste
        val kurz = Belichtung.waehlen(10 * ms, 800, null, 1 * ms, 2 * ms, iso, null)
        assertEquals(2 * ms, kurz.belichtungNs)
        assertEquals(4000, kurz.iso)
    }
}
