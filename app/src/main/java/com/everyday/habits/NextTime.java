package com.everyday.habits;

import java.time.LocalTime;
import java.time.ZonedDateTime;
import java.util.Set;

/** Works out when a reminder should next go off. Days are 0 = Sunday to 6 = Saturday. */
final class NextTime {
    private NextTime() {}

    static ZonedDateTime after(ZonedDateTime now, Set<Integer> days, LocalTime time) {
        for (int i = 0; i <= 7; i++) {
            ZonedDateTime at = now.toLocalDate().plusDays(i).atTime(time).atZone(now.getZone());
            if (at.isAfter(now) && days.contains(at.getDayOfWeek().getValue() % 7)) return at;
        }
        return null;
    }
}
