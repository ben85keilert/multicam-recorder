plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

android {
    namespace = "io.github.ben85keilert.multicam"
    compileSdk = 36

    defaultConfig {
        applicationId = "io.github.ben85keilert.multicam"
        // Android 8: Camera2 mit allem, was gebraucht wird; Handy 2 und Tablet sind noch unbekannt
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "0.1"
    }

    buildTypes {
        release {
            isMinifyEnabled = false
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
