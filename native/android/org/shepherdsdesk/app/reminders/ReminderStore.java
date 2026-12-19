package org.shepherdsdesk.app.reminders;

import android.content.Context;
import android.content.SharedPreferences;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;

/** Tiny persistent store shared by the Python app and the alarm receiver. */
final class ReminderStore {
    private static final String PREFS = "shepherds_desk_reminders";
    private static final String EVENTS = "events";
    private static final String REMINDER_PREFIX = "reminder_";
    private static final int MAX_EVENTS = 300;

    private ReminderStore() {
    }

    private static SharedPreferences prefs(Context context) {
        return context.getApplicationContext().getSharedPreferences(PREFS, Context.MODE_PRIVATE);
    }

    static synchronized void saveReminder(Context context, JSONObject reminder) {
        try {
            prefs(context).edit().putString(REMINDER_PREFIX + reminder.optInt("id"), reminder.toString()).commit();
        } catch (Exception ignored) {
        }
    }

    static synchronized JSONObject getReminder(Context context, int id) {
        String raw = prefs(context).getString(REMINDER_PREFIX + id, null);
        if (raw == null) {
            return null;
        }
        try {
            return new JSONObject(raw);
        } catch (Exception e) {
            return null;
        }
    }

    static synchronized void removeReminder(Context context, int id) {
        prefs(context).edit().remove(REMINDER_PREFIX + id).commit();
    }

    static synchronized List<Integer> reminderIds(Context context) {
        List<Integer> ids = new ArrayList<Integer>();
        Map<String, ?> all = prefs(context).getAll();
        for (String key : all.keySet()) {
            if (key.startsWith(REMINDER_PREFIX)) {
                try {
                    ids.add(Integer.parseInt(key.substring(REMINDER_PREFIX.length())));
                } catch (NumberFormatException ignored) {
                }
            }
        }
        return ids;
    }

    static synchronized void recordEvent(Context context, JSONObject event) {
        JSONArray events;
        try {
            String raw = prefs(context).getString(EVENTS, "[]");
            events = new JSONArray(raw);
        } catch (Exception e) {
            events = new JSONArray();
        }
        events.put(event);
        while (events.length() > MAX_EVENTS) {
            events.remove(0);
        }
        prefs(context).edit().putString(EVENTS, events.toString()).commit();
    }

    static synchronized String getEventsJson(Context context) {
        return prefs(context).getString(EVENTS, "[]");
    }

    static synchronized void clearEvents(Context context) {
        prefs(context).edit().remove(EVENTS).commit();
    }
}
