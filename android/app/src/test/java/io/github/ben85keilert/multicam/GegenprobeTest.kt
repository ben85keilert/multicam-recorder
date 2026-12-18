package io.github.ben85keilert.multicam

import org.json.JSONObject
import org.junit.Assume.assumeTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File

/**
 * Gegenprobe mit dem Leitstand: startet den echten Server des Agenten (TLS, Kopplung, Uhr) mit einer
 * Attrappe der Kamera und wartet, damit die Python-Seite gegen den Kotlin-Code laufen kann.
 *
 * Läuft nur, wenn die Umgebungsvariable `MULTICAM_GEGENPROBE` den Pfad einer JSON-Datei nennt. Dorthin
 * schreibt der Test `http_port`, `udp_port`, `kennung`, `code`, `fingerabdruck` (Adresse 127.0.0.1).
 * Er endet nach `MULTICAM_GEGENPROBE_S` Sekunden (Vorgabe 90) oder früher, sobald die Datei gelöscht wird.
 *
 *     cd android && MULTICAM_GEGENPROBE=/pfad/gegenprobe.json ./gradlew cleanTestDebugUnitTest \
 *         testDebugUnitTest --tests 'io.github.ben85keilert.multicam.GegenprobeTest'
 */
class GegenprobeTest {
    @get:Rule val tmp = TemporaryFolder()

    @Test
    fun serverFuerDenLeitstand() {
        val pfad = System.getenv("MULTICAM_GEGENPROBE")
        assumeTrue("MULTICAM_GEGENPROBE nicht gesetzt", !pfad.isNullOrBlank())
        val sekunden = System.getenv("MULTICAM_GEGENPROBE_S")?.toLongOrNull() ?: 90L
        val ziel = File(pfad!!).absoluteFile

        // Video von gut 3 MB, damit das Fortsetzen einer abgebrochenen Übertragung etwas zu tun hat; 60 Zeiten
        val kamera = AgentTest.KameraAttrappe(videoBytes = 3 * 1024 * 1024 + 4321, bilderPlan = 60)
        val uhr = UhrDienst(0) { kamera.uhrNs() }.also { it.starten() }
        val zertifikat = Zertifikat.ladenOderErzeugen(File(tmp.root, "agent.p12"))
        val code = Protokoll.codeWuerfeln()
        val kennung = "9e0b5c1d2a3f4e60"
        val agent = Agent(kamera, Ablage(tmp.newFolder("aufnahmen")),
            geraet = { Protokoll.GeraetInfo("Gegenprobe", "JVM", "Attrappe", 0, kennung, "dev-0") },
            udpPort = { uhr.gebundenerPort }, akku = { 0.5 },
            schluessel = Protokoll.schluesselLeitgeraet(code, zertifikat.fingerabdruck),
            beweis = Protokoll.beweisAgent(code, zertifikat.fingerabdruck),
            akkuTemperatur = { 30.0 }, waerme = { 0 })
        val server = HttpServer(0, zertifikat.sslContext()) { agent.bearbeiten(it) }.also { it.starten() }
        val ruheTakt = Thread({
            try { while (true) { Thread.sleep(1000); agent.ruhePruefen() } } catch (_: InterruptedException) {}
        }, "ruhe").apply { isDaemon = true; start() }
        try {
            val angaben = JSONObject()
                .put("http_port", server.gebundenerPort).put("udp_port", uhr.gebundenerPort)
                .put("kennung", kennung).put("code", Protokoll.codeAnzeige(code))
                .put("fingerabdruck", zertifikat.fingerabdruck)
            // erst daneben schreiben, dann umbenennen: Wer auf die Datei wartet, liest sie nie halb
            ziel.parentFile?.mkdirs()
            val neu = File(ziel.path + ".neu")
            neu.writeText(angaben.toString(2) + "\n")
            assumeTrue("Datei $ziel lässt sich nicht anlegen", neu.renameTo(ziel))
            println("Gegenprobe: https://127.0.0.1:${server.gebundenerPort}, Uhr ${uhr.gebundenerPort}, $sekunden s, Angaben in $ziel")
            val ende = System.nanoTime() + sekunden * 1_000_000_000L
            while (System.nanoTime() < ende && ziel.exists()) Thread.sleep(200)
        } finally {
            ruheTakt.interrupt()
            server.beenden()
            uhr.beenden()
            ziel.delete()
        }
    }
}
