package org.shepherdsdesk.app.reminders;

import android.app.AlarmManager;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.provider.Settings;

import org.json.JSONObject;
import org.kivy.android.PythonActivity;

import java.util.List;

/**
 * Entry point for the Python app. Python keeps the database; this bridge copies
 * each active reminder to Android's AlarmManager so it fires without the app.
 */
public final class ReminderBridge {
    private static final String EXTRA_ID = ReminderNotifications.EXTRA_ID;

    private ReminderBridge() {
    }

    private static Context appContext() {
        try {
            if (PythonActivity.mActivity != null) {
                return PythonActivity.mActivity.getApplicationContext();
            }
        } catch (Exception ignored) {
        }
        return null;
    }

    private static int immutableFlag() {
        return Build.VERSION.SDK_INT >= 23 ? PendingIntent.FLAG_IMMUTABLE : 0;
    }

    static PendingIntent triggerIntent(Context context, JSONObject record) {
        int id = record.optInt("id", -1);
        long dueAt = record.optLong("dueAt", 0L);
        Intent intent = new Intent(context, ReminderReceiver.class);
        intent.setAction(ReminderNotifications.ACTION_TRIGGER);
        intent.putExtra(EXTRA_ID, id);
        intent.putExtra(ReminderNotifications.EXTRA_TRIGGER_DUE, dueAt);
        return PendingIntent.getBroadcast(
                context, id, intent, PendingIntent.FLAG_UPDATE_CURRENT | immutableFlag());
    }

    public static void scheduleAlarm(Context context, JSONObject record) {
        long dueAt = record.optLong("dueAt", 0L);
        if (dueAt <= 0L) {
            return;
        }
        AlarmManager manager = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        if (manager == null) {
            return;
        }
        PendingIntent pending = triggerIntent(context, record);
        boolean exact = Build.VERSION.SDK_INT < 31 || manager.canScheduleExactAlarms();
        if (Build.VERSION.SDK_INT >= 23) {
            if (exact) {
                try {
                    manager.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, dueAt, pending);
                } catch (SecurityException e) {
                    manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, dueAt, pending);
                }
            } else {
                manager.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, dueAt, pending);
            }
        } else {
            manager.set(AlarmManager.RTC_WAKEUP, dueAt, pending);
        }
    }

    // ---- API called from Python via PyJNIus --------------------------------

    public static void schedule(int id, String title, String body, long dueAtMillis, String repeat, boolean active) {
        Context context = appContext();
        if (context == null || id < 0 || dueAtMillis <= 0L) {
            return;
        }
        ReminderNotifications.ensureChannel(context);
        try {
            JSONObject existing = ReminderStore.getReminder(context, id);
            JSONObject record = existing != null ? existing : new JSONObject();
            record.put("id", id);
            record.put("title", title == null ? "Reminder" : title);
            record.put("body", body == null ? "" : body);
            record.put("dueAt", dueAtMillis);
            record.put("repeat", repeat == null || repeat.length() == 0 ? "none" : repeat);
            record.put("active", active);
            if (!record.has("lastOccurrence")) {
                record.put("lastOccurrence", 0L);
            }
            ReminderStore.saveReminder(context, record);
            if (active) {
                scheduleAlarm(context, record);
            }
        } catch (Exception ignored) {
        }
    }

    public static void cancel(int id) {
        Context context = appContext();
        if (context == null) {
            return;
        }
        JSONObject record = ReminderStore.getReminder(context, id);
        if (record != null) {
            PendingIntent pending = triggerIntent(context, record);
            AlarmManager manager = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
            if (manager != null) {
                manager.cancel(pending);
            }
            pending.cancel();
        }
        ReminderNotifications.cancel(context, id);
        ReminderStore.removeReminder(context, id);
    }

    public static void cancelAll() {
        Context context = appContext();
        if (context == null) {
            return;
        }
        List<Integer> ids = ReminderStore.reminderIds(context);
        for (Integer id : ids) {
            cancel(id);
        }
        ReminderNotifications.cancel(context, 0);
    }

    public static String getEventsJson() {
        Context context = appContext();
        if (context == null) {
            return "[]";
        }
        return ReminderStore.getEventsJson(context);
    }

    public static void clearEvents() {
        Context context = appContext();
        if (context != null) {
            ReminderStore.clearEvents(context);
        }
    }

    public static boolean canScheduleExactAlarms() {
        Context context = appContext();
        if (context == null) {
            return false;
        }
        if (Build.VERSION.SDK_INT < 31) {
            return true;
        }
        AlarmManager manager = (AlarmManager) context.getSystemService(Context.ALARM_SERVICE);
        return manager != null && manager.canScheduleExactAlarms();
    }

    public static boolean areNotificationsEnabled() {
        Context context = appContext();
        if (context == null) {
            return false;
        }
        NotificationManager manager = (NotificationManager) context.getSystemService(Context.NOTIFICATION_SERVICE);
        return manager != null && manager.areNotificationsEnabled();
    }

    public static void openNotificationSettings() {
        Context context = appContext();
        if (context == null) {
            return;
        }
        try {
            Intent intent = new Intent(Settings.ACTION_APP_NOTIFICATION_SETTINGS);
            intent.putExtra(Settings.EXTRA_APP_PACKAGE, context.getPackageName());
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            context.startActivity(intent);
        } catch (Exception e) {
            openAppDetails(context);
        }
    }

    public static void openExactAlarmSettings() {
        Context context = appContext();
        if (context == null) {
            return;
        }
        if (Build.VERSION.SDK_INT >= 31) {
            try {
                Intent intent = new Intent(Settings.ACTION_REQUEST_SCHEDULE_EXACT_ALARM);
                intent.setData(Uri.parse("package:" + context.getPackageName()));
                intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
                context.startActivity(intent);
                return;
            } catch (Exception ignored) {
            }
        }
        openAppDetails(context);
    }

    private static void openAppDetails(Context context) {
        try {
            Intent intent = new Intent(Settings.ACTION_APPLICATION_DETAILS_SETTINGS);
            intent.setData(Uri.parse("package:" + context.getPackageName()));
            intent.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            context.startActivity(intent);
        } catch (Exception ignored) {
        }
    }
}
