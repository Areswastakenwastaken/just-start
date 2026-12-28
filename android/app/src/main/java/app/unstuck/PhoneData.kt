package app.unstuck

import android.Manifest
import android.app.AlarmManager
import android.app.Notification
import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.ComponentName
import android.content.Context
import android.content.Intent
import android.content.pm.PackageManager
import android.os.Build
import android.provider.Settings
import android.provider.Telephony
import android.service.notification.NotificationListenerService
import android.service.notification.StatusBarNotification
import org.json.JSONArray
import org.json.JSONObject

/** SMS, WhatsApp notifications and reminders. Nothing here sends anything or leaves the phone by itself. */
object PhoneData {
    const val DAY = 86_400_000L
    fun saved(context: Context) = context.getSharedPreferences("unstuck", Context.MODE_PRIVATE)!!

    @JvmStatic fun messages(context: Context, days: Int, most: Int): String {
        val since = System.currentTimeMillis() - days * DAY
        val all = JSONArray()
        if (context.checkSelfPermission(Manifest.permission.READ_SMS) == PackageManager.PERMISSION_GRANTED) {
            context.contentResolver.query(Telephony.Sms.Inbox.CONTENT_URI, arrayOf("address", "body", "date"), "date > ?", arrayOf(since.toString()), "date DESC")?.use {
                while (it.moveToNext() && all.length() < most) all.put(one(it.getString(0) ?: "Someone", it.getString(1) ?: "", it.getLong(2), "SMS"))
            }
        }
        val chats = JSONArray(saved(context).getString("chats", "[]"))
        for (i in 0 until chats.length()) if (chats.getJSONObject(i).getLong("when") > since) all.put(chats.getJSONObject(i))
        return all.toString()
    }

    fun one(who: String, text: String, time: Long, where: String): JSONObject = JSONObject().put("who", who).put("text", text.take(1500)).put("when", time).put("where", where)

    @JvmStatic fun remind(context: Context, events: String) {
        val alarms = context.getSystemService(AlarmManager::class.java)
        val old = JSONArray(saved(context).getString("reminders", "[]"))
        for (i in 0 until old.length()) alarms.cancel(alarm(context, i, ""))
        saved(context).edit().putString("reminders", events).apply()
        val list = JSONArray(events)
        for (i in 0 until list.length()) {
            val time = list.getJSONArray(i).getLong(0)
            if (time < System.currentTimeMillis()) continue
            val intent = alarm(context, i, list.getJSONArray(i).getString(1))
            // Without the exact permission the phone may be a few minutes late
            if (Build.VERSION.SDK_INT < 31 || alarms.canScheduleExactAlarms()) alarms.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, time, intent)
            else alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, time, intent)
        }
    }

    private fun alarm(context: Context, number: Int, title: String) = PendingIntent.getBroadcast(context, number,
        Intent(context, Reminder::class.java).putExtra("title", title).putExtra("number", number), PendingIntent.FLAG_UPDATE_CURRENT or PendingIntent.FLAG_IMMUTABLE)
}

/** Shows a reminder when its time has come. */
class Reminder : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        val manager = context.getSystemService(NotificationManager::class.java)
        manager.createNotificationChannel(NotificationChannel("day", "Your day", NotificationManager.IMPORTANCE_HIGH))
        val open = PendingIntent.getActivity(context, 0, Intent(context, MainActivity::class.java), PendingIntent.FLAG_IMMUTABLE)
        manager.notify(intent.getIntExtra("number", 0), Notification.Builder(context, "day").setSmallIcon(android.R.drawable.ic_popup_reminder)
            .setContentTitle(intent.getStringExtra("title")).setContentText("It's time. Tap to open it.").setContentIntent(open).setAutoCancel(true).build())
    }
}

/** A phone forgets its alarms when it restarts, so set them again. */
class AfterRestart : BroadcastReceiver() {
    override fun onReceive(context: Context, intent: Intent) {
        if (intent.action == Intent.ACTION_BOOT_COMPLETED) PhoneData.remind(context, PhoneData.saved(context).getString("reminders", "[]")!!)
    }
}

/** Remembers WhatsApp messages from their notifications, for three days, on this phone only. The user has to
 *  switch this on in the phone's settings. It can't see older messages or chats that are muted. */
class Listener : NotificationListenerService() {
    override fun onNotificationPosted(posted: StatusBarNotification) {
        if (posted.packageName !in listOf("com.whatsapp", "com.whatsapp.w4b") || posted.notification.flags and Notification.FLAG_GROUP_SUMMARY != 0) return
        val extras = posted.notification.extras
        val who = extras.getCharSequence(Notification.EXTRA_TITLE)?.toString() ?: return
        val text = extras.getCharSequence(Notification.EXTRA_TEXT)?.toString() ?: return
        val old = JSONArray(PhoneData.saved(this).getString("chats", "[]"))
        val since = System.currentTimeMillis() - 3 * PhoneData.DAY
        val kept = (0 until old.length()).map { old.getJSONObject(it) }.filter { it.getLong("when") > since }.takeLast(150)
        if (kept.any { it.getString("text") == text && it.getString("who") == who }) return
        PhoneData.saved(this).edit().putString("chats", JSONArray(kept + PhoneData.one(who, text, posted.postTime, "WhatsApp")).toString()).apply()
    }

    companion object {
        fun allowed(context: Context) = Settings.Secure.getString(context.contentResolver, "enabled_notification_listeners")
            ?.split(":")?.any { ComponentName.unflattenFromString(it)?.packageName == context.packageName } == true
    }
}
