package io.github.ben85keilert.multicam

import java.io.BufferedInputStream
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.FileInputStream
import java.io.InputStream
import java.io.OutputStream
import java.net.InetSocketAddress
import java.net.ServerSocket
import java.net.Socket
import java.net.SocketException
import java.net.URLDecoder
import java.util.Locale
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors
import javax.net.ssl.SSLContext
import javax.net.ssl.SSLServerSocket

/**
 * Kleiner HTTP/1.1-Server für das Protokoll: eine Anfrage je Verbindung, Körper höchstens 64 KB.
 * Mit `tls` verschlüsselt (Protokoll 2), ohne nur in Tests. Ohne Bibliothek, damit die App nichts
 * mitbringt, was gepflegt werden muss; auf der JVM prüfbar.
 */
class HttpServer(
    private val port: Int,
    private val tls: SSLContext? = null,
    private val bearbeiter: (Anfrage) -> Antwort,
) {

    /** `kopf`: Kopfzeilen, Namen klein. `lokaleAdresse`: Adresse dieses Geräts, über die die Verbindung kam. */
    class Anfrage(
        val methode: String,
        val weg: String,
        val koerper: ByteArray,
        val kopf: Map<String, String> = emptyMap(),
        val lokaleAdresse: String? = null,
    )

    class Antwort private constructor(
        val status: Int,
        val art: String,
        val daten: ByteArray?,
        val datei: File?,
        /** Erstes Byte der Datei, das gesendet wird. */
        val ab: Long = 0,
        /** Länge der Datei, als die Antwort entstand (für Content-Length und Content-Range). */
        val dateiLaenge: Long = 0,
        val kopf: Map<String, String> = emptyMap(),
        /** Läuft, nachdem die Antwort geschrieben ist (auch wenn die Gegenstelle abbrach). */
        val danach: (() -> Unit)? = null,
    ) {
        fun mitDanach(danach: () -> Unit) = Antwort(status, art, daten, datei, ab, dateiLaenge, kopf, danach)

        companion object {
            fun json(status: Int, text: String, kopf: Map<String, String> = emptyMap()) =
                Antwort(status, "application/json; charset=utf-8", text.toByteArray(Charsets.UTF_8), null, kopf = kopf)
            fun bytes(art: String, daten: ByteArray) = Antwort(200, art, daten, null)
            fun datei(datei: File) = Antwort(200, "application/octet-stream", null, datei, 0, datei.length())

            /** Rest der Datei ab `ab` (Vertrag, „Datei holen ab einer Stelle“); `ab` muss kleiner als die Länge sein. */
            fun dateiAb(datei: File, ab: Long): Antwort {
                val laenge = datei.length()
                require(ab in 0 until laenge) { "ab=$ab, Länge $laenge" }
                return Antwort(206, "application/octet-stream", null, datei, ab, laenge,
                    mapOf("Content-Range" to "bytes $ab-${laenge - 1}/$laenge"))
            }
        }
    }

    private var server: ServerSocket? = null
    private var pool: ExecutorService? = null

    val gebundenerPort: Int get() = server?.localPort ?: -1

    fun starten() {
        val s = if (tls != null) {
            (tls.serverSocketFactory.createServerSocket() as SSLServerSocket).apply {
                // nur TLS 1.2 und neuer (Vertrag); was das Gerät davon kann
                val neu = supportedProtocols.filter { it == "TLSv1.2" || it == "TLSv1.3" }
                if (neu.isNotEmpty()) enabledProtocols = neu.toTypedArray()
            }
        } else {
            ServerSocket()
        }
        s.reuseAddress = true
        s.bind(InetSocketAddress(port))
        server = s
        // 8 statt 6: Eine abgewiesene Anfrage hält ihren Faden eine halbe Sekunde (Agent, 401)
        val p = Executors.newFixedThreadPool(8)
        pool = p
        Thread({
            while (!s.isClosed) {
                // Der TLS-Handshake läuft erst beim ersten Lesen, also im Pool und unter soTimeout:
                // Eine Gegenstelle, die ihn verschleppt, hält die Annahme nicht auf.
                val verbindung = try { s.accept() } catch (_: SocketException) { break } catch (_: java.io.IOException) { continue }
                try {
                    p.execute { bedienen(verbindung) }
                } catch (_: java.util.concurrent.RejectedExecutionException) {
                    runCatching { verbindung.close() }
                    break
                }
            }
        }, "http-annahme").apply { isDaemon = true }.start()
    }

    fun beenden() {
        server?.close()
        pool?.shutdownNow()
        server = null
        pool = null
    }

    private fun bedienen(verbindung: Socket) {
        var danach: (() -> Unit)? = null
        try {
            verbindung.use { v ->
                v.soTimeout = 10_000
                val ein = BufferedInputStream(v.getInputStream())
                val aus = v.getOutputStream()
                val antwort = try {
                    val anfrage = lesen(ein, v.localAddress?.hostAddress)
                    try {
                        bearbeiter(anfrage)
                    } catch (f: Protokoll.Fehler) {
                        Antwort.json(409, Protokoll.fehler(f.message ?: "Fehler").toString())
                    } catch (f: Exception) {
                        Antwort.json(500, Protokoll.fehler(f.toString()).toString())
                    }
                } catch (f: javax.net.ssl.SSLException) {
                    return  // Handshake gescheitert (kein TLS, alte Gegenstelle): nichts zu antworten
                } catch (f: Exception) {
                    Antwort.json(400, Protokoll.fehler("Anfrage nicht lesbar: ${f.message}").toString())
                }
                danach = antwort.danach
                try { schreiben(aus, antwort) } catch (_: Exception) { /* Gegenstelle weg */ }
            }
        } catch (_: Exception) {
            // Verbindung beim Öffnen oder Schließen gescheitert: nichts zu tun
        } finally {
            danach?.let { runCatching(it) }
        }
    }

    private fun zeile(ein: InputStream): String {
        val puffer = ByteArrayOutputStream()
        while (true) {
            val b = ein.read()
            if (b < 0) throw IllegalStateException("Verbindung zu früh beendet")
            if (b == '\n'.code) break
            if (b != '\r'.code) puffer.write(b)
            if (puffer.size() > 8192) throw IllegalStateException("Zeile zu lang")
        }
        return puffer.toString(Charsets.ISO_8859_1.name())
    }

    private fun lesen(ein: InputStream, lokaleAdresse: String?): Anfrage {
        val teile = zeile(ein).split(" ")
        if (teile.size < 3) throw IllegalStateException("Anfragezeile")
        val methode = teile[0]
        val weg = URLDecoder.decode(teile[1].substringBefore('?'), "UTF-8")
        val kopf = HashMap<String, String>()
        while (true) {
            val zeile = zeile(ein)
            if (zeile.isEmpty()) break
            if (kopf.size >= 64) throw IllegalStateException("zu viele Kopfzeilen")
            val (name, wert) = zeile.split(":", limit = 2).let { it[0].trim() to it.getOrElse(1) { "" }.trim() }
            kopf[name.lowercase(Locale.ROOT)] = wert
        }
        val laenge = kopf["content-length"]?.toInt() ?: 0
        if (laenge < 0 || laenge > 65_536) throw IllegalStateException("Körper zu groß")
        val koerper = ByteArray(laenge)
        var gelesen = 0
        while (gelesen < laenge) {
            val n = ein.read(koerper, gelesen, laenge - gelesen)
            if (n < 0) throw IllegalStateException("Körper unvollständig")
            gelesen += n
        }
        return Anfrage(methode, weg, koerper, kopf, lokaleAdresse)
    }

    private fun schreiben(aus: OutputStream, a: Antwort) {
        val laenge = a.daten?.size?.toLong() ?: (a.dateiLaenge - a.ab)
        val text = when (a.status) {
            200 -> "OK"; 206 -> "Partial Content"; 400 -> "Bad Request"; 401 -> "Unauthorized"
            404 -> "Not Found"; 409 -> "Conflict"; 416 -> "Range Not Satisfiable"
            else -> "Internal Server Error"
        }
        val kopf = StringBuilder("HTTP/1.1 ${a.status} $text\r\nContent-Type: ${a.art}\r\n")
        for ((name, wert) in a.kopf) kopf.append(name).append(": ").append(wert).append("\r\n")
        kopf.append("Content-Length: $laenge\r\nConnection: close\r\n\r\n")
        aus.write(kopf.toString().toByteArray(Charsets.ISO_8859_1))
        if (a.daten != null) {
            aus.write(a.daten)
        } else {
            FileInputStream(a.datei!!).use { ein ->
                ein.channel.position(a.ab)
                // genau `laenge` Bytes: Die Datei ist fertig und wächst nicht, aber sicher ist sicher
                val puffer = ByteArray(1 shl 16)
                var rest = laenge
                while (rest > 0) {
                    val n = ein.read(puffer, 0, minOf(puffer.size.toLong(), rest).toInt())
                    if (n < 0) break
                    aus.write(puffer, 0, n)
                    rest -= n
                }
            }
        }
        aus.flush()
    }
}
