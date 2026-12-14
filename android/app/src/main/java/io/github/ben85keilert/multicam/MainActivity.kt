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

/** Ein Bildschirm: Name, Adresse für den Leitstand, Zustand, kleine Vorschau, Dienst an/aus. */
class MainActivity : Activity() {

    private lateinit var status: TextView
    private lateinit var adresse: TextView
    private lateinit var vorschau: ImageView
    private lateinit var knopf: Button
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
        adresse = TextView(this).apply { textSize = 22f; gravity = Gravity.CENTER }
        status = TextView(this).apply { textSize = 16f }
        vorschau = ImageView(this).apply { adjustViewBounds = true }
        knopf = Button(this).apply { setOnClickListener { umschalten() } }
        listOf(name, merken, adresse, status, knopf, vorschau).forEach { spalte.addView(it) }
        setContentView(spalte)
    }

    override fun onResume() {
        super.onResume()
        if (erlaubnisseFehlen().isEmpty() && AgentDienst.laufend == null) dienstStarten()
        else if (erlaubnisseFehlen().isNotEmpty()) requestPermissions(erlaubnisseFehlen().toTypedArray(), 1)
        takt.post(aktualisieren)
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

    private fun dienstStarten() {
        startForegroundService(Intent(this, AgentDienst::class.java))
    }

    private fun umschalten() {
        if (AgentDienst.laufend != null) stopService(Intent(this, AgentDienst::class.java))
        else if (erlaubnisseFehlen().isEmpty()) dienstStarten()
    }

    private val aktualisieren = object : Runnable {
        override fun run() {
            val d = AgentDienst.laufend
            val ip = AgentDienst.adresse(this@MainActivity)
            adresse.text = if (ip != null) "$ip:${Protokoll.HTTP_PORT}" else "kein Netz"
            knopf.text = if (d != null) "Agent beenden" else "Agent starten"
            if (d == null) {
                status.text = "Agent aus."
            } else {
                val z = runCatching { d.agent.zustandJson() }.getOrNull()
                status.text = buildString {
                    d.startFehler?.let { append("Fehler beim Start: ").append(it).append('\n') }
                    if (z != null) {
                        append("Zustand: ").append(z.optString("zustand"))
                        append("   Bilder: ").append(z.optInt("bilder"))
                        if (!z.isNull("aufnahme_id")) append("\nAufnahme: ").append(z.optString("aufnahme_id"))
                        if (!z.isNull("fehler")) append("\nFehler: ").append(z.optString("fehler"))
                    }
                }
                val jpeg = runCatching { d.kamera.vorschauJpeg() }.getOrNull()
                if (jpeg != null) vorschau.setImageBitmap(BitmapFactory.decodeByteArray(jpeg, 0, jpeg.size))
            }
            takt.postDelayed(this, 500)
        }
    }
}
