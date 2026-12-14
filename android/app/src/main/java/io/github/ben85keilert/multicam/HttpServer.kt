package io.github.ben85keilert.multicam

import java.io.BufferedInputStream
import java.io.ByteArrayOutputStream
import java.io.File
import java.io.InputStream
import java.io.OutputStream
import java.net.InetSocketAddress
import java.net.ServerSocket
import java.net.Socket
import java.net.SocketException
import java.net.URLDecoder
import java.util.concurrent.ExecutorService
import java.util.concurrent.Executors

/**
 * Kleiner HTTP/1.1-Server für Protokoll 1: eine Anfrage je Verbindung, Körper höchstens 64 KB.
 * Ohne Bibliothek, damit die App nichts mitbringt, was gepflegt werden muss; auf der JVM prüfbar.
 */
class HttpServer(private val port: Int, private val bearbeiter: (Anfrage) -> Antwort) {

    data class Anfrage(val methode: String, val weg: String, val koerper: ByteArray)

    class Antwort private constructor(
        val status: Int,
        val art: String,
        val daten: ByteArray?,
        val datei: File?,
    ) {
        companion object {
            fun json(status: Int, text: String) =
                Antwort(status, "application/json; charset=utf-8", text.toByteArray(Charsets.UTF_8), null)
            fun bytes(art: String, daten: ByteArray) = Antwort(200, art, daten, null)
            fun datei(datei: File) = Antwort(200, "application/octet-stream", null, datei)
        }
    }

    private var server: ServerSocket? = null
    private var pool: ExecutorService? = null

    val gebundenerPort: Int get() = server?.localPort ?: -1

    fun starten() {
        val s = ServerSocket()
        s.reuseAddress = true
        s.bind(InetSocketAddress(port))
        server = s
        val p = Executors.newFixedThreadPool(6)
        pool = p
        Thread({
            while (!s.isClosed) {
                val verbindung = try { s.accept() } catch (_: SocketException) { break }
                p.execute { bedienen(verbindung) }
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
        verbindung.use { v ->
            v.soTimeout = 10_000
            val ein = BufferedInputStream(v.getInputStream())
            val aus = v.getOutputStream()
            val antwort = try {
                val anfrage = lesen(ein)
                try {
                    bearbeiter(anfrage)
                } catch (f: Protokoll.Fehler) {
                    Antwort.json(409, Protokoll.fehler(f.message ?: "Fehler").toString())
                } catch (f: Exception) {
                    Antwort.json(500, Protokoll.fehler(f.toString()).toString())
                }
            } catch (f: Exception) {
                Antwort.json(400, Protokoll.fehler("Anfrage nicht lesbar: ${f.message}").toString())
            }
            try { schreiben(aus, antwort) } catch (_: Exception) { /* Gegenstelle weg */ }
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

    private fun lesen(ein: InputStream): Anfrage {
        val teile = zeile(ein).split(" ")
        if (teile.size < 3) throw IllegalStateException("Anfragezeile")
        val methode = teile[0]
        val weg = URLDecoder.decode(teile[1].substringBefore('?'), "UTF-8")
        var laenge = 0
        while (true) {
            val kopf = zeile(ein)
            if (kopf.isEmpty()) break
            val (name, wert) = kopf.split(":", limit = 2).let { it[0].trim() to it.getOrElse(1) { "" }.trim() }
            if (name.equals("Content-Length", ignoreCase = true)) laenge = wert.toInt()
        }
        if (laenge < 0 || laenge > 65_536) throw IllegalStateException("Körper zu groß")
        val koerper = ByteArray(laenge)
        var gelesen = 0
        while (gelesen < laenge) {
            val n = ein.read(koerper, gelesen, laenge - gelesen)
            if (n < 0) throw IllegalStateException("Körper unvollständig")
            gelesen += n
        }
        return Anfrage(methode, weg, koerper)
    }

    private fun schreiben(aus: OutputStream, a: Antwort) {
        val laenge = a.daten?.size?.toLong() ?: a.datei!!.length()
        val text = when (a.status) {
            200 -> "OK"; 400 -> "Bad Request"; 404 -> "Not Found"; 409 -> "Conflict"
            else -> "Internal Server Error"
        }
        val kopf = "HTTP/1.1 ${a.status} $text\r\nContent-Type: ${a.art}\r\n" +
            "Content-Length: $laenge\r\nConnection: close\r\n\r\n"
        aus.write(kopf.toByteArray(Charsets.ISO_8859_1))
        if (a.daten != null) {
            aus.write(a.daten)
        } else {
            a.datei!!.inputStream().use { it.copyTo(aus, 1 shl 16) }
        }
        aus.flush()
    }
}
