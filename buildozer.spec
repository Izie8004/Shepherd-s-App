[app]

# ---- Application -----------------------------------------------------------
title = Shepherd's Desk
package.name = app
package.domain = org.shepherdsdesk
version = 1.0.0

# ---- Source ----------------------------------------------------------------
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,ttf,txt
# Development helpers, tests, screenshots, and the Java sources are not Python
# app assets. The Java sources are added to the Android project by android.add_src.
source.exclude_dirs = scripts, screenshots, native, tests, .github, .freebuff, bin, .buildozer, __pycache__, build, dist, venv, .venv

# ---- Python dependencies ---------------------------------------------------
requirements = python3,kivy==2.3.1,sqlite3,pyjnius,android

# ---- Look and feel ---------------------------------------------------------
presplash.filename = %(source.dir)s/assets/presplash.png
icon.filename = %(source.dir)s/assets/icon.png
icon.adaptive_foreground.filename = %(source.dir)s/assets/icon_adaptive_fg.png
icon.adaptive_background.filename = %(source.dir)s/assets/icon_adaptive_bg.png
orientation = portrait
fullscreen = 0

# ---- Android ---------------------------------------------------------------
android.presplash_color = #F4F1EB
android.permissions = android.permission.RECEIVE_BOOT_COMPLETED, android.permission.POST_NOTIFICATIONS, android.permission.SCHEDULE_EXACT_ALARM, android.permission.VIBRATE, android.permission.WAKE_LOCK
android.api = 33
android.minapi = 24
android.ndk = 25b
android.ndk_api = 24
android.build_tools_version = 33.0.2
android.skip_update = True
android.accept_sdk_license = True
android.archs = arm64-v8a
android.allow_backup = False
android.debug_artifact = apk
android.release_artifact = apk
android.logcat_filters = *:S python:D

# Native reminder bridge (AlarmManager, notification actions, boot restore).
android.add_src = native/android
android.extra_manifest_application_arguments = native/manifest/extra_manifest_application.xml

# ---- Python for Android ----------------------------------------------------
p4a.bootstrap = sdl2
# Use the maintained python-for-android development branch, which supports
# native Android wheels (including charset-normalizer) in the package install stage.
p4a.branch = develop
p4a.commit = 5865575d81d53617784428ee29f57be2716311ea

[buildozer]
log_level = 2
warn_on_root = 0
