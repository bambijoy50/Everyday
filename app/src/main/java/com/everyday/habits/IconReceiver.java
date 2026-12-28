package com.everyday.habits;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;

/** Refreshes the launcher icon when the time of day changes the streak's mood. */
public class IconReceiver extends BroadcastReceiver {
    @Override
    public void onReceive(Context c, Intent intent) {
        AppIcon.update(c);
    }
}
