package io.github.ben85keilert.multicam

import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotEquals
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Rule
import org.junit.Test
import org.junit.rules.TemporaryFolder
import java.io.File
import java.net.Socket
import java.net.URL
import java.security.MessageDigest
import java.security.cert.X509Certificate
import java.util.Date
import javax.net.ssl.HttpsURLConnection
import javax.net.ssl.SSLContext
import javax.net.ssl.SSLEngine
import javax.net.ssl.X509ExtendedTrustManager

/** Zertifikat des Agenten: von Hand gesetztes DER, Ablage, echter TLS-Handshake gegen den HttpServer (JVM). */
class ZertifikatTest {
    @get:Rule val tmp = TemporaryFolder()

    /** Nimmt jedes Zertifikat an und merkt es sich: So arbeitet das Leitgerät, es prüft danach nur den Fingerabdruck. */
    class Merker : X509ExtendedTrustManager() {
        @Volatile var gesehen: X509Certificate? = null
        override fun checkServerTrusted(kette: Array<X509Certificate>, art: String) { gesehen = kette[0] }
        override fun checkServerTrusted(kette: Array<X509Certificate>, art: String, s: Socket) { gesehen = kette[0] }
        override fun checkServerTrusted(kette: Array<X509Certificate>, art: String, e: SSLEngine) { gesehen = kette[0] }
        override fun checkClientTrusted(kette: Array<X509Certificate>, art: String) {}
        override fun checkClientTrusted(kette: Array<X509Certificate>, art: String, s: Socket) {}
        override fun checkClientTrusted(kette: Array<X509Certificate>, art: String, e: SSLEngine) {}
        override fun getAcceptedIssuers(): Array<X509Certificate> = emptyArray()

        fun kontext(): SSLContext = SSLContext.getInstance("TLS").apply { init(null, arrayOf(this@Merker), null) }
        fun fingerabdruck(): String = fingerabdruck(gesehen!!)
    }

    companion object {
        fun fingerabdruck(z: X509Certificate): String =
            MessageDigest.getInstance("SHA-256").digest(z.encoded).joinToString("") { "%02x".format(it) }

        fun oeffnen(port: Int, weg: String, merker: Merker): HttpsURLConnection =
            (URL("https://127.0.0.1:$port$weg").openConnection() as HttpsURLConnection).apply {
                sslSocketFactory = merker.kontext().socketFactory
                setHostnameVerifier { _, _ -> true }  // kein Name: Es zählt der Fingerabdruck
                connectTimeout = 5000
                readTimeout = 15000
            }
    }

    @Test
    fun erzeugtEinGueltigesSelbstUnterschriebenesZertifikat() {
        val z = Zertifikat.erzeugen()
        val x = z.x509
        assertEquals(3, x.version)
        assertEquals("1.2.840.10045.4.3.2", x.sigAlgOID)  // ecdsa-with-SHA256
        assertEquals("EC", x.publicKey.algorithm)
        assertEquals(256, (x.publicKey as java.security.interfaces.ECPublicKey).params.order.bitLength())
        assertEquals(x.subjectX500Principal, x.issuerX500Principal)
        assertEquals("CN=multicam-agent", x.subjectX500Principal.name)
        x.verify(x.publicKey)  // selbst unterschrieben
        x.checkValidity(Date())
        x.checkValidity(Date(System.currentTimeMillis() - 12 * 3600_000L))  // Uhr des Leitgeräts geht nach
        assertTrue("gilt bis Ende 2049", x.notAfter.time > Date().time + 20L * 365 * 24 * 3600_000L)
        assertTrue(x.serialNumber.signum() > 0)
        assertEquals(64, z.fingerabdruck.length)
        assertEquals(fingerabdruck(x), z.fingerabdruck)
        assertEquals(z.fingerabdruck, z.fingerabdruck.lowercase())
        assertNotEquals("jedes Gerät sein eigenes", z.fingerabdruck, Zertifikat.erzeugen().fingerabdruck)
    }

    @Test
    fun bleibtNachDemWiederladenDasselbe() {
        val datei = File(tmp.root, "agent.p12")
        assertNull(Zertifikat.laden(datei))
        val erstes = Zertifikat.ladenOderErzeugen(datei)
        assertTrue(datei.isFile)
        val zweites = Zertifikat.ladenOderErzeugen(datei)
        assertEquals(erstes.fingerabdruck, zweites.fingerabdruck)
        assertEquals(erstes.fingerabdruck, Zertifikat.laden(datei)!!.fingerabdruck)
        // eine unlesbare Datei führt zu einem neuen Zertifikat statt zu einem Absturz
        datei.writeText("kaputt")
        assertNull(Zertifikat.laden(datei))
        assertNotEquals(erstes.fingerabdruck, Zertifikat.ladenOderErzeugen(datei).fingerabdruck)
    }

    @Test
    fun handshakeGegenDenServerZeigtDenFingerabdruck() {
        val z = Zertifikat.ladenOderErzeugen(File(tmp.root, "agent.p12"))
        // wiedergeladen, wie nach einem Neustart der App
        val geladen = Zertifikat.laden(File(tmp.root, "agent.p12"))!!
        val server = HttpServer(0, geladen.sslContext()) { a ->
            HttpServer.Antwort.json(200, """{"weg": "${a.weg}", "ueber": "${a.lokaleAdresse}"}""")
        }.also { it.starten() }
        try {
            val merker = Merker()
            val v = oeffnen(server.gebundenerPort, "/v2/info", merker)
            assertEquals(200, v.responseCode)
            val text = v.inputStream.use { String(it.readBytes()) }
            assertTrue(text, text.contains("/v2/info") && text.contains("127.0.0.1"))
            assertEquals(z.fingerabdruck, merker.fingerabdruck())
            (merker.kontext().socketFactory.createSocket("127.0.0.1", server.gebundenerPort) as javax.net.ssl.SSLSocket).use { s ->
                s.soTimeout = 5000
                s.startHandshake()
                assertTrue(s.session.protocol, s.session.protocol in setOf("TLSv1.2", "TLSv1.3"))
            }
        } finally {
            server.beenden()
        }
    }

    @Test
    fun gescheiterterHandshakeHaeltDenServerNichtAuf() {
        val z = Zertifikat.erzeugen()
        val server = HttpServer(0, z.sslContext()) { HttpServer.Antwort.json(200, "{}") }.also { it.starten() }
        val offen = ArrayList<Socket>()
        try {
            // ein Leitstand vor Protokoll 2 spricht unverschlüsselt: Er bekommt keine Antwort, nur das Ende
            Socket("127.0.0.1", server.gebundenerPort).use { s ->
                s.soTimeout = 5000
                s.getOutputStream().write("GET /v1/info HTTP/1.1\r\nHost: x\r\n\r\n".toByteArray())
                s.getOutputStream().flush()
                val antwort = runCatching { s.getInputStream().readBytes() }.getOrDefault(ByteArray(0))
                assertTrue("keine HTTP-Antwort im Klartext", !String(antwort, Charsets.ISO_8859_1).startsWith("HTTP/"))
            }
            // Verbindungen, die nach dem Öffnen schweigen, halten je einen Faden, aber nicht die Annahme
            repeat(3) { offen += Socket("127.0.0.1", server.gebundenerPort) }
            val anfang = System.nanoTime()
            val merker = Merker()
            val v = oeffnen(server.gebundenerPort, "/v2/info", merker)
            assertEquals(200, v.responseCode)
            v.inputStream.use { it.readBytes() }
            assertTrue("Antwort ohne Warten auf die Schweiger", (System.nanoTime() - anfang) / 1_000_000 < 4000)
            assertEquals(z.fingerabdruck, merker.fingerabdruck())
        } finally {
            offen.forEach { runCatching { it.close() } }
            server.beenden()
        }
    }
}
