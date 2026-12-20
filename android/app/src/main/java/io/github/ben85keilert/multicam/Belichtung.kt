package io.github.ben85keilert.multicam

import kotlin.math.ceil
import kotlin.math.pow
import kotlin.math.roundToInt

/**
 * Belichtung, ISO und Boost aus dem, was die Automatik gemessen hat. Ohne Android, damit es auf der
 * JVM prüfbar ist (BelichtungTest).
 *
 * Soll-Helligkeit = Belichtung × ISO × Boost/100 der Automatik × 2^Korrektur. Die Belichtung bleibt
 * die der Automatik, höchstens die Grenze; was dann fehlt, tragen ISO und Boost. Reichen die nicht
 * (Korrektur ins Helle, `iso_max`), wird länger belichtet, nie über die Grenze. Was danach noch
 * fehlt, fehlt im Bild: `helligkeit` nennt den erreichten Anteil.
 */
object Belichtung {
    data class Wahl(val belichtungNs: Long, val iso: Int, val boost: Int?, val helligkeit: Double)

    /**
     * `grenzeNs`: längste erlaubte Belichtung (nie länger als ein Bild, sonst sinkt die Bildrate).
     * `isoMax`: Obergrenze der gesamten Verstärkung ISO × Boost/100. `boostBereich`: null oder bis
     * 100 heißt, das Gerät verstärkt nach dem Sensor nicht.
     */
    fun waehlen(
        autoNs: Long, autoIso: Int, autoBoost: Int?,
        grenzeNs: Long, kuerzesteNs: Long,
        isoBereich: Pair<Int, Int>?, boostBereich: Pair<Int, Int>?,
        korrektur: Double = 0.0, isoMax: Int? = null,
    ): Wahl {
        val faktor = 2.0.pow(korrektur)
        val ziel = autoNs.toDouble() * autoIso * (autoBoost ?: 100) / 100.0 * faktor     // ns · ISO
        val mitBoost = boostBereich != null && boostBereich.second > 100
        val boostUnten = if (mitBoost) boostBereich!!.first else 100
        val boostOben = if (mitBoost) boostBereich!!.second else 100
        val isoUnten = isoBereich?.first ?: 1
        val isoOben = maxOf(isoUnten, isoBereich?.second ?: Int.MAX_VALUE)
        val gewinnUnten = isoUnten.toDouble() * boostUnten / 100.0
        val gewinnOben = maxOf(gewinnUnten,
            minOf(isoOben.toDouble() * boostOben / 100.0, (isoMax ?: Int.MAX_VALUE).toDouble()))
        val kuerzeste = maxOf(kuerzesteNs, 1L)
        val laengste = maxOf(grenzeNs, kuerzeste)
        var ns = autoNs.coerceIn(kuerzeste, laengste)
        if (ziel / ns > gewinnOben) ns = maxOf(ns, minOf(laengste, ceil(ziel / gewinnOben).toLong()))
        if (ziel / ns < gewinnUnten) ns = minOf(ns, maxOf(kuerzeste, (ziel / gewinnUnten).toLong()))
        val gewinn = (ziel / ns).coerceIn(gewinnUnten, gewinnOben)
        // ISO wie die Automatik, im Verhältnis der gekürzten Belichtung; der Boost trägt den Rest
        val iso = (autoIso.toDouble() * autoNs / ns * faktor)
            .coerceAtMost(gewinn * 100.0 / boostUnten).coerceIn(isoUnten.toDouble(), isoOben.toDouble()).roundToInt()
        val boost = if (mitBoost) (gewinn * 100.0 / iso).roundToInt().coerceIn(boostUnten, boostOben) else null
        val erreicht = ns.toDouble() * iso * (boost ?: 100) / 100.0
        return Wahl(ns, iso, boost, if (ziel > 0) erreicht / ziel else 1.0)
    }
}
