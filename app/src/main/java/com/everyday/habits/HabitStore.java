package com.everyday.habits;

import android.content.Context;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/** Habits are kept on the phone as one JSON text, in the same format as the in-app backup. */
final class HabitStore {
    private static final String EMPTY = "{\"v\":1,\"habits\":[]}";

    private HabitStore() {}

    static synchronized String read(Context c) {
        return c.getSharedPreferences("habits", Context.MODE_PRIVATE).getString("json", EMPTY);
    }

    static synchronized void write(Context c, String json) {
        c.getSharedPreferences("habits", Context.MODE_PRIVATE).edit().putString("json", json).commit();
    }

    static JSONArray habits(Context c) {
        try {
            return new JSONObject(read(c)).getJSONArray("habits");
        } catch (JSONException e) {
            return new JSONArray();
        }
    }

    static JSONObject find(Context c, String id) {
        JSONArray all = habits(c);
        for (int i = 0; i < all.length(); i++) {
            JSONObject h = all.optJSONObject(i);
            if (h != null && h.optString("id").equals(id)) return h;
        }
        return null;
    }

    static synchronized void markDone(Context c, String id, String date) {
        try {
            JSONObject root = new JSONObject(read(c));
            JSONArray all = root.getJSONArray("habits");
            for (int i = 0; i < all.length(); i++) {
                JSONObject h = all.getJSONObject(i);
                if (h.optString("id").equals(id)) h.getJSONObject("done").put(date, 1);
            }
            write(c, root.toString());
        } catch (JSONException e) {
            // Leave the saved habits untouched if they can't be read.
        }
    }
}
