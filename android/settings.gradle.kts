// Gradle-Gerüst des Kamera-Agenten (Muster: hrv-research/apps/health_connect_sonde). Von Hand angelegt.
pluginManagement {
    repositories {
        google()
        mavenCentral()
        gradlePluginPortal()
    }
}
dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google()
        mavenCentral()
    }
}
rootProject.name = "MulticamAgent"
include(":app")
