package io.github.ben85keilert.multicam

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.net.ConnectivityManager
import android.net.nsd.NsdManager
import android.net.nsd.NsdServiceInfo
import android.net.wifi.WifiManager
import android.os.BatteryManager
import android.os.Build
import android.os.IBinder
import android.os.PowerManager
import java.io.File
import java.net.Inet4Address

/**
 * Vordergrunddienst vom Typ „camera“: hält Kamera, HTTP, Uhr und mDNS-Ankündigung, auch wenn der
 * Bildschirm aus ist. Gestartet nur aus der sichtbaren Aktivität (Android 14: Kamera im
 * Vordergrunddienst nur, wenn die App sichtbar war; Machbarkeit, Abschnitt 3.3).
 */
class AgentDienst : Service() {

    companion object {
        const val KANAL = "agent"
        @Volatile var laufend: AgentDienst? = null
            private set

        fun name(context: Context): String =
            context.getSharedPreferences("agent", MODE_PRIVATE).getString("name", null)
                ?: "${Build.MANUFACTURER} ${Build.MODEL}"

        fun adresse(context: Context): String? {
            val cm = context.getSystemService(ConnectivityManager::class.java)
            val lp = cm.getLinkProperties(cm.activeNetwork) ?: return null
            return lp.linkAddresses.map { it.address }.firstOrNull { it is Inet4Address }?.hostAddress
        }
    }

    lateinit var kamera: Kamera2
        private set
    lateinit var agent: Agent
        private set
    private var http: HttpServer? = null
    private var uhr: UhrDienst? = null
    private var nsd: NsdManager? = null
    private var ankuendigung: NsdManager.RegistrationListener? = null
    private var wach: PowerManager.WakeLock? = null
    private var wlan: WifiManager.WifiLock? = null
    private var gruppe: WifiManager.MulticastLock? = null
    @Volatile var startFehler: String? = null
        private set

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (laufend != null) return START_NOT_STICKY
        vordergrund()
        try {
            starten()
        } catch (f: Exception) {
            startFehler = f.toString()
        }
        laufend = this
        return START_NOT_STICKY
    }

    private fun vordergrund() {
        val nm = getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel(KANAL, "Kamera-Agent", NotificationManager.IMPORTANCE_LOW))
        val oeffnen = PendingIntent.getActivity(this, 0, Intent(this, MainActivity::class.java),
            PendingIntent.FLAG_IMMUTABLE)
        val n = Notification.Builder(this, KANAL)
            .setContentTitle("Multicam-Agent bereit")
            .setContentText("Kamera wartet auf den Leitstand")
            .setSmallIcon(android.R.drawable.ic_menu_camera)
            .setContentIntent(oeffnen)
            .setOngoing(true)
            .build()
        if (Build.VERSION.SDK_INT >= 30) {  // Typ „camera“ gibt es ab API 30 (Lint, 14.12.2026)
            startForeground(1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_CAMERA)
        } else {
            startForeground(1, n)
        }
    }

    private fun starten() {
        val pm = getSystemService(PowerManager::class.java)
        // ohne Zeitlimit: gilt, solange der Dienst läuft (sichtbar in der Benachrichtigung), frei in onDestroy
        @Suppress("WakelockTimeout")
        wach = pm.newWakeLock(PowerManager.PARTIAL_WAKE_LOCK, "multicam:agent").apply { acquire() }
        val wm = applicationContext.getSystemService(WifiManager::class.java)
        @Suppress("DEPRECATION")
        val art = if (Build.VERSION.SDK_INT >= 29) WifiManager.WIFI_MODE_FULL_LOW_LATENCY
            else WifiManager.WIFI_MODE_FULL_HIGH_PERF
        wlan = wm.createWifiLock(art, "multicam:wlan").apply { acquire() }
        gruppe = wm.createMulticastLock("multicam:mdns").apply { setReferenceCounted(false); acquire() }

        kamera = Kamera2(this)
        val ablage = Ablage(File(filesDir, "aufnahmen"))
        val udp = UhrDienst(Protokoll.UDP_PORT) { kamera.uhrNs() }.also { it.starten() }
        uhr = udp
        agent = Agent(
            kamera, ablage,
            geraet = { Protokoll.GeraetInfo(name(this), Build.MANUFACTURER, Build.MODEL, Build.VERSION.SDK_INT) },
            udpPort = { udp.gebundenerPort },
            akku = {
                getSystemService(BatteryManager::class.java)
                    .getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY).takeIf { it in 0..100 }?.div(100.0)
            },
        )
        http = HttpServer(Protokoll.HTTP_PORT) { agent.bearbeiten(it) }.also { it.starten() }
        ankuendigen(udp.gebundenerPort)
    }

    private fun ankuendigen(udpPort: Int) {
        val info = NsdServiceInfo().apply {
            serviceName = name(this@AgentDienst)
            serviceType = Protokoll.DIENST
            port = Protokoll.HTTP_PORT
            setAttribute("v", Protokoll.NUMMER.toString())
            setAttribute("name", name(this@AgentDienst))
            setAttribute("udp", udpPort.toString())
        }
        val zuhoerer = object : NsdManager.RegistrationListener {
            override fun onServiceRegistered(i: NsdServiceInfo) {}
            override fun onRegistrationFailed(i: NsdServiceInfo, fehler: Int) {
                startFehler = "mDNS-Ankündigung fehlgeschlagen ($fehler); Adresse von Hand eingeben"
            }
            override fun onServiceUnregistered(i: NsdServiceInfo) {}
            override fun onUnregistrationFailed(i: NsdServiceInfo, fehler: Int) {}
        }
        nsd = getSystemService(NsdManager::class.java).also {
            it.registerService(info, NsdManager.PROTOCOL_DNS_SD, zuhoerer)
        }
        ankuendigung = zuhoerer
    }

    override fun onDestroy() {
        laufend = null
        ankuendigung?.let { runCatching { nsd?.unregisterService(it) } }
        http?.beenden()
        uhr?.beenden()
        if (this::kamera.isInitialized) kamera.schliessen()
        gruppe?.release()
        wlan?.release()
        wach?.release()
        super.onDestroy()
    }
}
