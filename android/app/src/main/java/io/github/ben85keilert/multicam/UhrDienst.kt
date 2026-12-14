package io.github.ben85keilert.multicam

import java.net.DatagramPacket
import java.net.DatagramSocket
import java.net.InetSocketAddress
import java.net.SocketException

/**
 * Antwortet auf Uhr-Anfragen des Leitgeräts (protokoll/vertrag.md, „Uhr“): dieselbe Nummer und die
 * eigene Zeit beim Empfang. Die Uhr ist die der Zeitstempel je Bild (siehe [Kamera.uhrNs]).
 */
class UhrDienst(private val port: Int, private val uhrNs: () -> Long) {
    private var socket: DatagramSocket? = null

    val gebundenerPort: Int get() = socket?.localPort ?: -1

    fun starten() {
        val s = DatagramSocket(null)
        s.reuseAddress = true
        s.bind(InetSocketAddress(port))
        socket = s
        Thread({
            val puffer = ByteArray(64)
            val paket = DatagramPacket(puffer, puffer.size)
            while (!s.isClosed) {
                try {
                    paket.length = puffer.size
                    s.receive(paket)
                    val empfang = uhrNs()  // so früh wie möglich nach dem Empfang
                    val (nummer, _) = try {
                        Protokoll.udpLesen(paket.data.copyOf(paket.length))
                    } catch (_: Protokoll.Fehler) {
                        continue
                    }
                    val antwort = Protokoll.udpPaket(nummer, empfang)
                    s.send(DatagramPacket(antwort, antwort.size, paket.socketAddress))
                } catch (_: SocketException) {
                    break
                }
            }
        }, "uhr-udp").apply {
            isDaemon = true
            priority = Thread.MAX_PRIORITY
        }.start()
    }

    fun beenden() {
        socket?.close()
        socket = null
    }
}
