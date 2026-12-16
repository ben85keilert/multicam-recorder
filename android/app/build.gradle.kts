import java.util.Properties

plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

// Versionsnummer = Zahl der Commits: steigt mit jedem Commit, also ist jeder neuere Bau für
// Android ein Update (die App prüft damit, ob ein Release neuer ist; README „Aktualisieren“).
val commitZahl: Int = runCatching {
    providers.exec { commandLine("git", "rev-list", "--count", "HEAD") }
        .standardOutput.asText.get().trim().toInt()
}.getOrDefault(1)
val versionAngabe: String = (findProperty("agentVersion") as String?) ?: "dev-$commitZahl"

// Eigener Schlüssel außerhalb des Repos (README „Aktualisieren“); fehlt er, signiert Gradle mit
// dem Debug-Schlüssel des Rechners, und Updates aus GitHub lassen sich darüber nicht installieren.
val schluesselDatei = File(System.getProperty("user.home"), ".android/multicam-agent.properties")
val schluessel: Properties? = if (schluesselDatei.isFile)
    Properties().apply { schluesselDatei.inputStream().use { load(it) } } else null

android {
    namespace = "io.github.ben85keilert.multicam"
    compileSdk = 36

    defaultConfig {
        applicationId = "io.github.ben85keilert.multicam"
        // Android 8: Camera2 mit allem, was gebraucht wird; Handy 2 und Tablet sind noch unbekannt
        minSdk = 26
        targetSdk = 36
        versionCode = commitZahl
        versionName = versionAngabe
    }

    buildFeatures {
        buildConfig = true
    }

    signingConfigs {
        if (schluessel != null) {
            create("eigen") {
                storeFile = File(schluessel.getProperty("storeFile"))
                storePassword = schluessel.getProperty("storePassword")
                keyAlias = schluessel.getProperty("keyAlias")
                keyPassword = schluessel.getProperty("keyPassword")
            }
        }
    }

    buildTypes {
        // beide mit demselben Schlüssel: ein Bau vom Rechner und ein Release aus GitHub ersetzen sich
        debug {
            if (schluessel != null) signingConfig = signingConfigs.getByName("eigen")
        }
        release {
            isMinifyEnabled = false
            signingConfig = if (schluessel != null) signingConfigs.getByName("eigen")
                else signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    testOptions {
        unitTests.isReturnDefaultValues = true
    }
}

kotlin {
    compilerOptions {
        jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17)
    }
}

// Die Kotlin-Tests prüfen gegen dieselben Beispiele wie der Leitstand (protokoll/vertrag.md)
tasks.withType<Test>().configureEach {
    systemProperty("beispiele", rootProject.projectDir.resolve("../protokoll/beispiele").absolutePath)
}

dependencies {
    // keine Bibliotheken zur Laufzeit: Camera2, MediaRecorder, NSD und org.json bringt Android mit
    testImplementation("junit:junit:4.13.2")
    // org.json ist in Android eingebaut, in Tests auf der JVM nicht (Maven Central, 14.12.2026)
    testImplementation("org.json:json:20261213")
}
