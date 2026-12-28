package com.everyday.habits;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import java.time.LocalTime;
import java.time.ZonedDateTime;
import java.time.format.DateTimeParseException;
import java.util.HashSet;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONObject;

/** Keeps one pending alarm per habit that has a reminder time. */
final class Reminders {
    static final String REMIND = "com.everyday.habits.REMIND";
    static final String DONE = "com.everyday.habits.DONE";

    private Reminders() {}

    static void scheduleAll(Context c) {
        JSONArray all = HabitStore.habits(c);
        for (int i = 0; i < all.length(); i++) {
            JSONObject h = all.optJSONObject(i);
            if (h != null) schedule(c, h);
        }
    }

    static void schedule(Context c, JSONObject habit) {
        AlarmManager alarms = c.getSystemService(AlarmManager.class);
        PendingIntent alarm = intent(c, REMIND, habit.optString("id"), "");
        ZonedDateTime next = next(habit, ZonedDateTime.now());
        if (next == null) {
            alarms.cancel(alarm);
        } else {
            long at = next.toInstant().toEpochMilli();
            // Inexact alarms can be up to an hour late, so they are only the fallback.
            if (Build.VERSION.SDK_INT < 31 || alarms.canScheduleExactAlarms()) {
                alarms.setExactAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, alarm);
            } else {
                alarms.setAndAllowWhileIdle(AlarmManager.RTC_WAKEUP, at, alarm);
            }
        }
    }

    static ZonedDateTime next(JSONObject habit, ZonedDateTime now) {
        try {
            return NextTime.after(now, days(habit), LocalTime.parse(habit.optString("time")));
        } catch (DateTimeParseException e) {
            return null; // No reminder set.
        }
    }

    static Set<Integer> days(JSONObject habit) {
        Set<Integer> days = new HashSet<>();
        JSONArray a = habit.optJSONArray("days");
        for (int i = 0; a != null && i < a.length(); i++) days.add(a.optInt(i));
        return days;
    }

    static PendingIntent intent(Context c, String action, String id, String date) {
        Intent i = new Intent(c, ReminderReceiver.class)
                .setAction(action)
                .setData(Uri.fromParts("habit", id, null))
                .putExtra("date", date);
        return PendingIntent.getBroadcast(c, 0, i, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
    }
}
