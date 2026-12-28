package com.everyday.habits;

import android.app.PendingIntent;
import android.appwidget.AppWidgetManager;
import android.appwidget.AppWidgetProvider;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.os.Bundle;
import android.view.View;
import android.widget.RemoteViews;

/** The home screen widget: the streak's face and number, with a message when there is room. */
public class StreakWidget extends AppWidgetProvider {
    private static final int LARGEST = 999;

    @Override
    public void onUpdate(Context c, AppWidgetManager widgets, int[] ids) {
        AppIcon.update(c);
    }

    @Override
    public void onAppWidgetOptionsChanged(Context c, AppWidgetManager widgets, int id, Bundle size) {
        widgets.updateAppWidget(id, draw(c, AppIcon.streak(c), size));
    }

    static void show(Context c, DailyStreak s) {
        AppWidgetManager widgets = c.getSystemService(AppWidgetManager.class);
        if (widgets == null) return; // Some devices have no widgets.
        for (int id : widgets.getAppWidgetIds(new ComponentName(c, StreakWidget.class))) {
            widgets.updateAppWidget(id, draw(c, s, widgets.getAppWidgetOptions(id)));
        }
    }

    private static RemoteViews draw(Context c, DailyStreak s, Bundle size) {
        // In portrait a widget is as wide as its minimum width and as tall as its maximum height.
        boolean wide = size.getInt(AppWidgetManager.OPTION_APPWIDGET_MIN_WIDTH) >= 200;
        boolean tall = size.getInt(AppWidgetManager.OPTION_APPWIDGET_MAX_HEIGHT) >= 100;
        String days = s.count == 1 ? "day in a row" : "days in a row";

        RemoteViews v = new RemoteViews(c.getPackageName(), wide ? R.layout.widget_wide : R.layout.widget_small);
        v.setInt(android.R.id.background, "setBackgroundResource", background(s.mood));
        v.setImageViewResource(R.id.face, face(s.mood));
        v.setTextViewText(R.id.number, s.count > LARGEST ? LARGEST + "+" : String.valueOf(s.count));
        v.setContentDescription(android.R.id.background, s.count + " " + days + ". " + message(s.mood));
        if (wide) {
            v.setTextViewText(R.id.title, days);
            v.setTextViewText(R.id.message, message(s.mood));
            v.setTextViewText(R.id.freezes, s.freezes == 0 ? "No freezes ready"
                    : s.freezes == 1 ? "1 freeze ready" : s.freezes + " freezes ready");
            v.setViewVisibility(R.id.freezes, tall ? View.VISIBLE : View.GONE);
        }
        v.setOnClickPendingIntent(android.R.id.background, PendingIntent.getActivity(
                c, 0, new Intent(c, MainActivity.class), PendingIntent.FLAG_IMMUTABLE));
        return v;
    }

    private static String message(String mood) {
        switch (mood) {
            case "done": return "Done for today";
            case "late": return "Tick one before midnight";
            case "frozen": return "A freeze saved your streak";
            case "zero": return "Tick one habit to start";
            default: return "Tick one habit today";
        }
    }

    private static int face(String mood) {
        switch (mood) {
            case "done": return R.drawable.widget_face_done;
            case "late": return R.drawable.widget_face_late;
            case "frozen": return R.drawable.widget_face_frozen;
            case "zero": return R.drawable.widget_face_zero;
            default: return R.drawable.widget_face_wait;
        }
    }

    private static int background(String mood) {
        switch (mood) {
            case "done": return R.drawable.widget_bg_done;
            case "late": return R.drawable.widget_bg_late;
            case "frozen": return R.drawable.widget_bg_frozen;
            case "zero": return R.drawable.widget_bg_zero;
            default: return R.drawable.widget_bg_wait;
        }
    }
}
