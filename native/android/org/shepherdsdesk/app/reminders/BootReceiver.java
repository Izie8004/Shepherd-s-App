package org.shepherdsdesk.app.reminders;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

import org.json.JSONObject;

import java.util.List;

/** Restores pending alarms after a phone restart or an app update. */
public class BootReceiver extends BroadcastReceiver {

    @Override
    public void onReceive(Context context, Intent intent) {
        if (context == null || intent == null || intent.getAction() == null) {
            return;
        }
        Context app = context.getApplicationContext();
        ReminderNotifications.ensureChannel(app);
        List<Integer> ids = ReminderStore.reminderIds(app);
        for (Integer id : ids) {
            try {
                JSONObject record = ReminderStore.getReminder(app, id);
                if (record != null && record.optBoolean("active", false) && record.optLong("dueAt", 0L) > 0L) {
                    ReminderBridge.scheduleAlarm(app, record);
                }
            } catch (Exception ignored) {
            }
        }
    }
}
