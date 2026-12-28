package com.everyday.habits;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Android drops alarms on restart, and clock changes make them wrong, so set them again. */
public class RescheduleReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent intent) {
        Reminders.scheduleAll(c);
        AppIcon.update(c);
    }
}
