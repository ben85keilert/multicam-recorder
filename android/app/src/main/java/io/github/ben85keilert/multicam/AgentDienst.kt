package io.github.ben85keilert.multicam

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.app.Service
import android.content.Context
import android.content.Intent
import android.content.pm.ServiceInfo
import android.graphics.drawable.Icon
import android.content.IntentFilter
import android.net.ConnectivityManager
import android.net.NetworkCapabilities
import android.net.nsd.NsdManager
import android.net.nsd.NsdServiceInfo
import android.net.wifi.WifiManager
import android.os.BatteryManager
import android.os.Build
import android.os.IBinder
import android.os.PowerManager
import java.io.File
import java.net.Inet4Address
import java.security.SecureRandom
import java.util.concurrent.Executors
import java.util.concurrent.ScheduledExecutorService
import java.util.concurrent.TimeUnit

/**
 * Vordergrunddienst vom Typ „camera“: hält Kamera, HTTPS, Uhr und mDNS-Ankündigung, auch wenn der
 * Bildschirm aus ist. Gestartet nur aus der sichtbaren Aktivität (Android 14: Kamera im
 * Vordergrunddienst nur, wenn die App sichtbar war; Machbarkeit, Abschnitt 3.3).
 *
 * Protokoll 2: Kennung und Kopplungscode liegen in den Einstellungen `agent`, das Zertifikat in
 * `filesDir/agent.p12` (alle drei bleiben, solange die App installiert ist; `allowBackup` ist aus).
 * Alle 10 s prüft der Dienst, ob die Kamera in die Ruhe soll; in der Ruhe gibt er die WLAN-Sperre
 * frei, die Wachsperre bleibt, damit der Leitstand ihn wecken kann.
 */
class AgentDienst : Service() {

    companion object {
        const val KANAL = "agent"
        /** Knopf „Beenden“ in der Benachrichtigung. */
        const val AKTION_BEENDEN = "io.github.ben85keilert.multicam.BEENDEN"
        @Volatile var laufend: AgentDienst? = null
            private set
        /** Über die Benachrichtigung beendet: Die Aktivität schließt sich dann auch, statt neu zu starten. */
        @Volatile var vonAussenBeendet = false

        fun name(context: Context): String =
            context.getSharedPreferences("agent", MODE_PRIVATE).getString("name", null)
                ?: "${Build.MANUFACTURER} ${Build.MODEL}"

        /**
         * Alle IPv4-Adressen aller WLAN-Netze des Geräts. Ein Handy kann mehrere haben; die des
         * „aktiven“ Netzes war am 14.12.2026 an Pixel 10 und Xiaomi nicht die, unter der der
         * Leitstand sie erreichte (android/README.md, Prüfliste 1). Ohne WLAN: die des aktiven Netzes.
         */
        fun adressen(context: Context): List<String> {
            val cm = context.getSystemService(ConnectivityManager::class.java)
            fun ipv4(netz: android.net.Network?): List<String> =
                cm.getLinkProperties(netz)?.linkAddresses.orEmpty().map { it.address }
                    .filterIsInstance<Inet4Address>().mapNotNull { it.hostAddress }
            @Suppress("DEPRECATION")  // allNetworks: der Ersatz (registerNetworkCallback) liefert nicht sofort
            val wlan = cm.allNetworks
                .filter { cm.getNetworkCapabilities(it)?.hasTransport(NetworkCapabilities.TRANSPORT_WIFI) == true }
                .flatMap { ipv4(it) }
            return wlan.ifEmpty { ipv4(cm.activeNetwork) }.distinct()
        }

        private fun gemerkt(context: Context, feld: String, neu: () -> String): String {
            val p = context.getSharedPreferences("agent", MODE_PRIVATE)
            p.getString(feld, null)?.let { return it }
            // commit statt apply: Der Wert muss auf der Platte sein, bevor ihn jemand abschreibt
            return neu().also { p.edit().putString(feld, it).commit() }
        }

        /** Kennung des Geräts: 16 Hex-Zeichen, einmal gewürfelt; dieselbe in `info` und im mDNS-Eintrag `id`. */
        @Synchronized
        fun kennung(context: Context): String = gemerkt(context, "kennung") {
            ByteArray(8).also { SecureRandom().nextBytes(it) }.joinToString("") { "%02x".format(it) }
        }

        /** Kopplungscode, einmal gewürfelt (protokoll/vertrag.md, „Sicherheit“). */
        @Synchronized
        fun code(context: Context): String = gemerkt(context, "code") { Protokoll.codeWuerfeln() }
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
    @Volatile private var letzteAnfrageMs = 0L
    /** Adresse dieses Geräts, über die zuletzt eine Anfrage kam: unter der erreicht der Leitstand es sicher. */
    @Volatile var zuletztUeber: String? = null
        private set
    private var ruheTakt: ScheduledExecutorService? = null
    private val wecker = android.os.Handler(android.os.Looper.getMainLooper())

    /** Beim Start und alle 6 Stunden nach einem Update suchen (README „Aktualisieren“). */
    private val suchen = object : Runnable {
        override fun run() {
            Selbstaktualisierung.suchen(this@AgentDienst) { darfAktualisieren() }
            wecker.postDelayed(this, 6 * 3600_000L)
        }
    }

    fun darfAktualisieren(): Boolean = Aktualisierung.darfJetzt(
        agent.zustand(), android.os.SystemClock.elapsedRealtime() - letzteAnfrageMs)

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == AKTION_BEENDEN) {
            vonAussenBeendet = true
            stopSelf()
            return START_NOT_STICKY
        }
        vonAussenBeendet = false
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
        val beenden = PendingIntent.getService(this, 1,
            Intent(this, AgentDienst::class.java).setAction(AKTION_BEENDEN), PendingIntent.FLAG_IMMUTABLE)
        val n = Notification.Builder(this, KANAL)
            .setContentTitle("Multicam-Agent bereit")
            .setContentText("Kamera wartet auf den Leitstand")
            .setSmallIcon(android.R.drawable.ic_menu_camera)
            .setContentIntent(oeffnen)
            .setOngoing(true)
            .addAction(Notification.Action.Builder(
                Icon.createWithResource(this, android.R.drawable.ic_menu_close_clear_cancel), "Beenden", beenden).build())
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
        // nicht gezählt: Ruhe und Wecken dürfen die Sperre mehrfach freigeben oder nehmen
        wlan = wm.createWifiLock(art, "multicam:wlan").apply { setReferenceCounted(false); acquire() }
        gruppe = wm.createMulticastLock("multicam:mdns").apply { setReferenceCounted(false); acquire() }

        kamera = Kamera2(this)
        val ablage = Ablage(File(filesDir, "aufnahmen"))
        val udp = UhrDienst(Protokoll.UDP_PORT) { kamera.uhrNs() }.also { it.starten() }
        uhr = udp
        val zertifikat = Zertifikat.ladenOderErzeugen(File(filesDir, "agent.p12"))
        val kennung = kennung(this)
        val code = code(this)
        agent = Agent(
            kamera, ablage,
            geraet = {
                Protokoll.GeraetInfo(name(this), Build.MANUFACTURER, Build.MODEL, Build.VERSION.SDK_INT,
                    kennung, BuildConfig.VERSION_NAME)
            },
            udpPort = { udp.gebundenerPort },
            akku = {
                getSystemService(BatteryManager::class.java)
                    .getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY).takeIf { it in 0..100 }?.div(100.0)
            },
            schluessel = Protokoll.schluesselLeitgeraet(code, zertifikat.fingerabdruck),
            beweis = Protokoll.beweisAgent(code, zertifikat.fingerabdruck),
            uhrMs = { android.os.SystemClock.elapsedRealtime() },
            akkuTemperatur = { akkuTemperatur() },
            waerme = { if (Build.VERSION.SDK_INT >= 29) pm.currentThermalStatus else null },
            beiRuhe = { ruht -> wlanSperre(!ruht) },
        )
        letzteAnfrageMs = android.os.SystemClock.elapsedRealtime() - 3600_000L
        http = HttpServer(Protokoll.HTTP_PORT, zertifikat.sslContext()) {
            letzteAnfrageMs = android.os.SystemClock.elapsedRealtime()
            it.lokaleAdresse?.let { a -> zuletztUeber = a }
            agent.bearbeiten(it)
        }.also { it.starten() }
        ankuendigen(udp.gebundenerPort, kennung)
        wecker.postDelayed(suchen, 30_000L)  // erst, wenn das WLAN sicher steht
        // eigener Faden: Das Schließen der Kamera wartet auf den Kamera-Faden und soll den Hauptfaden nicht halten
        ruheTakt = Executors.newSingleThreadScheduledExecutor { r -> Thread(r, "ruhe").apply { isDaemon = true } }.also {
            it.scheduleWithFixedDelay({ runCatching { agent.ruhePruefen() } }, 10, 10, TimeUnit.SECONDS)
        }
    }

    /** Akku-Temperatur in °C aus der letzten Meldung des Systems (Zehntelgrad), sonst `null`. */
    private fun akkuTemperatur(): Double? {
        val meldung = registerReceiver(null, IntentFilter(Intent.ACTION_BATTERY_CHANGED)) ?: return null
        val zehntel = meldung.getIntExtra(BatteryManager.EXTRA_TEMPERATURE, Int.MIN_VALUE)
        return if (zehntel == Int.MIN_VALUE) null else zehntel / 10.0
    }

    /** WLAN mit geringer Latenz braucht nur die wache Kamera; in der Ruhe darf das WLAN sparen. */
    private fun wlanSperre(halten: Boolean) {
        val w = wlan ?: return
        runCatching { if (halten) w.acquire() else if (w.isHeld) w.release() }
    }

    private fun ankuendigen(udpPort: Int, kennung: String) {
        val info = NsdServiceInfo().apply {
            serviceName = name(this@AgentDienst)
            serviceType = Protokoll.DIENST
            port = Protokoll.HTTP_PORT
            setAttribute("v", Protokoll.NUMMER.toString())
            setAttribute("name", name(this@AgentDienst))
            setAttribute("udp", udpPort.toString())
            setAttribute("id", kennung)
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

    /**
     * App aus der Übersicht gewischt: Agent aus, außer eine Aufnahme läuft oder wartet auf ihren Start;
     * dann bleibt er, bis „Beenden“ in der Benachrichtigung gedrückt wird.
     */
    override fun onTaskRemoved(rootIntent: Intent?) {
        val nimmtAuf = runCatching { agent.nimmtAuf() }.getOrDefault(false)
        if (!nimmtAuf) stopSelf()
        super.onTaskRemoved(rootIntent)
    }

    override fun onDestroy() {
        laufend = null
        wecker.removeCallbacks(suchen)
        ruheTakt?.shutdownNow()
        ankuendigung?.let { runCatching { nsd?.unregisterService(it) } }
        http?.beenden()
        uhr?.beenden()
        if (this::kamera.isInitialized) kamera.schliessen()
        gruppe?.release()
        wlan?.let { if (it.isHeld) it.release() }
        wach?.release()
        super.onDestroy()
    }
}
