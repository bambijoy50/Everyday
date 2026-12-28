package com.everyday.habits;

import android.Manifest;
import android.app.Activity;
import android.appwidget.AppWidgetManager;
import android.content.ComponentName;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Insets;
import android.os.Build;
import android.os.Bundle;
import android.view.WindowInsets;
import android.webkit.JavascriptInterface;
import android.webkit.WebResourceRequest;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

/** Hosts the app's screens (assets/index.html) and gives them storage, sharing and reminders. */
public class MainActivity extends Activity {
    private WebView web;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        FrameLayout root = new FrameLayout(this);
        web = new WebView(this);
        web.setBackgroundColor(getColor(R.color.bg));
        web.getSettings().setJavaScriptEnabled(true);
        web.addJavascriptInterface(new Bridge(), "Android");
        web.setWebViewClient(new WebViewClient() {
            @Override
            public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                return true; // The app never leaves its own page.
            }
        });
        root.addView(web);
        // Android 15 draws apps behind the system bars, so pad for the bars and the keyboard.
        if (Build.VERSION.SDK_INT >= 30) {
            getWindow().setDecorFitsSystemWindows(false);
            root.setOnApplyWindowInsetsListener((v, all) -> {
                Insets i = all.getInsets(WindowInsets.Type.systemBars()
                        | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                v.setPadding(i.left, i.top, i.right, i.bottom);
                return WindowInsets.CONSUMED;
            });
        }
        setContentView(root);
        web.loadUrl("file:///android_asset/index.html");
        Reminders.scheduleAll(this);
    }

    @Override
    protected void onStart() {
        super.onStart();
        AppIcon.appVisible = true;
    }

    /** Android can close an open app when its icon changes, so the icon waits until you leave. */
    @Override
    protected void onStop() {
        super.onStop();
        AppIcon.appVisible = false;
        AppIcon.update(this);
    }

    /** Picks up a "Mark done" tapped in the notification shade while the app was open behind it. */
    @Override
    public void onWindowFocusChanged(boolean focused) {
        super.onWindowFocusChanged(focused);
        if (focused) web.evaluateJavascript("window.reloadHabits && reloadHabits()", null);
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        web.evaluateJavascript("!!(window.onBack && onBack())", handled -> {
            if (!"true".equals(handled)) finish();
        });
    }

    @Override
    protected void onDestroy() {
        web.destroy();
        super.onDestroy();
    }

    /** Called from the page as window.Android, on a background thread. */
    private final class Bridge {
        @JavascriptInterface
        public String load() {
            return HabitStore.read(MainActivity.this);
        }

        @JavascriptInterface
        public void save(String json) {
            HabitStore.write(MainActivity.this, json);
            Reminders.scheduleAll(MainActivity.this);
            AppIcon.update(MainActivity.this);
        }

        /** Asks the launcher to add the widget. False if it can't, so the page can explain how instead. */
        @JavascriptInterface
        public boolean addWidget() {
            AppIcon.holdWhileAddingWidget();
            AppWidgetManager widgets = getSystemService(AppWidgetManager.class);
            return widgets != null && widgets.isRequestPinAppWidgetSupported() && widgets.requestPinAppWidget(
                    new ComponentName(MainActivity.this, StreakWidget.class), null, null);
        }

        @JavascriptInterface
        public void share(String text) {
            Intent send = new Intent(Intent.ACTION_SEND).setType("text/plain").putExtra(Intent.EXTRA_TEXT, text);
            runOnUiThread(() -> startActivity(Intent.createChooser(send, "Save backup")));
        }

        @JavascriptInterface
        public void askNotifications() {
            runOnUiThread(() -> {
                if (Build.VERSION.SDK_INT >= 33 && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS)
                        != PackageManager.PERMISSION_GRANTED) {
                    requestPermissions(new String[] {Manifest.permission.POST_NOTIFICATIONS}, 1);
                }
            });
        }
    }
}
