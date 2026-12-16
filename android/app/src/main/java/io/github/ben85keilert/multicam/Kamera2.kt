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
 * zielt nur auf den Leser. Zur Startzeit startet der Rekorder, und die Aufnahme-Anfrage zielt nur
 * auf ihn. Nach dem Stopp wird die Arbeitsdatei umbenannt und alles für die nächste Aufnahme neu
 * vorbereitet. **Stand 14.12.2026: übersetzt, auf keinem Handy gelaufen** (android/README.md).
 */
class Kamera2(private val context: Context) : Kamera {

    private val manager = context.getSystemService(CameraManager::class.java)
    private val faden = HandlerThread("kamera").apply { start() }
    private val handler = Handler(faden.looper)

    private var geraet: CameraDevice? = null
    private var sitzung: CameraCaptureSession? = null
    private var leser: ImageReader? = null
    private var rekorder: MediaRecorder? = null
    private var rekorderFlaeche: Surface? = null
    private var einstellung: Protokoll.Einstellung? = null
    private var regler: (CaptureRequest.Builder) -> Unit = {}
    private var drehung = 0

    @Volatile private var zeitquelleRealtime = true
    @Volatile private var letzteVorschau: ByteArray? = null
    @Volatile private var letzteVorschauMs = 0L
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

    /** Kleinste YUV-Größe ab 320 Pixel Breite mit dem Seitenverhältnis des Videos. */
    private fun vorschauGroesse(c: CameraCharacteristics, verhaeltnis: Double): Size {
        val alle = c.get(CameraCharacteristics.SCALER_STREAM_CONFIGURATION_MAP)
            ?.getOutputSizes(ImageFormat.YUV_420_888)?.sortedBy { it.width * it.height } ?: emptyList()
        return alle.firstOrNull { it.width >= 320 && Math.abs(it.width.toDouble() / it.height - verhaeltnis) < 0.05 }
            ?: alle.firstOrNull { it.width >= 320 } ?: Size(640, 480)
    }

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
        zeitquelleRealtime = istRealtime(c)
        drehung = drehungRechnen(c)
        val kamera = oeffnen(e.kamera)
        geraet = kamera
        einstellung = e

        val vorschauGroesse = vorschauGroesse(c, e.breite.toDouble() / e.hoehe)
        val vorschau = ImageReader.newInstance(vorschauGroesse.width, vorschauGroesse.height,
            ImageFormat.YUV_420_888, 2)
        vorschau.setOnImageAvailableListener({ r -> vorschauNehmen(r) }, handler)
        leser = vorschau
        rekorder = rekorderVorbereiten(e)
        rekorderFlaeche = rekorder!!.surface
        sitzung = try {
            sitzungBauen(kamera, listOf(rekorderFlaeche!!, vorschau.surface))
        } catch (f: Protokoll.Fehler) {
            // ohne Vorschau nochmal (Machbarkeit, Risiken: Vorschau und Aufnahme zugleich)
            leser = null
            vorschau.close()
            sitzungBauen(kamera, listOf(rekorderFlaeche!!))
        }

        // 1. Automatik messen lassen
        val auto = kamera.createCaptureRequest(CameraDevice.TEMPLATE_RECORD)
        grundregeln(auto, c, e.bildrate)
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
        var belichtungNs = 0L
        var isoWert = 0
        val belichtungSperren: (CaptureRequest.Builder) -> Unit
        if (manuell && belichtung != null && iso != null) {
            // Belichtung nie länger als ein Bild, sonst sinkt die Bildrate (VFR); ISO gleicht aus
            belichtungNs = minOf(belichtung, bilddauer * 9 / 10)
            val bereich = c.get(CameraCharacteristics.SENSOR_INFO_SENSITIVITY_RANGE)
            isoWert = (iso.toLong() * belichtung / belichtungNs).toInt()
                .let { if (bereich != null) it.coerceIn(bereich.lower, bereich.upper) else it }
            // Die Automatik verstärkt nach dem Sensor noch einmal (Boost, in ISO-Einheiten/100). Er
            // wirkt nur bei AE aus (CaptureRequest.CONTROL_POST_RAW_SENSITIVITY_BOOST, Android-Doku);
            // ohne ihn war das Pixel 10 im Dunkeln schwarz bei ISO 537 (android/README.md, Punkt 10).
            // Gesamt = ISO × Boost/100 der Automatik, bei gekürzter Belichtung im selben Verhältnis mehr;
            // was die ISO nicht schafft, trägt der Boost.
            val gesamt = iso.toDouble() * (boost ?: 100) / 100.0 * belichtung / belichtungNs
            val boostWert = if (boostBereich != null && boostBereich.upper > 100)
                (gesamt * 100.0 / isoWert).roundToInt().coerceIn(boostBereich.lower, boostBereich.upper) else null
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
        } else {
            // ohne Vorschau gab es nichts zu messen: Automatik, aber mit festem Bildratenbereich
            belichtungSperren = { b -> b.set(CaptureRequest.CONTROL_AE_MODE, CameraMetadata.CONTROL_AE_MODE_ON) }
            ist.put("belichtung", "automatisch (ohne Vorschau nicht gemessen)")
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
        val b = kamera.createCaptureRequest(CameraDevice.TEMPLATE_RECORD)
        regler(b)
        b.addTarget(rekorderFlaeche!!)
        b.setTag("aufnahme")
        val anfrage = b.build()
        aufnahmeGeplant = true
        val verzugMs = (startNs - uhrNs()) / 1_000_000
        handler.postDelayed({
            if (!aufnahmeGeplant) return@postDelayed
            try {
                r.start()
                aufnahmeSequenz = s.setRepeatingRequest(anfrage, zeitenNehmen, handler)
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

    private fun vorschauNehmen(r: ImageReader) {
        val bild = r.acquireLatestImage() ?: return
        bild.use {
            val jetzt = SystemClock.elapsedRealtime()
            if (jetzt - letzteVorschauMs < 400) return  // etwa 2 Bilder je Sekunde reichen zum Ausrichten
            letzteVorschauMs = jetzt
            val roh = ByteArrayOutputStream()
            YuvImage(nv21(it), ImageFormat.NV21, it.width, it.height, null)
                .compressToJpeg(Rect(0, 0, it.width, it.height), 70, roh)
            letzteVorschau = if (drehung == 0) roh.toByteArray() else {
                val bmp = BitmapFactory.decodeByteArray(roh.toByteArray(), 0, roh.size())
                val gedreht = Bitmap.createBitmap(bmp, 0, 0, bmp.width, bmp.height,
                    Matrix().apply { postRotate(drehung.toFloat()) }, true)
                ByteArrayOutputStream().also { gedreht.compress(Bitmap.CompressFormat.JPEG, 70, it) }.toByteArray()
            }
        }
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

    fun schliessen() {
        aufnahmeGeplant = false
        handler.post { schliessenIntern() }
        faden.quitSafely()
    }
}
