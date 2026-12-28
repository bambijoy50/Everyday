package com.everyday.habits;

import android.app.AlarmManager;
import android.app.PendingIntent;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import java.time.DateTimeException;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONObject;

/** Shows the streak on the home screen widget, and on the launcher icon by switching between the ready-made icons in the manifest. */
final class AppIcon {
    private static final int LARGEST = 100; // The "99+" icon.
    static volatile boolean appVisible;
    private static volatile long holdUntil;

    private AppIcon() {}

    static synchronized void update(Context c) {
        scheduleNextCheck(c);
        DailyStreak s = streak(c);
        StreakWidget.show(c, s); // Unlike the icon, a widget can change while the app is open.
        if (appVisible) return;
        long wait = holdUntil - SystemClock.elapsedRealtime();
        if (wait > 0) {
            Context app = c.getApplicationContext();
            new Handler(Looper.getMainLooper()).postDelayed(() -> update(app), wait);
            return;
        }
        // Class names use the code's package, which stays the same in every build type.
        String want = "com.everyday.habits.Icon_" + s.mood + "_" + Math.min(s.count, LARGEST);

        PackageManager pm = c.getPackageManager();
        Intent launcher = new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER)
                .setPackage(c.getPackageName());
        List<ResolveInfo> shown = pm.queryIntentActivities(launcher, 0);
        boolean already = false;
        for (ResolveInfo r : shown) already |= r.activityInfo.name.equals(want);
        // Turn the new icon on before the old one goes, so the app never vanishes from the launcher.
        if (!already) set(c, pm, want, PackageManager.COMPONENT_ENABLED_STATE_ENABLED);
        for (ResolveInfo r : shown) {
            if (!r.activityInfo.name.equals(want)) {
                set(c, pm, r.activityInfo.name, PackageManager.COMPONENT_ENABLED_STATE_DISABLED);
            }
        }
    }

    /** Some launchers drop a widget they are still placing if the app's icon changes at that moment. */
    static void holdWhileAddingWidget() {
        holdUntil = SystemClock.elapsedRealtime() + 30_000;
    }

    static DailyStreak streak(Context c) {
        return new DailyStreak(habits(c), LocalDate.now(), LocalDateTime.now().getHour());
    }

    private static void set(Context c, PackageManager pm, String name, int state) {
        pm.setComponentEnabledSetting(new ComponentName(c.getPackageName(), name), state, PackageManager.DONT_KILL_APP);
    }

    /** The mood can change by itself at 6 pm and at midnight. */
    private static void scheduleNextCheck(Context c) {
        LocalDateTime now = LocalDateTime.now();
        LocalDateTime next = now.getHour() < 18
                ? now.toLocalDate().atTime(18, 0, 5) : now.toLocalDate().plusDays(1).atTime(0, 0, 5);
        PendingIntent check = PendingIntent.getBroadcast(
                c, 0, new Intent(c, IconReceiver.class), PendingIntent.FLAG_IMMUTABLE);
        c.getSystemService(AlarmManager.class).setWindow(AlarmManager.RTC,
                next.atZone(ZoneId.systemDefault()).toInstant().toEpochMilli(), 10 * 60 * 1000, check);
    }

    private static List<DailyStreak.Habit> habits(Context c) {
        List<DailyStreak.Habit> out = new ArrayList<>();
        JSONArray all = HabitStore.habits(c);
        for (int i = 0; i < all.length(); i++) {
            JSONObject h = all.optJSONObject(i);
            if (h == null) continue;
            Set<LocalDate> done = new HashSet<>();
            JSONObject d = h.optJSONObject("done");
            for (Iterator<String> k = d == null ? null : d.keys(); k != null && k.hasNext(); ) {
                LocalDate day = date(k.next());
                if (day != null) done.add(day);
            }
            LocalDate created = date(h.optString("created"));
            out.add(new DailyStreak.Habit(done, Reminders.days(h),
                    created == null ? LocalDate.now() : created, date(h.optString("gone"))));
        }
        return out;
    }

    private static LocalDate date(String s) {
        try {
            return LocalDate.parse(s);
        } catch (DateTimeException e) {
            return null;
        }
    }
}
