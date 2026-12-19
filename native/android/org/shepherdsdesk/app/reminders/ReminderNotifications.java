package org.shepherdsdesk.app.reminders;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.graphics.Color;
import android.os.Build;

import org.json.JSONObject;

/** Builds the reminder notification and its Snooze / Done actions. */
final class ReminderNotifications {
    static final String CHANNEL_ID = "shepherds_desk_reminders";
    static final String ACTION_TRIGGER = "org.shepherdsdesk.app.reminders.ACTION_TRIGGER";
    static final String ACTION_SNOOZE = "org.shepherdsdesk.app.reminders.ACTION_SNOOZE";
    static final String ACTION_DONE = "org.shepherdsdesk.app.reminders.ACTION_DONE";
    static final String EXTRA_ID = "reminder_id";
    static final String EXTRA_TRIGGER_DUE = "trigger_due";
    static final String EXTRA_SNOOZE_MINUTES = "snooze_minutes";

    private ReminderNotifications() {
    }

    static void ensureChannel(Context context) {
        if (Build.VERSION.SDK_INT < 26) {
            return;
        }
        NotificationManager manager = context.getSystemService(NotificationManager.class);
        if (manager == null || manager.getNotificationChannel(CHANNEL_ID) != null) {
            return;
        }
        NotificationChannel channel = new NotificationChannel(
                CHANNEL_ID, "Ministry reminders", NotificationManager.IMPORTANCE_HIGH);
        channel.setDescription("Visits, check-ups, services, follow-ups, and other reminders");
        channel.enableVibration(true);
        channel.enableLights(true);
        channel.setLightColor(Color.parseColor("#D79A46"));
        channel.setShowBadge(true);
        channel.setLockscreenVisibility(Notification.VISIBILITY_PRIVATE);
        manager.createNotificationChannel(channel);
    }

    private static int pendingFlags() {
        int flags = PendingIntent.FLAG_UPDATE_CURRENT;
        if (Build.VERSION.SDK_INT >= 23) {
            flags |= PendingIntent.FLAG_IMMUTABLE;
        }
        return flags;
    }

    private static PendingIntent broadcast(Context context, String action, int id, int minutes) {
        Intent intent = new Intent(context, ReminderReceiver.class);
        intent.setAction(action);
        intent.putExtra(EXTRA_ID, id);
        if (minutes > 0) {
            intent.putExtra(EXTRA_SNOOZE_MINUTES, minutes);
        }
        int requestCode = (action + ":" + id).hashCode();
        return PendingIntent.getBroadcast(context, requestCode, intent, pendingFlags());
    }

    @SuppressWarnings("deprecation")
    static void show(Context context, JSONObject reminder, long occurrence) {
        int id = reminder.optInt("id", -1);
        if (id < 0) {
            return;
        }
        ensureChannel(context);
        String title = reminder.optString("title", "Reminder");
        String body = reminder.optString("body", "Tap to open Shepherd's Desk.");

        Intent open = context.getPackageManager().getLaunchIntentForPackage(context.getPackageName());
        if (open == null) {
            return;
        }
        open.setFlags(Intent.FLAG_ACTIVITY_SINGLE_TOP | Intent.FLAG_ACTIVITY_CLEAR_TOP);
        PendingIntent openIntent = PendingIntent.getActivity(
                context, id, open, PendingIntent.FLAG_UPDATE_CURRENT | (Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0));

        Notification.Builder builder;
        if (Build.VERSION.SDK_INT >= 26) {
            builder = new Notification.Builder(context, CHANNEL_ID);
        } else {
            builder = new Notification.Builder(context);
        }
        builder.setSmallIcon(android.R.drawable.ic_popup_reminder)
                .setContentTitle(title)
                .setContentText(body)
                .setStyle(new Notification.BigTextStyle().bigText(body))
                .setColor(Color.parseColor("#1F4B43"))
                .setWhen(occurrence > 0 ? occurrence : System.currentTimeMillis())
                .setShowWhen(true)
                .setAutoCancel(true)
                .setContentIntent(openIntent)
                .setPriority(Notification.PRIORITY_HIGH)
                .setCategory(Notification.CATEGORY_REMINDER)
                .setVisibility(Notification.VISIBILITY_PRIVATE)
                .addAction(android.R.drawable.ic_lock_idle_alarm, "Snooze 15 min",
                        broadcast(context, ACTION_SNOOZE, id, 15))
                .addAction(android.R.drawable.ic_lock_idle_alarm, "Snooze 1 hour",
                        broadcast(context, ACTION_SNOOZE, id, 60))
                .addAction(android.R.drawable.ic_menu_save, "Mark done",
                        broadcast(context, ACTION_DONE, id, 0));

        NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (manager == null) {
            return;
        }
        try {
            manager.notify(id, builder.build());
        } catch (SecurityException ignored) {
            // Notification permission was not granted. The alarm still updates app state.
        }
    }

    static void cancel(Context context, int id) {
        NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        if (manager != null) {
            manager.cancel(id);
        }
    }
}
