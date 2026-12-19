# Shepherd's Desk

A private, offline Android app for pastors and church workers. It keeps the pastor's reminders, member records, visits, check-ups, attendance, and giving in one warm, phone-shaped workspace.

The app is written in Python with Kivy 2.3.1. It runs as a desktop preview on Windows or Linux and builds as an Android APK with Buildozer.

## What the app does

- **Dashboard** – greeting, date, today's reminders, overdue reminders, care follow-ups, and recent activity.
- **Members** – add or edit a member on the phone, including phone number, address, status (New Convert, Member, Visitor), notes, and next steps. Import members in bulk from an `.xlsx` workbook or an Access `.accdb` database. Each new convert added individually can get a 3-day follow-up reminder.
- **Member record** – three tabs: overview and quick actions, care history, and giving history.
- **Reminders** – one-off and repeating reminders (daily, weekly, every two weeks, monthly) with category, member link, notes, and due date and time. Reminders can be marked done or snoozed for 15 minutes, 1 hour, or a chosen time.
- **Records**
  - **Care** – log visitations, check-ups, and calls. You can add a follow-up reminder for 7, 14, or 30 days.
  - **Giving** – log tithes, offerings, and other gifts with fund, method, date, and note.
  - **Attendance** – record a service, mark present members, add the number of guests, and keep notes.
- **Settings** – pastor's name, church name, currency symbol, notification and exact-alarm status, sample data loader, data summary, and "Erase all data".
- **Privacy** – all records stay in a local SQLite database on the device. The app does not need an internet connection and has no analytics or third-party services.

## Run on a computer (desktop preview)

Requirements: Python 3.11 or newer, Kivy 2.3.1, Plyer 2.1.0, and access-parser 0.0.6.

```bash
python -m pip install "kivy==2.3.1" "plyer==2.1.0" "access-parser==0.0.6"
python main.py
```

On the **Members** tab, choose **Import** and select an `.xlsx` workbook or `.accdb` file. Excel imports read the first worksheet; Access imports ask which table to use. Column headers such as Full Name, Phone, Email, Address, Status, Joined Date, Birthday, and Notes are matched automatically. Rows without a name or with an invalid email are skipped, and duplicate email addresses or matching name-and-phone pairs are not imported again. Legacy `.xls` workbooks should be saved as `.xlsx` first. Imported entries do not automatically create follow-up reminders.

The desktop window is phone-shaped (390 × 740 by default). On Windows you can use `py -3.11` in place of `python`.

Optional environment variables for development:

| Variable | Purpose |
| --- | --- |
| `SHEPHERD_WINDOW_WIDTH`, `SHEPHERD_WINDOW_HEIGHT` | Set the desktop window size. |
| `SHEPHERD_DB` | Use a different SQLite database file. |
| `SHEPHERD_ALWAYS_ON_TOP=1` | Keep the desktop preview above other windows. |
| `SHEPHERD_NO_POLL=1` | Turn off desktop reminder polling (used by tests). |

On first start the app is empty. To try the app quickly, open **Settings → Data → Load sample data**. Use **Erase all data** to return to a clean state.

### Desktop reminder limitation

On a computer, reminders are checked while the app is open and a due reminder shows an in-app alert with Snooze and Done. **Reminders do not ring when the desktop app is closed.** Background alarms are implemented for Android only.

### Where data is stored on desktop

The database is `shepherds_desk.db` inside Kivy's user data folder for the app, usually `%APPDATA%\ShepherdsDesk` on Windows and `~/.local/share/ShepherdsDesk` on Linux. You can override it with `SHEPHERD_DB`.

## Android reminders

On Android, the app uses native Java classes in `native/android/org/shepherdsdesk/app/reminders` to copy every active reminder to Android's `AlarmManager`. Reminders then fire when the app is closed.

- A due reminder posts a high-priority notification with actions **Snooze 15 min**, **Snooze 1 hour**, and **Mark done**.
- A repeating reminder moves to its next time when it fires or is marked done.
- Pending alarms are restored after a phone restart or an app update.
- **Android 13 and newer:** Android asks for notification permission on first use. Allow it so reminders can appear. Settings also shows whether notifications are on and offers a button to open the system settings.
- **Exact timing:** Android 12 and newer requires the "Alarms & reminders" permission for alarms to fire at the exact minute. Settings shows whether exact alarms are allowed and offers a button to open the right system screen. Without it, Android may delay reminders.
- Some phone makers (for example Xiaomi, Huawei, Samsung, and Oppo) use extra battery saving. If reminders arrive late, allow Shepherd's Desk to run in the background in the phone's battery settings.

The notification channel is named "Ministry reminders". Reminder state is shared between Python and Java through a small private store, and the Python app reconciles fired, snoozed, and completed events when it next starts or resumes.

## Project layout

```text
main.py                     Desktop and Android entry point
shepherd/
  app.py                    Lifecycle, navigation, shared actions, dialogs
  database.py               SQLite schema and queries
  models.py                 Dates, times, money, recurrence helpers
  scheduler.py              Android bridge wrapper and Android/desktop scheduling
  demo.py                   Sample data loader
  shell.py                  Bottom navigation and screen manager
  dialogs.py                Snooze, date/time, and due reminder dialogs
  theme.py, icons.py, widgets.py, screens/
assets/
  fonts/                    Manrope and Material Icons fonts
  icon.png, icon_adaptive_*.png, presplash.png
native/
  android/org/shepherdsdesk/app/reminders/
                            AlarmManager bridge, receivers, notifications, store
  manifest/extra_manifest.xml
scripts/                    Development, visual check, and asset helpers
buildozer.spec              Android APK build configuration
.github/workflows/build-android.yml
                            GitHub Actions workflow that builds a debug APK
```

## Build the Android APK

### Using Buildozer locally (Ubuntu, or Windows with WSL2)

Install the system packages (Ubuntu 22.04/24.04):

```bash
sudo apt-get update
sudo apt-get install -y \
  git zip unzip openjdk-17-jdk autoconf libtool pkg-config \
  zlib1g-dev libncurses5-dev libncursesw5-dev \
  cmake libffi-dev libssl-dev libltdl-dev python3-venv
```

Install Buildozer in a Python 3.11 virtual environment:

```bash
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install "buildozer==1.6.0" "cython<3.0"
```

Then, from the project folder, run:

```bash
buildozer -v android debug
```

The first build needs an internet connection. It downloads python-for-android, Gradle, and any missing Android SDK/NDK parts. The configured Android versions are API 33 (target) and API 24 (minimum), with NDK 25b and the `arm64-v8a` and `armeabi-v7a` architectures. The generated APK is written to `bin/` (for example `bin/app-1.0.0-arm64-v8a_armeabi-v7a-debug.apk`). Buildozer's log is large; run with `android debug` for a debug-signed APK that can be installed directly on a phone.

If your machine already has the Android SDK, NDK, and Ant in a custom location, set `android.sdk_path`, `android.ndk_path`, and `android.ant_path` in `buildozer.spec`.

### Using GitHub Actions

The workflow in `.github/workflows/build-android.yml` builds the debug APK on GitHub's Ubuntu runners. Push the project to GitHub, open the **Actions** tab, choose **Build Android APK**, and run the workflow. Download the APK from the workflow run's artifacts. The workflow also runs on pushes to `main` or `master`.

### Install the APK on a phone

1. Copy the APK to the phone, or connect the phone with USB debugging and run `adb install bin/<apk-file>`.
2. If you copy it, open the APK on the phone with a file manager and allow installing from that source when Android asks.
3. Open Shepherd's Desk, go to **Settings**, and check the notification and exact-alarm rows. Turn on the permissions Android asks for.

## Reminder and database internals

- **Database:** `shepherd/database.py` creates the tables and runs queries. Data stays in the app's private storage on Android: `shepherds_desk.db` in the app files folder (package `org.shepherdsdesk.app`).
- **Android bridge:** `ReminderBridge.java` is called from Python with PyJNIus. `ReminderReceiver.java` handles alarm triggers and the Snooze/Done notification actions. `BootReceiver.java` restores alarms after reboot. `ReminderStore.java` keeps a small record of active reminders and pending events in Android shared preferences.
- **Sync:** when the app starts, resumes, or changes a reminder, `ReminderScheduler.sync_all()` cancels old native alarms and schedules the active ones again. Events from notification actions are applied back to SQLite on the next reconcile.
- **Overdue reminders:** an overdue one-off reminder stays visible as overdue in the app but is not re-armed. Repeating reminders are re-armed for their next time.

## Development checks

Run a quick compile check for all Python files:

```bash
python scripts/check_syntax.py
```

`scripts/functional_test.py` exercises the main user flows against a temporary database (member add/edit/delete, follow-up reminder, reminder complete/snooze/delete, care with follow-up, giving validation, attendance, settings, erase all data). It drives the real Kivy widgets. It needs a display; on a headless Linux machine or WSL, run it under Xvfb:

```bash
xvfb-run -a -s "-screen 0 412x892x24" python -u scripts/functional_test.py
```

`scripts/visual_tour.py` walks through the screens and saves screenshots to `screenshots/`. It is a development helper and is not part of the app. `scripts/make_assets.py` regenerates the icons and splash image with Pillow.

## Troubleshooting

- **APK build fails at Gradle or SDK tools:** make sure Java 17 is active (`java -version`) and that `android.api = 33` is installed. Remove `.buildozer/` and run `buildozer -v android debug` again to refresh the generated project.
- **Buildozer refuses to run as root:** the spec sets `warn_on_root = 0`. Running the build as a normal user is still safer.
- **Desktop window looks black in a virtual display:** this is a graphics driver issue in some virtual displays, not an app error. Try running on the normal desktop.
- **Reminder does not ring on a phone:** check Settings rows for notifications and exact alarms, and allow background activity in the phone's battery settings.
