package io.github.ben85keilert.multicam

import android.annotation.SuppressLint
import android.content.Context
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.graphics.ImageFormat
import android.graphics.Matrix
import android.graphics.Rect
import android.graphics.YuvImage
import android.hardware.camera2.CameraCaptureSession
import android.hardware.camera2.CameraCharacteristics
import android.hardware.camera2.CameraDevice
import android.hardware.camera2.CameraManager
import android.hardware.camera2.CameraMetadata
import android.hardware.camera2.CaptureRequest
import android.hardware.camera2.CaptureResult
import android.hardware.camera2.TotalCaptureResult
import android.hardware.display.DisplayManager
import android.media.Image
import android.media.ImageReader
import android.media.MediaRecorder
import android.os.Build
import android.os.Handler
import android.os.HandlerThread
import android.os.SystemClock
import android.util.Range
import android.util.Size
import android.view.Display
import android.view.Surface
import org.json.JSONArray
import org.json.JSONObject
import java.io.ByteArrayOutputStream
import java.io.File
import java.util.concurrent.CountDownLatch
import java.util.concurrent.TimeUnit
import kotlin.math.roundToInt

/**
 * Camera2 mit fester Bildrate, gesperrtem Fokus und gesperrter Belichtung, Stabilisierung und Ton
 * aus; je Bild die Sensorzeit (SENSOR_TIMESTAMP, über onCaptureStarted).
 *
 * Ablauf: [einstellen] öffnet die Kamera, bereitet einen MediaRecorder auf eine Arbeitsdatei vor
 * und baut eine Sitzung aus Rekorder-Fläche und kleinem YUV-Leser (Vorschau). Die Vorschau-Anfrage
 * zielt nur auf den Leser. Zur Startzeit startet der Rekorder, und die Aufnahme-Anfrage zielt auf
 * ihn; mit `vorschau_aufnahme_jedes` = N geht jedes N-te Bild zusätzlich an den Leser. Nach dem
 * Stopp wird die Arbeitsdatei umbenannt und alles für die nächste Aufnahme neu vorbereitet.
 * [ruhen] schließt Kamera, Rekorder und Leser; der Faden bleibt.
 *
 * Was an welchem Handy geprüft ist, steht in android/README.md (Prüfliste). **Protokoll 2
 * (18.12.2026): Zoom, Obergrenze der Belichtung, Vorschau während der Aufnahme, Größe der
 * Vorschau und die Ruhe sind übersetzt, aber an keinem Handy gelaufen.**
 */
class Kamera2(private val context: Context) : Kamera {

    private val manager = context.getSystemService(CameraManager::class.java)
    private val faden = HandlerThread("kamera").apply { start() }
    private val handler = Handler(faden.looper)
    // Das JPEG der Vorschau entsteht auf einem eigenen Faden: Der Kamera-Faden trägt die Rückrufe
    // je Bild und soll während der Aufnahme nicht auf das Komprimieren warten.
    private val vorschauFaden = HandlerThread("vorschau").apply { start() }
    private val vorschauHandler = Handler(vorschauFaden.looper)

    private var geraet: CameraDevice? = null
    private var sitzung: CameraCaptureSession? = null
    @Volatile private var leser: ImageReader? = null
    private var rekorder: MediaRecorder? = null
    private var rekorderFlaeche: Surface? = null
    private var einstellung: Protokoll.Einstellung? = null
    private var regler: (CaptureRequest.Builder) -> Unit = {}
    private var drehung = 0

    @Volatile private var zeitquelleRealtime = true
    @Volatile private var letzteVorschau: ByteArray? = null
    @Volatile private var letzteVorschauMs = 0L
    @Volatile private var vorschauBeschaeftigt = false
    /** Zählt bei jedem Einstellen und jeder Ruhe hoch: Ein JPEG von davor wird nicht mehr gezeigt. */
    @Volatile private var vorschauStand = 0
    /** Wie `vorschau_aufnahme_jedes` gilt: 0 ohne Leser, höchstens die Bildrate. */
    @Volatile private var vorschauJedes = 0
    @Volatile private var letztesErgebnis: TotalCaptureResult? = null
    @Volatile private var fehlerText: String? = null
    @Volatile private var aufnahmeGeplant = false
    @Volatile private var aufnahmeAktiv = false
    private var aufnahmeSequenz = -1
    private var zielVideo: File? = null
    private var zielZeiten: File? = null
    private val zeiten = ArrayList<Long>()
    private val arbeitsdatei = File(context.filesDir, "aufnahmen/.laufend.tmp")

    init {
        // Zeitquelle der Standardkamera, damit die Uhr schon vor dem Einstellen stimmt
        hintereKamera()?.let { zeitquelleRealtime = istRealtime(manager.getCameraCharacteristics(it)) }
    }

    // ------------------------------------------------------------------ Uhr

    /** REALTIME: Sensorzeit = elapsedRealtimeNanos. Sonst (UNKNOWN) meist System.nanoTime: *ungeprüft*. */
    override fun uhrNs(): Long =
        if (zeitquelleRealtime) SystemClock.elapsedRealtimeNanos() else System.nanoTime()

    private fun istRealtime(c: CameraCharacteristics): Boolean =
        c.get(CameraCharacteristics.SENSOR_INFO_TIMESTAMP_SOURCE) ==
            CameraMetadata.SENSOR_INFO_TIMESTAMP_SOURCE_REALTIME

    // ------------------------------------------------------------------ Fähigkeiten

    private fun hintereKamera(): String? = manager.cameraIdList.firstOrNull {
        manager.getCameraCharacteristics(it).get(CameraCharacteristics.LENS_FACING) ==
            CameraMetadata.LENS_FACING_BACK
    } ?: manager.cameraIdList.firstOrNull()

    private val GROESSEN = listOf(Size(3840, 2160), Size(1920, 1080), Size(1280, 720), Size(640, 480))

    override fun infos(): List<Protokoll.KameraInfo> = manager.cameraIdList.map { id ->
        val c = manager.getCameraCharacteristics(id)
        val karte = c.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP)
        val festeRaten = (c.get(CameraCharacteristics.CONTROL_AE_AVAILABLE_TARGET_FPS_RANGES) ?: emptyArray())
            .filter { it.lower == it.upper }.map { it.upper }.distinct().sorted()
        val vorhanden = karte?.getOutputSizes(MediaRecorder::class.java)?.toSet() ?: emptySet()
        val formate = GROESSEN.filter { it in vorhanden }.map { g ->
            val kuerzeste = karte!!.getOutputMinFrameDuration(MediaRecorder::class.java, g)
            val hoechste = if (kuerzeste > 0) 1e9 / kuerzeste else 30.0
            Protokoll.Format(g.width, g.height, festeRaten.filter { it <= hoechste + 0.5 })
        }
        Protokoll.KameraInfo(
            id = id,
            richtung = when (c.get(CameraCharacteristics.LENS_FACING)) {
                CameraMetadata.LENS_FACING_BACK -> "hinten"
                CameraMetadata.LENS_FACING_FRONT -> "vorn"
                else -> "extern"
            },
            stufe = when (c.get(CameraCharacteristics.INFO_SUPPORTED_HARDWARE_LEVEL)) {
                CameraMetadata.INFO_SUPPORTED_HARDWARE_LEVEL_LEGACY -> "LEGACY"
                CameraMetadata.INFO_SUPPORTED_HARDWARE_LEVEL_LIMITED -> "LIMITED"
                CameraMetadata.INFO_SUPPORTED_HARDWARE_LEVEL_FULL -> "FULL"
                CameraMetadata.INFO_SUPPORTED_HARDWARE_LEVEL_3 -> "LEVEL_3"
                else -> "EXTERNAL"
            },
            zeitquelle = if (istRealtime(c)) "REALTIME" else "UNKNOWN",
            stabilisierungAbschaltbar = (c.get(CameraCharacteristics.CONTROL_AVAILABLE_VIDEO_STABILIZATION_MODES)
                ?: intArrayOf()).contains(CameraMetadata.CONTROL_VIDEO_STABILIZATION_MODE_OFF),
            fokusFestMoeglich = (c.get(CameraCharacteristics.LENS_INFO_MINIMUM_FOCUS_DISTANCE) ?: 0f) > 0f &&
                (c.get(CameraCharacteristics.CONTROL_AF_AVAILABLE_MODES) ?: intArrayOf())
                    .contains(CameraMetadata.CONTROL_AF_MODE_OFF),
            formate = formate,
            fokusKalibrierung = when (c.get(CameraCharacteristics.LENS_INFO_FOCUS_DISTANCE_CALIBRATION)) {
                CameraMetadata.LENS_INFO_FOCUS_DISTANCE_CALIBRATION_CALIBRATED -> "CALIBRATED"
                CameraMetadata.LENS_INFO_FOCUS_DISTANCE_CALIBRATION_APPROXIMATE -> "APPROXIMATE"
                else -> "UNCALIBRATED"
            },
            fokusNaechster = (c.get(CameraCharacteristics.LENS_INFO_MINIMUM_FOCUS_DISTANCE) ?: 0f).toDouble(),
            // CONTROL_ZOOM_RATIO gibt es ab Android 11 (API 30); davor geht nur Zoom 1
            zoomBereich = if (Build.VERSION.SDK_INT >= 30) {
                c.get(CameraCharacteristics.CONTROL_ZOOM_RATIO_RANGE)?.let { Pair(it.lower.toDouble(), it.upper.toDouble()) }
            } else null,
        )
    }

    // ------------------------------------------------------------------ Einstellen

    private fun <T> warten(was: String, sekunden: Long = 5, block: (fertig: (T) -> Unit, fehler: (String) -> Unit) -> Unit): T {
        val latch = CountDownLatch(1)
        var ergebnis: T? = null
        var fehler: String? = null
        handler.post {
            try {
                block({ ergebnis = it; latch.countDown() }, { fehler = it; latch.countDown() })
            } catch (f: Exception) {
                fehler = f.toString(); latch.countDown()
            }
        }
        if (!latch.await(sekunden, TimeUnit.SECONDS)) throw Protokoll.Fehler("$was: keine Antwort in $sekunden s")
        fehler?.let { throw Protokoll.Fehler("$was: $it") }
        @Suppress("UNCHECKED_CAST")
        return ergebnis as T
    }

    @SuppressLint("MissingPermission")  // die Aktivität holt die Erlaubnis, bevor der Dienst läuft
    private fun oeffnen(id: String): CameraDevice = warten("Kamera öffnen") { fertig, fehler ->
        manager.openCamera(id, object : CameraDevice.StateCallback() {
            override fun onOpened(camera: CameraDevice) = fertig(camera)
            override fun onDisconnected(camera: CameraDevice) {
                fehlerText = "Kamera getrennt (andere App?)"
                camera.close()
                fehler("getrennt")
            }
            override fun onError(camera: CameraDevice, error: Int) {
                fehlerText = "Kamerafehler $error"
                camera.close()
                fehler("Fehler $error")
            }
        }, handler)
    }

    private fun rekorderVorbereiten(e: Protokoll.Einstellung): MediaRecorder {
        arbeitsdatei.parentFile?.mkdirs()
        arbeitsdatei.delete()
        val r = if (Build.VERSION.SDK_INT >= 31) MediaRecorder(context) else @Suppress("DEPRECATION") MediaRecorder()
        // Kein Ton: MediaRecorder fügt sonst Bilder ein, um den Ton zu treffen (protokoll/vertrag.md)
        r.setVideoSource(MediaRecorder.VideoSource.SURFACE)
        r.setOutputFormat(MediaRecorder.OutputFormat.MPEG_4)
        r.setOutputFile(arbeitsdatei.absolutePath)
        r.setVideoEncoder(MediaRecorder.VideoEncoder.H264)
        r.setVideoSize(e.breite, e.hoehe)
        r.setVideoFrameRate(e.bildrate)
        r.setVideoEncodingBitRate(e.bitrate)
        r.setOrientationHint(drehung)
        r.prepare()
        return r
    }

    private fun sitzungBauen(kamera: CameraDevice, flaechen: List<Surface>): CameraCaptureSession =
        warten("Sitzung") { fertig, fehler ->
            @Suppress("DEPRECATION")  // die Variante mit SessionConfiguration gibt es erst ab API 28
            kamera.createCaptureSession(flaechen, object : CameraCaptureSession.StateCallback() {
                override fun onConfigured(session: CameraCaptureSession) = fertig(session)
                override fun onConfigureFailed(session: CameraCaptureSession) =
                    fehler("Kombination der Ströme nicht möglich")
            }, handler)
        }

    private val ergebnisMerken = object : CameraCaptureSession.CaptureCallback() {
        override fun onCaptureCompleted(s: CameraCaptureSession, r: CaptureRequest, e: TotalCaptureResult) {
            letztesErgebnis = e
        }
    }

    private fun grundregeln(b: CaptureRequest.Builder, c: CameraCharacteristics, bildrate: Int) {
        b.set(CaptureRequest.CONTROL_MODE, CameraMetadata.CONTROL_MODE_AUTO)
        b.set(CaptureRequest.CONTROL_AE_TARGET_FPS_RANGE, Range(bildrate, bildrate))
        b.set(CaptureRequest.CONTROL_VIDEO_STABILIZATION_MODE, CameraMetadata.CONTROL_VIDEO_STABILIZATION_MODE_OFF)
        if ((c.get(CameraCharacteristics.LENS_INFO_AVAILABLE_OPTICAL_STABILIZATION) ?: intArrayOf())
                .contains(CameraMetadata.LENS_OPTICAL_STABILIZATION_MODE_OFF)) {
            b.set(CaptureRequest.LENS_OPTICAL_STABILIZATION_MODE, CameraMetadata.LENS_OPTICAL_STABILIZATION_MODE_OFF)
        }
    }

    private fun anzeigeDrehung(): Int {
        val anzeige = context.getSystemService(DisplayManager::class.java).getDisplay(Display.DEFAULT_DISPLAY)
        return when (anzeige?.rotation) {
            Surface.ROTATION_90 -> 90
            Surface.ROTATION_180 -> 180
            Surface.ROTATION_270 -> 270
            else -> 0
        }
    }

    /** Drehung für Video und Vorschau nach dem Muster für JPEG_ORIENTATION (Camera2-Doku); *ungeprüft* am Gerät. */
    private fun drehungRechnen(c: CameraCharacteristics): Int {
        val sensor = c.get(CameraCharacteristics.SENSOR_ORIENTATION) ?: 90
        var geraetGrad = (360 - anzeigeDrehung()) % 360
        if (c.get(CameraCharacteristics.LENS_FACING) == CameraMetadata.LENS_FACING_FRONT) geraetGrad = -geraetGrad
        return (sensor + geraetGrad + 360) % 360
    }

    /**
     * Kleinste YUV-Größe ab `breite` Pixel mit dem Seitenverhältnis des Videos (`vorschau_breite`,
     * vor dem Drehen). Gibt es keine so breite, die größte mit dem Seitenverhältnis.
     */
    private fun vorschauGroesse(c: CameraCharacteristics, verhaeltnis: Double, breite: Int): Size {
        val alle = c.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP)
            ?.getOutputSizes(ImageFormat.YUV_420_888)?.sortedBy { it.width * it.height } ?: emptyList()
        val passend = alle.filter { Math.abs(it.width.toDouble() / it.height - verhaeltnis) < 0.05 }
        return passend.firstOrNull { it.width >= breite } ?: passend.lastOrNull()
            ?: alle.firstOrNull { it.width >= breite } ?: alle.lastOrNull() ?: Size(640, 480)
    }

    /** Läuft auf dem Kamera-Faden, wie das Lesen der Vorschaubilder: Kein Bild wird gelesen, während der Leser schließt. */
    private fun schliessenIntern() {
        try { sitzung?.close() } catch (_: Exception) {}
        sitzung = null
        try { geraet?.close() } catch (_: Exception) {}
        geraet = null
        try { rekorder?.release() } catch (_: Exception) {}
        rekorder = null
        rekorderFlaeche = null
        leser?.close()
        leser = null
    }

    override fun einstellen(e: Protokoll.Einstellung): JSONObject {
        if (aufnahmeGeplant) throw Protokoll.Fehler("Aufnahme läuft")
        if (e.belichtung == "fest") {
            throw Protokoll.Fehler("belichtung „fest“ mit vorgegebenen Werten ist noch nicht gebaut; bitte messen_dann_fest")
        }
        if (e.kamera !in manager.cameraIdList) throw Protokoll.Fehler("keine Kamera ${e.kamera}")
        val c = manager.getCameraCharacteristics(e.kamera)
        val info = infos().first { it.id == e.kamera }
        // Fokus vorgegeben: auf [0, nächster Fokus] begrenzt, wie es die Kamera selbst täte
        // (CaptureRequest.LENS_FOCUS_DISTANCE, Android-Doku); 0 = unendlich
        val fokusVorgabe: Float? = e.fokusDioptrien?.let { wert ->
            if (!info.fokusFestMoeglich) throw Protokoll.Fehler("Fokus lässt sich an Kamera ${e.kamera} nicht stellen")
            wert.toFloat().coerceIn(0f, info.fokusNaechster.toFloat())
        }
        val format = info.formate.firstOrNull { it.breite == e.breite && it.hoehe == e.hoehe }
            ?: throw Protokoll.Fehler("${e.breite}×${e.hoehe} gibt es an Kamera ${e.kamera} nicht")
        if (e.bildrate !in format.bildraten) {
            throw Protokoll.Fehler("${e.bildrate} Bilder/s fest gibt es bei ${e.breite}×${e.hoehe} nicht (${format.bildraten})")
        }
        fehlerText = null
        handler.post { schliessenIntern() }
        vorschauStand++
        letzteVorschau = null
        vorschauJedes = 0
        return try {
            einstellenOffen(e, c, info, fokusVorgabe)
        } catch (f: Exception) {
            // Nichts halb offen lassen: Der Agent hält die Kamera sonst für eingestellt oder für ruhend,
            // während sie Strom zieht
            einstellung = null
            handler.post { schliessenIntern() }
            throw f
        }
    }

    private fun einstellenOffen(e: Protokoll.Einstellung, c: CameraCharacteristics, info: Protokoll.KameraInfo,
                                fokusVorgabe: Float?): JSONObject {
        zeitquelleRealtime = istRealtime(c)
        drehung = drehungRechnen(c)
        val kamera = oeffnen(e.kamera)
        geraet = kamera
        einstellung = e

        rekorder = rekorderVorbereiten(e)
        rekorderFlaeche = rekorder!!.surface
        // Erst mit der gewünschten Breite der Vorschau, dann mit der kleinen, zuletzt ohne Vorschau
        // (Machbarkeit, Risiken: Vorschau und Aufnahme zugleich)
        var gebaut: CameraCaptureSession? = null
        for (breite in listOf(e.vorschauBreite, 640).distinct()) {
            val groesse = vorschauGroesse(c, e.breite.toDouble() / e.hoehe, breite)
            // 4 Bilder Vorrat: Der Leser darf die Kamera nie aufhalten, auch wenn ein Bild gerade kopiert wird
            val vorschau = ImageReader.newInstance(groesse.width, groesse.height, ImageFormat.YUV_420_888, 4)
            vorschau.setOnImageAvailableListener({ r -> vorschauNehmen(r) }, handler)
            try {
                gebaut = sitzungBauen(kamera, listOf(rekorderFlaeche!!, vorschau.surface))
                leser = vorschau
                break
            } catch (f: Protokoll.Fehler) {
                handler.post { vorschau.close() }
            }
        }
        sitzung = gebaut ?: sitzungBauen(kamera, listOf(rekorderFlaeche!!))
        vorschauJedes = if (leser != null) minOf(e.vorschauAufnahmeJedes, e.bildrate) else 0

        // Zoom: unter 1 schaltet ein Handy mit mehreren Rückkameras auf das Weitwinkel
        // (CaptureRequest.CONTROL_ZOOM_RATIO, Android-Doku). Er steht in jeder Anfrage, auch beim
        // Messen, damit Belichtung und Fokus an dem Bild gemessen werden, das aufgenommen wird.
        val zoomGilt: Double = info.zoomBereich?.let { e.zoom.coerceIn(it.first, it.second) } ?: 1.0
        val zoomSetzen: (CaptureRequest.Builder) -> Unit = { b ->
            if (Build.VERSION.SDK_INT >= 30 && zoomGilt != 1.0) b.set(CaptureRequest.CONTROL_ZOOM_RATIO, zoomGilt.toFloat())
        }

        // 1. Automatik messen lassen
        val auto = kamera.createCaptureRequest(CameraDevice.TEMPLATE_RECORD)
        grundregeln(auto, c, e.bildrate)
        zoomSetzen(auto)
        auto.set(CaptureRequest.CONTROL_AE_MODE, CameraMetadata.CONTROL_AE_MODE_ON)
        if (fokusVorgabe != null) {
            // gleich auf den vorgegebenen Fokus, damit die Belichtung am richtigen Bild misst
            auto.set(CaptureRequest.CONTROL_AF_MODE, CameraMetadata.CONTROL_AF_MODE_OFF)
            auto.set(CaptureRequest.LENS_FOCUS_DISTANCE, fokusVorgabe)
        } else {
            auto.set(CaptureRequest.CONTROL_AF_MODE, CameraMetadata.CONTROL_AF_MODE_CONTINUOUS_VIDEO)
        }
        auto.set(CaptureRequest.CONTROL_AWB_MODE, CameraMetadata.CONTROL_AWB_MODE_AUTO)
        leser?.let { auto.addTarget(it.surface) }
        val ziel = leser?.surface
        letztesErgebnis = null
        if (ziel != null) {
            sitzung!!.setRepeatingRequest(auto.build(), ergebnisMerken, handler)
            Thread.sleep(2000)
        }
        val gemessen = letztesErgebnis

        // 2. Sperren
        val manuell = (c.get(CameraCharacteristics.REQUEST_AVAILABLE_CAPABILITIES) ?: intArrayOf())
            .contains(CameraMetadata.REQUEST_AVAILABLE_CAPABILITIES_MANUAL_SENSOR)
        val ist = JSONObject().put("kamera", e.kamera).put("breite", e.breite).put("hoehe", e.hoehe)
            .put("bildrate", e.bildrate).put("bitrate", e.bitrate)
            .put("stabilisierung", if (info.stabilisierungAbschaltbar) "aus" else "nicht abschaltbar")
            .put("ton", "aus").put("zeitquelle", info.zeitquelle).put("drehung", drehung)
            .put("vorschau", leser != null)
            .put("zoom", zoomGilt).put("vorschau_aufnahme_jedes", vorschauJedes).put("ruhe_nach_s", e.ruheNachS)
        val bilddauer = 1_000_000_000L / e.bildrate
        val belichtung = gemessen?.get(CaptureResult.SENSOR_EXPOSURE_TIME)
        val iso = gemessen?.get(CaptureResult.SENSOR_SENSITIVITY)
        val fokus = fokusVorgabe ?: gemessen?.get(CaptureResult.LENS_FOCUS_DISTANCE)
        val boost = gemessen?.get(CaptureResult.CONTROL_POST_RAW_SENSITIVITY_BOOST)
        val boostBereich = c.get(CameraCharacteristics.CONTROL_POST_RAW_SENSITIVITY_BOOST_RANGE)
        val diagnose = JSONObject()
            .put("iso_bereich", bereichJson(c.get(CameraCharacteristics.SENSOR_INFO_SENSITIVITY_RANGE)))
            .put("iso_analog_max", c.get(CameraCharacteristics.SENSOR_MAX_ANALOG_SENSITIVITY) ?: JSONObject.NULL)
            .put("boost_bereich", bereichJson(boostBereich))
            .put("belichtung_bereich_ns", bereichJson(c.get(CameraCharacteristics.SENSOR_INFO_EXPOSURE_TIME_RANGE)))
            .put("automatik", ergebnisJson(gemessen))
            .put("fokus_kalibrierung", info.fokusKalibrierung)
            .put("fokus_naechster", info.fokusNaechster)
        leser?.let { diagnose.put("vorschau_groesse", JSONArray(listOf(it.width, it.height))) }
        var belichtungNs = 0L
        var isoWert = 0
        val belichtungSperren: (CaptureRequest.Builder) -> Unit
        if (manuell && belichtung != null && iso != null) {
            // Belichtung nie länger als ein Bild, sonst sinkt die Bildrate (VFR); ISO gleicht aus.
            // `belichtung_max_ns` zieht die Grenze tiefer (bewegte Tafel beim Kalibrieren), nie höher.
            val grenze = minOf(e.belichtungMaxNs ?: Long.MAX_VALUE, bilddauer * 9 / 10)
            val kuerzeste = c.get(CameraCharacteristics.SENSOR_INFO_EXPOSURE_TIME_RANGE)?.lower ?: 1L
            if (e.belichtungMaxNs != null) ist.put("belichtung_max_ns", maxOf(grenze, kuerzeste))
            val bereich = c.get(CameraCharacteristics.SENSOR_INFO_SENSITIVITY_RANGE)
            // Die Automatik verstärkt nach dem Sensor noch einmal (Boost, in ISO-Einheiten/100). Er
            // wirkt nur bei AE aus (CaptureRequest.CONTROL_POST_RAW_SENSITIVITY_BOOST, Android-Doku);
            // ohne ihn war das Pixel 10 im Dunkeln schwarz bei ISO 537 (android/README.md, Punkt 10).
            // Gesamt = ISO × Boost/100 der Automatik, bei gekürzter Belichtung im selben Verhältnis mehr;
            // was die ISO nicht schafft, trägt der Boost. `belichtung_korrektur` und `iso_max` gelten
            // je Kamera (Belichtung.waehlen); `helligkeit` nennt, wie viel vom Soll erreicht ist.
            val wahl = Belichtung.waehlen(belichtung, iso, boost, grenze, kuerzeste,
                bereich?.let { Pair(it.lower, it.upper) }, boostBereich?.let { Pair(it.lower, it.upper) },
                e.belichtungKorrektur, e.isoMax)
            belichtungNs = wahl.belichtungNs
            isoWert = wahl.iso
            val boostWert = wahl.boost
            ist.put("belichtung_korrektur", e.belichtungKorrektur)
                .put("helligkeit", (wahl.helligkeit * 100).roundToInt() / 100.0)
            if (e.isoMax != null) ist.put("iso_max", e.isoMax)
            belichtungSperren = { b ->
                b.set(CaptureRequest.CONTROL_AE_MODE, CameraMetadata.CONTROL_AE_MODE_OFF)
                b.set(CaptureRequest.SENSOR_EXPOSURE_TIME, belichtungNs)
                b.set(CaptureRequest.SENSOR_SENSITIVITY, isoWert)
                b.set(CaptureRequest.SENSOR_FRAME_DURATION, bilddauer)
                if (boostWert != null) b.set(CaptureRequest.CONTROL_POST_RAW_SENSITIVITY_BOOST, boostWert)
            }
            ist.put("belichtung", "fest").put("belichtung_ns", belichtungNs).put("iso", isoWert)
            if (boostWert != null) ist.put("boost", boostWert)
        } else if (gemessen != null) {
            // ohne MANUAL_SENSOR: die Automatik hat gemessen, jetzt festhalten
            belichtungSperren = { b ->
                b.set(CaptureRequest.CONTROL_AE_MODE, CameraMetadata.CONTROL_AE_MODE_ON)
                b.set(CaptureRequest.CONTROL_AE_LOCK, true)
            }
            ist.put("belichtung", "gesperrt (AE_LOCK)")
            if (e.belichtungMaxNs != null) diagnose.put("belichtung_max_ns", "nicht anwendbar (ohne MANUAL_SENSOR)")
            if (e.belichtungKorrektur != 0.0) diagnose.put("belichtung_korrektur", "nicht anwendbar (ohne MANUAL_SENSOR)")
        } else {
            // ohne Vorschau gab es nichts zu messen: Automatik, aber mit festem Bildratenbereich
            belichtungSperren = { b -> b.set(CaptureRequest.CONTROL_AE_MODE, CameraMetadata.CONTROL_AE_MODE_ON) }
            ist.put("belichtung", "automatisch (ohne Vorschau nicht gemessen)")
            if (e.belichtungMaxNs != null) diagnose.put("belichtung_max_ns", "nicht anwendbar (nicht gemessen)")
        }
        val fokusSperren: (CaptureRequest.Builder) -> Unit
        if (info.fokusFestMoeglich && fokus != null) {
            fokusSperren = { b ->
                b.set(CaptureRequest.CONTROL_AF_MODE, CameraMetadata.CONTROL_AF_MODE_OFF)
                b.set(CaptureRequest.LENS_FOCUS_DISTANCE, fokus)
            }
            ist.put("fokus", "fest").put("fokus_dioptrien", fokus.toDouble())
            diagnose.put("fokus_quelle", if (fokusVorgabe != null) "vorgegeben" else "gemessen")
        } else {
            fokusSperren = { b -> b.set(CaptureRequest.CONTROL_AF_MODE, CameraMetadata.CONTROL_AF_MODE_OFF) }
            ist.put("fokus", if ((c.get(CameraCharacteristics.LENS_INFO_MINIMUM_FOCUS_DISTANCE) ?: 0f) == 0f)
                "Fixfokus" else "nicht sperrbar")
        }
        regler = { b ->
            grundregeln(b, c, e.bildrate)
            zoomSetzen(b)
            belichtungSperren(b)
            fokusSperren(b)
            b.set(CaptureRequest.CONTROL_AWB_MODE, CameraMetadata.CONTROL_AWB_MODE_AUTO)
            b.set(CaptureRequest.CONTROL_AWB_LOCK, true)
        }
        vorschauStarten()
        if (leser != null) {
            // Was der Sensor mit den gesperrten Werten tatsächlich tut (Bilddauer, ISO, Boost)
            letztesErgebnis = null
            Thread.sleep(600)
            diagnose.put("gesperrt", ergebnisJson(letztesErgebnis))
        }
        return ist.put("diagnose", diagnose)
    }

    private fun <T : Comparable<T>> bereichJson(r: Range<T>?): Any =
        if (r == null) JSONObject.NULL else JSONArray(listOf(r.lower, r.upper))

    private fun ergebnisJson(r: CaptureResult?): Any = if (r == null) JSONObject.NULL else JSONObject()
        .put("belichtung_ns", r.get(CaptureResult.SENSOR_EXPOSURE_TIME) ?: JSONObject.NULL)
        .put("iso", r.get(CaptureResult.SENSOR_SENSITIVITY) ?: JSONObject.NULL)
        .put("boost", r.get(CaptureResult.CONTROL_POST_RAW_SENSITIVITY_BOOST) ?: JSONObject.NULL)
        .put("bilddauer_ns", r.get(CaptureResult.SENSOR_FRAME_DURATION) ?: JSONObject.NULL)
        .put("ae_modus", r.get(CaptureResult.CONTROL_AE_MODE) ?: JSONObject.NULL)
        .put("ae_zustand", r.get(CaptureResult.CONTROL_AE_STATE) ?: JSONObject.NULL)
        .put("fokus", r.get(CaptureResult.LENS_FOCUS_DISTANCE) ?: JSONObject.NULL)
        .put("af_modus", r.get(CaptureResult.CONTROL_AF_MODE) ?: JSONObject.NULL)
        .also { j ->
            // Welche der Rückkameras gerade das Bild liefert (nur logische Mehrfachkameras nennen sie)
            if (Build.VERSION.SDK_INT >= 29) {
                r.get(CaptureResult.LOGICAL_MULTI_CAMERA_ACTIVE_PHYSICAL_ID)?.let { j.put("aktive_kamera", it) }
            }
            if (Build.VERSION.SDK_INT >= 30) r.get(CaptureResult.CONTROL_ZOOM_RATIO)?.let { j.put("zoom", it.toDouble()) }
        }

    private fun vorschauStarten() {
        val kamera = geraet ?: return
        val ziel = leser?.surface ?: return
        val b = kamera.createCaptureRequest(CameraDevice.TEMPLATE_RECORD)
        regler(b)
        b.addTarget(ziel)
        sitzung?.setRepeatingRequest(b.build(), ergebnisMerken, handler)
    }

    // ------------------------------------------------------------------ Aufnahme

    private val zeitenNehmen = object : CameraCaptureSession.CaptureCallback() {
        override fun onCaptureStarted(s: CameraCaptureSession, r: CaptureRequest, zeitstempel: Long, nummer: Long) {
            if (r.tag == "aufnahme") synchronized(zeiten) { zeiten.add(zeitstempel) }
        }
        override fun onCaptureSequenceCompleted(s: CameraCaptureSession, sequenz: Int, nummer: Long) {
            if (sequenz == aufnahmeSequenz) sequenzEnde?.countDown()
        }
        override fun onCaptureSequenceAborted(s: CameraCaptureSession, sequenz: Int) {
            if (sequenz == aufnahmeSequenz) sequenzEnde?.countDown()
        }
    }
    @Volatile private var sequenzEnde: CountDownLatch? = null

    override fun aufnehmen(startNs: Long, video: File, zeiten: File) {
        val s = sitzung ?: throw Protokoll.Fehler("erst einstellen")
        val r = rekorder ?: throw Protokoll.Fehler("Rekorder nicht bereit")
        val kamera = geraet ?: throw Protokoll.Fehler("Kamera zu")
        zielVideo = video
        zielZeiten = zeiten
        synchronized(this.zeiten) { this.zeiten.clear() }
        // Alle Anfragen der Aufnahme tragen dasselbe Zeichen: Die Zeit je Bild wird für jedes Bild gemerkt.
        fun anfrage(mitVorschau: Boolean): CaptureRequest {
            val b = kamera.createCaptureRequest(CameraDevice.TEMPLATE_RECORD)
            regler(b)
            b.addTarget(rekorderFlaeche!!)
            if (mitVorschau) leser?.let { b.addTarget(it.surface) }
            b.setTag("aufnahme")
            return b.build()
        }
        // Vorschau während der Aufnahme: Von je N Bildern geht eines zusätzlich an den Leser
        // (CameraCaptureSession.setRepeatingBurst, Android-Doku). N = 1: jedes. N = 0: keines.
        val n = if (leser != null) vorschauJedes else 0
        val anfragen: List<CaptureRequest> = when {
            n <= 0 -> listOf(anfrage(false))
            n == 1 -> listOf(anfrage(true))
            else -> {
                val ohne = anfrage(false)
                listOf(anfrage(true)) + List(n - 1) { ohne }
            }
        }
        aufnahmeGeplant = true
        val verzugMs = (startNs - uhrNs()) / 1_000_000
        handler.postDelayed({
            if (!aufnahmeGeplant) return@postDelayed
            try {
                r.start()
                aufnahmeSequenz = if (anfragen.size == 1) s.setRepeatingRequest(anfragen[0], zeitenNehmen, handler)
                    else s.setRepeatingBurst(anfragen, zeitenNehmen, handler)
                aufnahmeAktiv = true
            } catch (f: Exception) {
                fehlerText = "Start: $f"
            }
        }, maxOf(0L, verzugMs))
    }

    override fun beenden(): Int {
        if (!aufnahmeGeplant) throw Protokoll.Fehler("keine Aufnahme")
        val ende = CountDownLatch(1)
        sequenzEnde = ende
        val warZuEnde = warten<Boolean>("Stopp") { fertig, _ ->
            aufnahmeGeplant = false
            if (aufnahmeAktiv) {
                vorschauStarten()  // ersetzt die Aufnahme-Anfrage; die Sequenz läuft zu Ende
                if (leser == null) sitzung?.stopRepeating()
                fertig(true)
            } else {
                fertig(false)  // Stopp vor der Startzeit: nichts aufgenommen
            }
        }
        if (warZuEnde) {
            ende.await(2, TimeUnit.SECONDS)
            Thread.sleep(100)  // letzte Puffer zum Kodierer
        }
        val anzahl = warten<Int>("Rekorder anhalten", 10) { fertig, _ ->
            val r = rekorder
            if (aufnahmeAktiv && r != null) {
                try { r.stop() } catch (f: RuntimeException) { fehlerText = "Rekorder: $f" }
            }
            aufnahmeAktiv = false
            fertig(synchronized(zeiten) { zeiten.size })
        }
        val video = zielVideo!!
        if (arbeitsdatei.exists() && anzahl > 0) arbeitsdatei.renameTo(video)
        else java.io.FileOutputStream(video).close()  // leere Datei: der Leitstand meldet 0 Bilder
        zielZeiten!!.writeText(Protokoll.zeitenCsv(synchronized(zeiten) { zeiten.toList() }))
        // Für die nächste Aufnahme: neuer Rekorder, neue Sitzung, gleiche Regler
        einstellung?.let { e ->
            try {
                val alteSitzung = sitzung
                val alterRekorder = rekorder
                handler.post {
                    try { alteSitzung?.close() } catch (_: Exception) {}
                    alterRekorder?.release()
                }
                rekorder = rekorderVorbereiten(e)
                rekorderFlaeche = rekorder!!.surface
                val flaechen = listOfNotNull(rekorderFlaeche, leser?.surface)
                sitzung = sitzungBauen(geraet!!, flaechen)
                vorschauStarten()
            } catch (f: Exception) {
                fehlerText = "Neu vorbereiten: $f"
            }
        }
        return anzahl
    }

    override fun bilder(): Int = synchronized(zeiten) { zeiten.size }
    override fun laeuft(): Boolean = aufnahmeGeplant || aufnahmeAktiv
    override fun fehler(): String? = fehlerText

    // ------------------------------------------------------------------ Vorschau

    /**
     * Auf dem Kamera-Faden: Bild sofort holen und freigeben, damit der Leser die Kamera nie aufhält;
     * nur die Kopie geht an den Vorschau-Faden, der das JPEG macht. Ist der noch beschäftigt oder das
     * letzte Bild zu jung, wird das Bild verworfen.
     */
    private fun vorschauNehmen(r: ImageReader) {
        val bild = try { r.acquireLatestImage() } catch (_: IllegalStateException) { null } ?: return
        val kopie: Triple<ByteArray, Int, Int> = bild.use {
            val jetzt = SystemClock.elapsedRealtime()
            // Zum Ausrichten reichen etwa 2 Bilder je Sekunde. Während der Aufnahme bestimmt
            // `vorschau_aufnahme_jedes` den Takt; mehr als 10 JPEG je Sekunde entstehen nie.
            val abstand = if (aufnahmeAktiv) 100 else 400
            if (vorschauBeschaeftigt || jetzt - letzteVorschauMs < abstand) return
            letzteVorschauMs = jetzt
            Triple(nv21(it), it.width, it.height)
        }
        val grad = drehung
        val stand = vorschauStand
        vorschauBeschaeftigt = true
        vorschauHandler.post {
            try {
                val jpeg = jpeg(kopie.first, kopie.second, kopie.third, grad)
                if (stand == vorschauStand) letzteVorschau = jpeg
            } catch (_: Exception) {
                // ein misslungenes Vorschaubild ist kein Fehler der Aufnahme
            } finally {
                vorschauBeschaeftigt = false
            }
        }
    }

    private fun jpeg(nv21: ByteArray, breite: Int, hoehe: Int, grad: Int): ByteArray {
        val roh = ByteArrayOutputStream()
        YuvImage(nv21, ImageFormat.NV21, breite, hoehe, null).compressToJpeg(Rect(0, 0, breite, hoehe), 70, roh)
        if (grad == 0) return roh.toByteArray()
        val bmp = BitmapFactory.decodeByteArray(roh.toByteArray(), 0, roh.size())
        val gedreht = Bitmap.createBitmap(bmp, 0, 0, bmp.width, bmp.height,
            Matrix().apply { postRotate(grad.toFloat()) }, true)
        return ByteArrayOutputStream().also { gedreht.compress(Bitmap.CompressFormat.JPEG, 70, it) }.toByteArray()
            .also { bmp.recycle(); gedreht.recycle() }
    }

    private fun nv21(bild: Image): ByteArray {
        val b = bild.width
        val h = bild.height
        val aus = ByteArray(b * h * 3 / 2)
        val y = bild.planes[0]
        var pos = 0
        for (zeile in 0 until h) {
            val puffer = y.buffer
            puffer.position(zeile * y.rowStride)
            if (y.pixelStride == 1) {
                puffer.get(aus, pos, b); pos += b
            } else {
                for (x in 0 until b) aus[pos++] = puffer.get(zeile * y.rowStride + x * y.pixelStride)
            }
        }
        val u = bild.planes[1]
        val v = bild.planes[2]
        for (zeile in 0 until h / 2) {
            for (x in 0 until b / 2) {
                aus[pos++] = v.buffer.get(zeile * v.rowStride + x * v.pixelStride)
                aus[pos++] = u.buffer.get(zeile * u.rowStride + x * u.pixelStride)
            }
        }
        return aus
    }

    override fun vorschauJpeg(): ByteArray? = letzteVorschau

    override fun vorschauInAufnahme(): Boolean = vorschauJedes > 0 && leser != null

    /** Ruhe: Sitzung, Kamera, Rekorder und Leser zu; der Faden bleibt für das nächste Einstellen. */
    override fun ruhen() {
        if (aufnahmeGeplant) throw Protokoll.Fehler("Aufnahme läuft")
        vorschauStand++
        letzteVorschau = null
        vorschauJedes = 0
        einstellung = null
        regler = {}
        warten<Boolean>("Kamera schließen") { fertig, _ ->
            schliessenIntern()
            arbeitsdatei.delete()
            fertig(true)
        }
    }

    fun schliessen() {
        aufnahmeGeplant = false
        handler.post { schliessenIntern() }
        faden.quitSafely()
        vorschauFaden.quitSafely()
    }
}
