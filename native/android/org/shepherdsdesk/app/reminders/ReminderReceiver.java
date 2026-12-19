package org.shepherdsdesk.app.reminders;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

import org.json.JSONObject;

import java.util.Calendar;

/** Receives alarm triggers and notification actions (Snooze, Mark done). */
public class ReminderReceiver extends BroadcastReceiver {

    @Override
    public void onReceive(Context context, Intent intent) {
        if (intent == null || intent.getAction() == null) {
            return;
        }
        int id = intent.getIntExtra(ReminderNotifications.EXTRA_ID, -1);
        if (id < 0) {
            return;
        }
        Context app = context.getApplicationContext();
        JSONObject record = ReminderStore.getReminder(app, id);
        if (record == null) {
            return;
        }
        long now = System.currentTimeMillis();
        String action = intent.getAction();
        try {
            if (ReminderNotifications.ACTION_TRIGGER.equals(action)) {
                handleTrigger(app, record, intent, now);
            } else if (ReminderNotifications.ACTION_SNOOZE.equals(action)) {
                handleSnooze(app, record, intent, now);
            } else if (ReminderNotifications.ACTION_DONE.equals(action)) {
                handleDone(app, record, now);
            }
        } catch (Exception ignored) {
            // A malformed record must never crash the receiver.
        }
    }

    private void handleTrigger(Context context, JSONObject record, Intent intent, long now) throws Exception {
        if (!record.optBoolean("active", false)) {
            return;
        }
        int id = record.optInt("id");
        long dueAt = record.optLong("dueAt", 0L);
        long triggerDue = intent.getLongExtra(ReminderNotifications.EXTRA_TRIGGER_DUE, dueAt);
        if (triggerDue > 0L && Math.abs(triggerDue - dueAt) > 1500L) {
            return; // An old alarm that has already been replaced.
        }
        record.put("lastOccurrence", dueAt);
        record.put("lastFiredAt", now);
        String repeat = record.optString("repeat", "none");
        long nextDue = 0L;
        if (!"none".equals(repeat)) {
            nextDue = nextOccurrence(repeat, dueAt, now);
            record.put("dueAt", nextDue);
            record.put("active", true);
        } else {
            record.put("active", false);
        }
        ReminderStore.saveReminder(context, record);
        if (nextDue > 0L) {
            ReminderBridge.scheduleAlarm(context, record);
        }

        JSONObject event = new JSONObject();
        event.put("id", id);
        event.put("type", "fired");
        event.put("at", now);
        event.put("dueAt", dueAt);
        event.put("nextDue", nextDue);
        ReminderStore.recordEvent(context, event);

        ReminderNotifications.show(context, record, dueAt);
    }

    private void handleSnooze(Context context, JSONObject record, Intent intent, long now) throws Exception {
        int id = record.optInt("id");
        int minutes = Math.max(1, intent.getIntExtra(ReminderNotifications.EXTRA_SNOOZE_MINUTES, 15));
        long until = now + minutes * 60000L;
        ReminderNotifications.cancel(context, id);
        record.put("dueAt", until);
        record.put("active", true);
        ReminderStore.saveReminder(context, record);
        ReminderBridge.scheduleAlarm(context, record);

        JSONObject event = new JSONObject();
        event.put("id", id);
        event.put("type", "snoozed");
        event.put("at", now);
        event.put("until", until);
        ReminderStore.recordEvent(context, event);
    }

    private void handleDone(Context context, JSONObject record, long now) throws Exception {
        int id = record.optInt("id");
        long occurrence = record.optLong("lastOccurrence", record.optLong("dueAt", now));
        boolean repeating = !"none".equals(record.optString("repeat", "none"));
        ReminderNotifications.cancel(context, id);
        if (!repeating) {
            record.put("active", false);
            ReminderStore.saveReminder(context, record);
        } else if (record.optBoolean("active", false)) {
            // The next repeating alarm was already scheduled at trigger time.
            ReminderBridge.scheduleAlarm(context, record);
        }

        JSONObject event = new JSONObject();
        event.put("id", id);
        event.put("type", "completed");
        event.put("at", now);
        event.put("dueAt", occurrence);
        ReminderStore.recordEvent(context, event);
    }

    static long nextOccurrence(String repeat, long fromMillis, long afterMillis) {
        Calendar calendar = Calendar.getInstance();
        calendar.setTimeInMillis(fromMillis);
        for (int guard = 0; guard < 10000; guard++) {
            if ("daily".equals(repeat)) {
                calendar.add(Calendar.DAY_OF_YEAR, 1);
            } else if ("weekly".equals(repeat)) {
                calendar.add(Calendar.WEEK_OF_YEAR, 1);
            } else if ("biweekly".equals(repeat)) {
                calendar.add(Calendar.WEEK_OF_YEAR, 2);
            } else if ("monthly".equals(repeat)) {
                calendar.add(Calendar.MONTH, 1);
            } else {
                return fromMillis;
            }
            if (calendar.getTimeInMillis() > afterMillis) {
                return calendar.getTimeInMillis();
            }
        }
        return fromMillis;
    }
}
