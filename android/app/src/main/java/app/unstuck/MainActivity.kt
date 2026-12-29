package app.unstuck

import android.Manifest
import android.annotation.SuppressLint
import android.app.Activity
import android.content.ActivityNotFoundException
import android.content.ComponentName
import android.content.Intent
import android.content.pm.PackageManager
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.print.PrintAttributes
import android.print.PrintManager
import android.provider.AlarmClock
import android.provider.MediaStore
import android.provider.Settings
import android.util.Base64
import android.util.Log
import android.webkit.*
import androidx.core.content.FileProvider
import com.chaquo.python.Python
import java.io.File
import kotlin.concurrent.thread

/** One window that shows the page. The Python server behind it runs inside this app. */
class MainActivity : Activity() {
    private lateinit var web: WebView
    private var picked: ValueCallback<Array<Uri>>? = null
    private var photo: Uri? = null
    private var micAsked: PermissionRequest? = null

    @SuppressLint("SetJavaScriptEnabled")
    override fun onCreate(saved: Bundle?) {
        super.onCreate(saved)
        web = WebView(this).apply {
            setBackgroundColor(0xFF04050A.toInt())
            settings.javaScriptEnabled = true
            settings.domStorageEnabled = true
            settings.mediaPlaybackRequiresUserGesture = false   // so that the coach can speak by itself
            addJavascriptInterface(Bridge(), "Phone")
            webViewClient = object : WebViewClient() {
                override fun shouldOverrideUrlLoading(view: WebView, request: WebResourceRequest): Boolean {
                    if (request.url.host == "127.0.0.1") return false
                    outside(request.url.toString())             // every other page opens in its own app
                    return true
                }

                /** The part that draws the page has crashed. Without this, Android closes the whole app. */
                override fun onRenderProcessGone(view: WebView, detail: RenderProcessGoneDetail): Boolean {
                    Log.e("Unstuck", "The page stopped. Crashed: ${detail.didCrash()}")
                    if (System.currentTimeMillis() - lastCrash > 60_000) { lastCrash = System.currentTimeMillis(); recreate() } else finish()
                    return true
                }
            }
            webChromeClient = Chrome()
        }
        setContentView(web)
        thread {
            val address = Python.getInstance().getModule("main").callAttr("begin", filesDir.path).toString()
            runOnUiThread { web.loadUrl(address) }
        }
    }

    private inner class Chrome : WebChromeClient() {
        override fun onPermissionRequest(request: PermissionRequest) {
            if (request.origin.host != "127.0.0.1") return request.deny()
            if (checkSelfPermission(Manifest.permission.RECORD_AUDIO) == PackageManager.PERMISSION_GRANTED) request.grant(arrayOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE))
            else { micAsked = request; requestPermissions(arrayOf(Manifest.permission.RECORD_AUDIO), 1) }
        }

        override fun onShowFileChooser(view: WebView, callback: ValueCallback<Array<Uri>>, params: FileChooserParams): Boolean {
            picked?.onReceiveValue(null)
            picked = callback
            val folder = File(cacheDir, "shared").apply { mkdirs() }
            photo = FileProvider.getUriForFile(this@MainActivity, "app.unstuck.files", File(folder, "photo.jpg"))
            val camera = Intent(MediaStore.ACTION_IMAGE_CAPTURE).putExtra(MediaStore.EXTRA_OUTPUT, photo).addFlags(Intent.FLAG_GRANT_WRITE_URI_PERMISSION)
            val files = Intent(Intent.ACTION_GET_CONTENT).setType("*/*").addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_MIME_TYPES, arrayOf("image/*", "application/pdf", "text/*", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"))
            startActivityForResult(Intent.createChooser(files, "Photo or file").putExtra(Intent.EXTRA_INITIAL_INTENTS, arrayOf(camera)), 2)
            return true
        }
    }

    @Deprecated("The older way is shorter, and still works")
    override fun onActivityResult(code: Int, result: Int, data: Intent?) {
        super.onActivityResult(code, result, data)
        if (code != 2) return
        val chosen = if (result != RESULT_OK) null else (data?.data ?: photo)?.let { arrayOf(it) }
        picked?.onReceiveValue(chosen)
        picked = null
    }

    override fun onRequestPermissionsResult(code: Int, names: Array<String>, results: IntArray) {
        super.onRequestPermissionsResult(code, names, results)
        if (code == 1) micAsked?.let { if (results.firstOrNull() == PackageManager.PERMISSION_GRANTED) it.grant(arrayOf(PermissionRequest.RESOURCE_AUDIO_CAPTURE)) else it.deny() }
        if (code == 1) micAsked = null
        if (code == 3 && !Listener.allowed(this)) {             // then ask for WhatsApp, on the phone's own settings page
            try { startActivity(Intent(Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS)) } catch (_: ActivityNotFoundException) {}
        }
    }

    @Deprecated("The older way is shorter, and still works")
    override fun onBackPressed() {
        web.evaluateJavascript("(() => { const open = document.body.classList.contains('menu-open') && innerWidth < 1060, b = open ? document.getElementById('menu-shade') : document.querySelector('.st-key-back button'); if (b) b.click(); return !!b })()") { if (it != "true") moveTaskToBack(true) }
    }

    private fun outside(address: String) {
        val uri = Uri.parse(address)
        if (uri.scheme == "alarm") return setAlarm(address)
        if (uri.scheme !in listOf("https", "tel", "mailto")) return
        try { startActivity(Intent(if (uri.scheme == "tel") Intent.ACTION_DIAL else Intent.ACTION_VIEW, uri)) } catch (_: ActivityNotFoundException) {}
    }

    /** Opens the phone's own clock with the alarm filled in, from "alarm:07:45?Get%20up". They still save it themselves. */
    private fun setAlarm(address: String) {
        val time = Regex("alarm:(\\d{2}):(\\d{2})\\?(.*)").matchEntire(address)?.groupValues ?: return
        val alarm = Intent(AlarmClock.ACTION_SET_ALARM).putExtra(AlarmClock.EXTRA_HOUR, time[1].toInt())
            .putExtra(AlarmClock.EXTRA_MINUTES, time[2].toInt()).putExtra(AlarmClock.EXTRA_MESSAGE, Uri.decode(time[3]))
        try { startActivity(alarm) } catch (_: ActivityNotFoundException) {}
    }

    private companion object { var lastCrash = 0L }

    /** What the page can ask the phone to do. page.html calls these as window.Phone. */
    inner class Bridge {
        @JavascriptInterface fun go(address: String) = runOnUiThread { outside(address) }

        @JavascriptInterface fun share(text: String) = runOnUiThread {
            startActivity(Intent.createChooser(Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text), null))
        }

        /** Shows the phone's own print window, where they can save the page as a PDF. */
        @JavascriptInterface fun print(name: String) = runOnUiThread {
            val printer = getSystemService(PRINT_SERVICE) as PrintManager
            try { printer.print(name, web.createPrintDocumentAdapter(name), PrintAttributes.Builder().setMediaSize(PrintAttributes.MediaSize.ISO_A4).build()) }
            catch (problem: RuntimeException) { Log.e("Unstuck", "This phone can't print", problem) }
        }

        /** Opens a file, such as the calendar file, in another app. */
        @JavascriptInterface fun open(name: String, type: String, data: String) = runOnUiThread {
            val file = File(File(cacheDir, "shared").apply { mkdirs() }, File(name).name)
            file.writeBytes(Base64.decode(data, Base64.DEFAULT))
            val uri = FileProvider.getUriForFile(this@MainActivity, "app.unstuck.files", file)
            try { startActivity(Intent(Intent.ACTION_VIEW).setDataAndType(uri, type).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION)) } catch (_: ActivityNotFoundException) {}
        }

        /** Asks for SMS, notifications and WhatsApp notifications. Returns true if SMS is allowed already. */
        @JavascriptInterface fun ask(): Boolean {
            val wanted = mutableListOf(Manifest.permission.READ_SMS)
            if (Build.VERSION.SDK_INT >= 33) wanted += Manifest.permission.POST_NOTIFICATIONS
            val missing = wanted.filter { checkSelfPermission(it) != PackageManager.PERMISSION_GRANTED }
            if (missing.isEmpty() && Listener.allowed(this@MainActivity)) return true
            runOnUiThread { requestPermissions(wanted.toTypedArray(), 3) }
            return missing.none { it == Manifest.permission.READ_SMS }
        }
    }
}
