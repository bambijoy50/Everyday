# Everyday, a habit tracker for Android

Yes/no habits with streaks, badges, a calendar, statistics and daily reminders. Works offline on Android 9 and later. Habits stay on the phone.

## Get an APK

- **Android Studio:** open this folder, wait for the sync, then choose Build > Build APK(s). The file is `app/build/outputs/apk/debug/app-debug.apk`.
- **GitHub:** push this folder to a private repository. The "Build APK" action runs and attaches the APK to its run page.
- **Command line, with the Android SDK installed:** `./gradlew assembleDebug`

Copy the APK to the phone, open it, and allow installs from that source when Android asks.

## Where things are

- `app/src/main/assets/index.html`: every screen, plus the streak, badge and statistics logic
- `Reminders.java`, `ReminderReceiver.java`: scheduling and showing reminders
- `HabitStore.java`: saved data
- `MainActivity.java`: connects the screens to Android

## The app icon

Android can't draw a live number on an app icon. `tools/make_icons.py` makes one icon for each number from 1 to 99 (then 99+) in four moods, and `AppIcon.java` switches between them when you leave the app, after "Mark done", at midnight and at 6 pm. The streak and freeze rules are in both `index.html` (`daily`) and `DailyStreak.java`; change them together.

## The widget

`StreakWidget.java` draws the home screen widget: the face and number, plus a message and freezes when it is wide enough. It shows exact numbers up to 999. The digits use a cut-down copy of Poppins Bold (SIL Open Font License, `licenses/Poppins-OFL.txt`).

## Good to know

- Reminders use exact alarms. Some phone makers still delay them unless the app is exempted from battery optimisation.
- Google Play limits the `USE_EXACT_ALARM` permission to alarm and calendar apps, so remove it before publishing there.
- `app/personal.keystore` is a shared test key so updates install over older builds. Before publishing on Google Play, sign with your own private key and raise `targetSdk` to the level Play then requires.
