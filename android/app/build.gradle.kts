plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
    id("com.chaquo.python")
}

android {
    namespace = "app.unstuck"
    compileSdk = 35
    defaultConfig {
        applicationId = "app.unstuck"
        minSdk = 26
        targetSdk = 35
        versionCode = (System.getenv("GITHUB_RUN_NUMBER") ?: "1").toInt()
        versionName = "1.$versionCode"
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }  // phones, and the test phone on GitHub
    }
    // Otherwise anyone with a USB cable could read what the app saved
    buildTypes { getByName("debug") { isDebuggable = false } }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }
}

chaquopy {
    defaultConfig {
        version = "3.10"
        pip {
            install("httpx")
            install("python-dateutil")
            install("python-dotenv")
            install("Pillow")
        }
        extractPackages("unstuck")  // app.py, the page and the star are read as normal files
    }
}

dependencies { implementation("androidx.core:core-ktx:1.13.1") }

// The app's own Python files stay in one place, at the top of the project. They are copied when it is built
val copyApp by tasks.registering(Copy::class) {
    val top = rootDir.parentFile
    from(top) { include("*.py", "style.css", "trip.html", "icon.png", "static/*.ttf"); exclude("jobs.py", "hello_sarvam.py") }
    from(File(top, "local")) { exclude("desktop.py", "__pycache__/**") }
    from("phone_access.py")
    into("src/main/python/unstuck")
    doLast { File(projectDir, "src/main/python/unstuck/__init__.py").writeText("") }
}
tasks.named("preBuild") { dependsOn(copyApp) }
tasks.configureEach { if (name.contains("Python") && name != "copyApp") dependsOn(copyApp) }
