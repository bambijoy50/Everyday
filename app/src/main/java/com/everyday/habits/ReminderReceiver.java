package com.everyday.habits;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import java.time.LocalDate;
import org.json.JSONObject;

/** Shows a reminder when its alarm fires, and handles the "Mark done" button on it. */
public class ReminderReceiver extends BroadcastReceiver {
    private static final String CHANNEL = "reminders";

    @Override
    public void onReceive(Context c, Intent intent) {
        if (intent.getData() == null) return;
        String id = intent.getData().getSchemeSpecificPart();
        NotificationManager notes = c.getSystemService(NotificationManager.class);

        if (Reminders.DONE.equals(intent.getAction())) {
            HabitStore.markDone(c, id, intent.getStringExtra("date"));
            notes.cancel(id, 1);
            AppIcon.update(c);
            return;
        }

        JSONObject habit = HabitStore.find(c, id);
        if (habit == null || habit.optString("time").isEmpty()) return;
        Reminders.schedule(c, habit);

        LocalDate today = LocalDate.now();
        JSONObject done = habit.optJSONObject("done");
        boolean finished = done != null && done.has(today.toString());
        if (finished || !Reminders.days(habit).contains(today.getDayOfWeek().getValue() % 7)) return;

        notes.createNotificationChannel(
                new NotificationChannel(CHANNEL, "Habit reminders", NotificationManager.IMPORTANCE_HIGH));
        PendingIntent open = PendingIntent.getActivity(
                c, 0, new Intent(c, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        Notification n = new Notification.Builder(c, CHANNEL)
                .setSmallIcon(R.drawable.ic_check)
                .setContentTitle(habit.optString("name"))
                .setContentText("Time for today's check-in")
                .setContentIntent(open)
                .setAutoCancel(true)
                .addAction(new Notification.Action.Builder(
                        null, "Mark done", Reminders.intent(c, Reminders.DONE, id, today.toString())).build())
                .build();
        notes.notify(id, 1, n);
    }
}
