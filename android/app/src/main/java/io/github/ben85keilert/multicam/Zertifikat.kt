package io.github.ben85keilert.multicam

import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.File
import java.math.BigInteger
import java.security.KeyPairGenerator
import java.security.KeyStore
import java.security.MessageDigest
import java.security.PrivateKey
import java.security.PublicKey
import java.security.SecureRandom
import java.security.Signature
import java.security.cert.CertificateFactory
import java.security.cert.X509Certificate
import java.security.spec.ECGenParameterSpec
import java.text.SimpleDateFormat
import java.util.Date
import java.util.Locale
import java.util.TimeZone
import javax.net.ssl.KeyManagerFactory
import javax.net.ssl.SSLContext

/**
 * Schlüssel und selbst unterschriebenes Zertifikat des Agenten (protokoll/vertrag.md, „Sicherheit“).
 *
 * Ohne Bibliothek: Das Zertifikat (X.509 v3, EC P-256, ecdsa-with-SHA256, nur ein Name) wird von
 * Hand in DER gesetzt und mit dem eigenen Schlüssel unterschrieben. Das Leitgerät prüft keine
 * Kette und keinen Namen, nur den Fingerabdruck (SHA-256 über DER). Ohne Android-Klassen, damit es
 * auf der JVM geprüft werden kann; der Schlüssel liegt als PKCS12 im privaten Speicher der App.
 */
class Zertifikat private constructor(private val schluessel: PrivateKey, val x509: X509Certificate) {

    /** SHA-256 über das Zertifikat in DER, 64 Hex-Zeichen klein. */
    val fingerabdruck: String =
        MessageDigest.getInstance("SHA-256").digest(x509.encoded).joinToString("") { "%02x".format(it) }

    /** Für den Server: bietet genau dieses Zertifikat an, prüft selbst niemanden. */
    fun sslContext(): SSLContext {
        // nur im Arbeitsspeicher, darum die Art, die das Gerät von Haus aus nimmt (Android: BKS)
        val speicher = KeyStore.getInstance(KeyStore.getDefaultType()).apply {
            load(null, null)
            setKeyEntry(EINTRAG, schluessel, KENNWORT, arrayOf(x509))
        }
        val kmf = KeyManagerFactory.getInstance(KeyManagerFactory.getDefaultAlgorithm())
        kmf.init(speicher, KENNWORT)
        return SSLContext.getInstance("TLS").apply { init(kmf.keyManagers, null, null) }
    }

    private fun ablegen(datei: File) {
        val speicher = KeyStore.getInstance("PKCS12").apply {
            load(null, null)
            setKeyEntry(EINTRAG, schluessel, KENNWORT, arrayOf(x509))
        }
        datei.parentFile?.mkdirs()
        // erst daneben schreiben, dann umbenennen: eine halbe Datei ergäbe beim nächsten Start
        // ein neues Zertifikat, und alle Leitgeräte müssten neu koppeln
        val neu = File(datei.path + ".neu")
        neu.outputStream().use { speicher.store(it, KENNWORT) }
        if (!neu.renameTo(datei)) {
            datei.delete()
            if (!neu.renameTo(datei)) throw IllegalStateException("Zertifikat lässt sich nicht ablegen: $datei")
        }
    }

    companion object {
        private const val EINTRAG = "agent"
        // Die Datei liegt im privaten Speicher der App; das Kennwort schützt nichts, PKCS12 verlangt eines.
        private val KENNWORT = "multicam".toCharArray()

        /** Lädt das Zertifikat aus `datei`; gibt es keins (oder ein unlesbares), entsteht ein neues. */
        fun ladenOderErzeugen(datei: File): Zertifikat {
            laden(datei)?.let { return it }
            return erzeugen().also { it.ablegen(datei) }
        }

        fun laden(datei: File): Zertifikat? {
            if (!datei.isFile) return null
            return try {
                val speicher = KeyStore.getInstance("PKCS12")
                datei.inputStream().use { speicher.load(it, KENNWORT) }
                val schluessel = speicher.getKey(EINTRAG, KENNWORT) as? PrivateKey ?: return null
                val x509 = speicher.getCertificate(EINTRAG) as? X509Certificate ?: return null
                Zertifikat(schluessel, x509)
            } catch (_: Exception) {
                null
            }
        }

        fun erzeugen(jetzt: Date = Date(), zufall: SecureRandom = SecureRandom()): Zertifikat {
            val paar = KeyPairGenerator.getInstance("EC").apply {
                initialize(ECGenParameterSpec("secp256r1"), zufall)
            }.generateKeyPair()
            val der = zertifikatDer(paar.public, paar.private, jetzt, zufall)
            val x509 = CertificateFactory.getInstance("X.509")
                .generateCertificate(ByteArrayInputStream(der)) as X509Certificate
            x509.verify(paar.public)  // Selbstprobe: lesbar und mit dem eigenen Schlüssel unterschrieben
            return Zertifikat(paar.private, x509)
        }

        // ---------------------------------------------------------------- DER von Hand

        private fun laenge(n: Int): ByteArray = when {
            n < 0x80 -> byteArrayOf(n.toByte())
            n < 0x100 -> byteArrayOf(0x81.toByte(), n.toByte())
            else -> byteArrayOf(0x82.toByte(), (n shr 8).toByte(), n.toByte())
        }

        private fun tlv(kennzahl: Int, vararg teile: ByteArray): ByteArray {
            val inhalt = ByteArrayOutputStream().also { aus -> teile.forEach { aus.write(it) } }.toByteArray()
            return ByteArrayOutputStream().apply {
                write(kennzahl); write(laenge(inhalt.size)); write(inhalt)
            }.toByteArray()
        }

        private fun bytes(vararg werte: Int) = ByteArray(werte.size) { werte[it].toByte() }

        // ecdsa-with-SHA256, 1.2.840.10045.4.3.2 (RFC 5758, Abschnitt 3.2: ohne Parameter)
        private val ALGORITHMUS = tlv(0x30, bytes(0x06, 0x08, 0x2A, 0x86, 0x48, 0xCE, 0x3D, 0x04, 0x03, 0x02))

        private fun utc(zeit: Date): ByteArray {
            val form = SimpleDateFormat("yyMMddHHmmss'Z'", Locale.ROOT).apply { timeZone = TimeZone.getTimeZone("UTC") }
            return tlv(0x17, form.format(zeit).toByteArray(Charsets.US_ASCII))
        }

        private fun zertifikatDer(oeffentlich: PublicKey, privat: PrivateKey, jetzt: Date, zufall: SecureRandom): ByteArray {
            val version = tlv(0xA0, bytes(0x02, 0x01, 0x02))                       // [0] EXPLICIT INTEGER 2 = v3
            val nummer = tlv(0x02, BigInteger(63, zufall).add(BigInteger.ONE).toByteArray())
            // Name: nur CN (2.5.4.3) als UTF8String
            val name = tlv(0x30, tlv(0x31, tlv(0x30, bytes(0x06, 0x03, 0x55, 0x04, 0x03),
                tlv(0x0C, "multicam-agent".toByteArray(Charsets.UTF_8)))))
            // von gestern (Uhr des Leitgeräts darf nachgehen) bis Ende 2049, der Grenze von UTCTime
            val gueltig = tlv(0x30, utc(Date(jetzt.time - 24 * 3600_000L)),
                tlv(0x17, "491231235959Z".toByteArray(Charsets.US_ASCII)))
            val tbs = tlv(0x30, version, nummer, ALGORITHMUS, name, gueltig, name, oeffentlich.encoded)
            val unterschrift = Signature.getInstance("SHA256withECDSA").run {
                initSign(privat, zufall)
                update(tbs)
                sign()
            }
            return tlv(0x30, tbs, ALGORITHMUS, tlv(0x03, bytes(0x00), unterschrift))
        }
    }
}
