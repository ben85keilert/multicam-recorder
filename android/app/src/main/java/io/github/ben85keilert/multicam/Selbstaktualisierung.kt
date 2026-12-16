package io.github.ben85keilert.multicam

import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.pm.PackageInstaller
import android.net.Uri
import android.os.Build
import android.provider.Settings
import org.json.JSONObject
import java.io.File
import java.net.HttpURLConnection
import java.net.URL

/**
 * Sucht auf GitHub nach einem neueren Release, lädt es, prüft die Prüfsumme und installiert es über
 * den PackageInstaller (android/README.md, „Aktualisieren“).
 *
 * Ohne Rückfrage geht es laut Android-Doku (PackageInstaller.SessionParams.setRequireUserAction)
 * nur, wenn die App sich selbst aktualisiert, REQUEST_INSTALL_PACKAGES erlaubt ist,
 * UPDATE_PACKAGES_WITHOUT_USER_ACTION im Manifest steht und targetSdk neu genug ist. Fragt Android
 * trotzdem nach (STATUS_PENDING_USER_ACTION), kommt eine Benachrichtigung zum Antippen.
 * **Stand 16.12.2026: übersetzt, auf keinem Handy gelaufen.**
 */
object Selbstaktualisierung {
    private const val KANAL = "aktualisierung"
    private const val AKTION_ERGEBNIS = "io.github.ben85keilert.multicam.INSTALLIERT"

    /** Letzter Stand, für den Bildschirm der App. */
    @Volatile var stand: String = "noch nicht gesucht"
        private set
    @Volatile private var laeuft = false

    fun darfInstallieren(context: Context): Boolean =
        context.packageManager.canRequestPackageInstalls()

    /** Öffnet die Einstellung „Unbekannte Apps installieren“ für diese App. */
    fun erlaubnisOeffnen(context: Context) {
        context.startActivity(Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
            Uri.parse("package:${context.packageName}")).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
    }

    /** Sucht im eigenen Faden; [darf] wird vor dem Installieren noch einmal gefragt. */
    fun suchen(context: Context, darf: () -> Boolean = { true }) {
        if (laeuft) return
        laeuft = true
        val app = context.applicationContext
        Thread({
            try {
                suchenJetzt(app, darf)
            } catch (f: Exception) {
                stand = "Fehler: ${f.message ?: f}"
            } finally {
                laeuft = false
            }
        }, "aktualisierung").start()
    }

    private fun suchenJetzt(context: Context, darf: () -> Boolean) {
        stand = "suche …"
        val release = JSONObject(text(Aktualisierung.NEUESTES))
        val angebot = Aktualisierung.angebot(release, JSONObject(text(Aktualisierung.beschreibungUrl(release))))
        if (!Aktualisierung.istNeuer(angebot, BuildConfig.VERSION_CODE)) {
            stand = "aktuell (${BuildConfig.VERSION_NAME}; neuestes Release ${angebot.versionName})"
            return
        }
        if (!darfInstallieren(context)) {
            stand = "${angebot.versionName} verfügbar, aber „Unbekannte Apps installieren“ ist nicht erlaubt"
            return
        }
        stand = "lade ${angebot.versionName} …"
        val apk = File(context.cacheDir, "aktualisierung.apk")
        laden(angebot.apkUrl, apk)
        if (Aktualisierung.sha256(apk) != angebot.sha256) {
            apk.delete()
            throw Aktualisierung.Fehler("Prüfsumme stimmt nicht, nicht installiert")
        }
        if (!darf()) {
            stand = "${angebot.versionName} geladen, wartet (Aufnahme oder Leitstand aktiv)"
            return
        }
        stand = "installiere ${angebot.versionName} …"
        installieren(context, apk)
    }

    private fun verbindung(adresse: String): HttpURLConnection =
        (URL(adresse).openConnection() as HttpURLConnection).apply {
            connectTimeout = 15_000
            readTimeout = 30_000
            instanceFollowRedirects = true  // Downloads leiten von github.com weiter (gleiches https)
            setRequestProperty("User-Agent", "multicam-agent")
            setRequestProperty("Accept", if (adresse.startsWith("https://api.github.com"))
                "application/vnd.github+json" else "application/octet-stream")
        }

    private fun text(adresse: String): String {
        val c = verbindung(adresse)
        try {
            if (c.responseCode != 200) throw Aktualisierung.Fehler("HTTP ${c.responseCode} bei $adresse")
            return c.inputStream.bufferedReader(Charsets.UTF_8).readText()
        } finally {
            c.disconnect()
        }
    }

    private fun laden(adresse: String, ziel: File) {
        val c = verbindung(adresse)
        try {
            if (c.responseCode != 200) throw Aktualisierung.Fehler("HTTP ${c.responseCode} beim Laden der App")
            c.inputStream.use { ein -> ziel.outputStream().use { ein.copyTo(it) } }
        } finally {
            c.disconnect()
        }
    }

    private fun installieren(context: Context, apk: File) {
        val installer = context.packageManager.packageInstaller
        val p = PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL)
        p.setAppPackageName(context.packageName)
        if (Build.VERSION.SDK_INT >= 31) {
            p.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED)
        }
        val nummer = installer.createSession(p)
        installer.openSession(nummer).use { s ->
            s.openWrite("app.apk", 0, apk.length()).use { aus ->
                apk.inputStream().use { it.copyTo(aus) }
                s.fsync(aus)
            }
            val ergebnis = Intent(AKTION_ERGEBNIS).setPackage(context.packageName)
            // MUTABLE: der Installer trägt Status und Rückfrage in dieses Intent ein
            val pi = PendingIntent.getBroadcast(context, nummer, ergebnis,
                PendingIntent.FLAG_UPDATE_CURRENT or
                    (if (Build.VERSION.SDK_INT >= 31) PendingIntent.FLAG_MUTABLE else 0))
            s.commit(pi.intentSender)
        }
    }

    private fun melden(context: Context, titel: String, text: String, antippen: PendingIntent?) {
        val nm = context.getSystemService(NotificationManager::class.java)
        nm.createNotificationChannel(NotificationChannel(KANAL, "Aktualisierung", NotificationManager.IMPORTANCE_DEFAULT))
        val n = Notification.Builder(context, KANAL)
            .setContentTitle(titel)
            .setContentText(text)
            .setSmallIcon(android.R.drawable.stat_sys_download_done)
            .setAutoCancel(true)
            .apply { if (antippen != null) setContentIntent(antippen) }
            .build()
        nm.notify(2, n)
    }

    /** Ergebnis der Installation; bei Rückfrage eine Benachrichtigung, die sie öffnet. */
    class Ergebnis : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            when (intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)) {
                PackageInstaller.STATUS_PENDING_USER_ACTION -> {
                    @Suppress("DEPRECATION")
                    val frage = intent.getParcelableExtra<Intent>(Intent.EXTRA_INTENT) ?: return
                    stand = "Android fragt nach: Benachrichtigung antippen"
                    melden(context, "Update bereit", "Antippen, um es zu installieren",
                        PendingIntent.getActivity(context, 0, frage.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
                            PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT))
                }
                PackageInstaller.STATUS_SUCCESS -> stand = "installiert"
                else -> stand = "Installation fehlgeschlagen: " +
                    (intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE) ?: "ohne Text")
            }
        }
    }

    /**
     * Nach dem Update ist der Dienst beendet. Neu starten darf ihn nur die sichtbare App (Kamera im
     * Vordergrunddienst, Android 14; AgentDienst), darum nur eine Benachrichtigung zum Antippen.
     */
    class NachUpdate : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            if (intent.action != Intent.ACTION_MY_PACKAGE_REPLACED) return
            melden(context, "Multicam-Agent aktualisiert (${BuildConfig.VERSION_NAME})",
                "Antippen, um den Agenten wieder zu starten",
                PendingIntent.getActivity(context, 0, Intent(context, MainActivity::class.java),
                    PendingIntent.FLAG_IMMUTABLE))
        }
    }
}
