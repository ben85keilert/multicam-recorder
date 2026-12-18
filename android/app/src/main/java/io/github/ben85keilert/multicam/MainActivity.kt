package io.github.ben85keilert.multicam

import android.Manifest
import android.app.Activity
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.BitmapFactory
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.text.InputType
import android.view.Gravity
import android.view.WindowManager
import android.widget.Button
import android.widget.EditText
import android.widget.ImageView
import android.widget.LinearLayout
import android.widget.TextView

/** Ein Bildschirm: Name, Kopplungscode und Adressen für den Leitstand, Zustand, kleine Vorschau, Dienst an/aus. */
class MainActivity : Activity() {

    private lateinit var status: TextView
    private lateinit var adresse: TextView
    private lateinit var code: TextView
    private lateinit var vorschau: ImageView
    private lateinit var knopf: Button
    private lateinit var update: TextView
    private lateinit var updateKnopf: Button
    private val takt = Handler(Looper.getMainLooper())

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        window.addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON)
        val spalte = LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            setPadding(32, 48, 32, 32)
        }
        val name = EditText(this).apply {
            setText(AgentDienst.name(this@MainActivity))
            inputType = InputType.TYPE_CLASS_TEXT
            hint = "Name des Geräts"
        }
        val merken = Button(this).apply {
            text = "Name merken (gilt nach Neustart des Dienstes)"
            setOnClickListener {
                getSharedPreferences("agent", MODE_PRIVATE).edit()
                    .putString("name", name.text.toString().trim().ifEmpty { null }).apply()
            }
        }
        val codeTitel = TextView(this).apply {
            textSize = 14f; gravity = Gravity.CENTER
            text = "Kopplungscode für den Leitstand"
        }
        code = TextView(this).apply {
            textSize = 28f; gravity = Gravity.CENTER
            typeface = android.graphics.Typeface.MONOSPACE
            setTextIsSelectable(false)
        }
        adresse = TextView(this).apply { textSize = 20f; gravity = Gravity.CENTER }
        status = TextView(this).apply { textSize = 16f }
        vorschau = ImageView(this).apply { adjustViewBounds = true }
        knopf = Button(this).apply { setOnClickListener { umschalten() } }
        update = TextView(this).apply { textSize = 14f }
        updateKnopf = Button(this).apply { setOnClickListener { updateSuchen() } }
        listOf(name, merken, codeTitel, code, adresse, status, knopf, vorschau, update, updateKnopf)
            .forEach { spalte.addView(it) }
        // Auf kleinen Schirmen passt nicht alles untereinander
        setContentView(android.widget.ScrollView(this).apply { addView(spalte) })
        code.text = Protokoll.codeAnzeige(AgentDienst.code(this))
        // Nur beim frischen Öffnen von selbst starten, nicht bei jeder Rückkehr in die App: Sonst lief der
        // Agent nach „Agent beenden“ wieder an, sobald die App erneut im Vordergrund war.
        if (savedInstanceState == null) {
            AgentDienst.vonAussenBeendet = false
            starten()
        }
    }

    override fun onResume() {
        super.onResume()
        if (schliessenFallsBeendet()) return
        takt.post(aktualisieren)
    }

    /** Über die Benachrichtigung beendet: die App ganz schließen, auch aus der Übersicht. */
    private fun schliessenFallsBeendet(): Boolean {
        if (!AgentDienst.vonAussenBeendet || AgentDienst.laufend != null) return false
        AgentDienst.vonAussenBeendet = false
        finishAndRemoveTask()
        return true
    }

    override fun onPause() {
        takt.removeCallbacks(aktualisieren)
        super.onPause()
    }

    private fun erlaubnisseFehlen(): List<String> {
        val noetig = mutableListOf(Manifest.permission.CAMERA)
        if (Build.VERSION.SDK_INT >= 33) noetig += Manifest.permission.POST_NOTIFICATIONS
        return noetig.filter { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }
    }

    override fun onRequestPermissionsResult(code: Int, rechte: Array<out String>, ergebnis: IntArray) {
        super.onRequestPermissionsResult(code, rechte, ergebnis)
        if (checkSelfPermission(Manifest.permission.CAMERA) == PackageManager.PERMISSION_GRANTED) dienstStarten()
        else status.text = "Ohne Kamera-Erlaubnis geht es nicht."
    }

    private fun starten() {
        val fehlen = erlaubnisseFehlen()
        if (fehlen.isEmpty()) {
            if (AgentDienst.laufend == null) dienstStarten()
        } else {
            requestPermissions(fehlen.toTypedArray(), 1)
        }
    }

    private fun dienstStarten() {
        startForegroundService(Intent(this, AgentDienst::class.java))
    }

    /** „Agent beenden“ beendet Dienst und App; sie startet erst wieder, wenn man sie neu öffnet. */
    /** Von Hand: sofort, aber nie während einer Aufnahme. */
    private fun updateSuchen() {
        if (!Selbstaktualisierung.darfInstallieren(this)) {
            Selbstaktualisierung.erlaubnisOeffnen(this)
            return
        }
        Selbstaktualisierung.suchen(this) {
            runCatching { AgentDienst.laufend?.agent?.zustand() }.getOrNull() !in setOf("wartet", "aufnahme")
        }
    }

    private fun umschalten() {
        if (AgentDienst.laufend != null) {
            stopService(Intent(this, AgentDienst::class.java))
            finishAndRemoveTask()
        } else {
            starten()
        }
    }

    private val aktualisieren = object : Runnable {
        override fun run() {
            if (schliessenFallsBeendet()) return
            val d = AgentDienst.laufend
            val alle = AgentDienst.adressen(this@MainActivity)
            adresse.text = buildString {
                if (alle.isEmpty()) append("kein Netz")
                else append(alle.joinToString("\n") { "$it:${Protokoll.HTTP_PORT}" })
                d?.zuletztUeber?.let { append("\nzuletzt erreicht über ").append(it).append(':').append(Protokoll.HTTP_PORT) }
            }
            knopf.text = if (d != null) "Agent beenden" else "Agent starten"
            if (d == null) {
                status.text = "Agent aus."
            } else {
                val z = runCatching { d.agent.zustandJson() }.getOrNull()
                status.text = buildString {
                    d.startFehler?.let { append("Fehler beim Start: ").append(it).append('\n') }
                    if (z != null) {
                        append("Zustand: ").append(z.optString("zustand"))
                        if (z.optString("zustand") == "ruhe") append(" (Kamera zu; „Einstellen“ im Leitstand weckt sie)")
                        append("   Bilder: ").append(z.optInt("bilder"))
                        if (!z.isNull("ruhe_in_s")) append("\nRuhe in ").append(z.optInt("ruhe_in_s")).append(" s")
                        if (!z.isNull("aufnahme_id")) append("\nAufnahme: ").append(z.optString("aufnahme_id"))
                        if (!z.isNull("fehler")) append("\nFehler: ").append(z.optString("fehler"))
                    }
                }
                val jpeg = runCatching { d.kamera.vorschauJpeg() }.getOrNull()
                if (jpeg != null) vorschau.setImageBitmap(BitmapFactory.decodeByteArray(jpeg, 0, jpeg.size))
                else if (z?.optString("zustand") in setOf("ruhe", "bereit")) vorschau.setImageDrawable(null)
            }
            update.text = "App ${BuildConfig.VERSION_NAME} (${BuildConfig.VERSION_CODE}). Update: ${Selbstaktualisierung.stand}"
            updateKnopf.text = if (Selbstaktualisierung.darfInstallieren(this@MainActivity))
                "Nach Update suchen" else "Updates erlauben („Unbekannte Apps installieren“)"
            takt.postDelayed(this, 500)
        }
    }
}
