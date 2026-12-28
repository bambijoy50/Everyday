package com.everyday.habits;

import java.time.LocalDate;
import java.util.List;
import java.util.Set;

/** The daily streak and its freezes, worked out the same way as daily() in index.html. */
final class DailyStreak {
    static final int MAX_FREEZES = 2;

    static final class Habit {
        final Set<LocalDate> done;
        final Set<Integer> days;
        final LocalDate start;
        final LocalDate gone; // null unless deleted

        Habit(Set<LocalDate> done, Set<Integer> days, LocalDate created, LocalDate gone) {
            this.done = done;
            this.days = days;
            this.gone = gone;
            LocalDate first = created;
            for (LocalDate d : done) if (d.isBefore(first)) first = d;
            this.start = first;
        }

        boolean planned(LocalDate d) {
            return !d.isBefore(start) && (gone == null || d.isBefore(gone))
                    && days.contains(d.getDayOfWeek().getValue() % 7);
        }
    }

    final int count;
    final int freezes;
    final String mood;

    DailyStreak(List<Habit> habits, LocalDate today, int hour) {
        LocalDate from = null;
        for (Habit h : habits) for (LocalDate d : h.done) if (from == null || d.isBefore(from)) from = d;
        int current = 0;
        int left = 0;
        boolean iced = false;
        for (LocalDate d = from; d != null && !d.isAfter(today); d = d.plusDays(1)) {
            if (anyDone(habits, d)) {
                current++;
                iced = false;
                if (current % 7 == 0) left = Math.min(MAX_FREEZES, left + 1);
            } else if (!d.equals(today) && anyPlanned(habits, d)) {
                if (left > 0) {
                    left--;
                    iced = true;
                } else {
                    current = 0;
                    iced = false;
                }
            }
        }
        count = current;
        freezes = left;
        mood = anyDone(habits, today) ? "done"
                : current == 0 ? "zero"
                : hour >= 18 && anyPlanned(habits, today) ? "late"
                : iced ? "frozen" : "wait";
    }

    private static boolean anyDone(List<Habit> habits, LocalDate d) {
        for (Habit h : habits) if (h.done.contains(d)) return true;
        return false;
    }

    private static boolean anyPlanned(List<Habit> habits, LocalDate d) {
        for (Habit h : habits) if (h.planned(d)) return true;
        return false;
    }
}
