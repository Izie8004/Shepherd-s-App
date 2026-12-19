#!/bin/bash
echo "PATH=$PATH"
echo "which buildozer: $(command -v buildozer)"
head -3 "$(command -v buildozer)"
buildozer --version 2>&1 | tail -2
echo "--- buildozer cache ---"
ls /root/.buildozer 2>/dev/null
ls /root/.buildozer/android/platform 2>/dev/null
echo "build-tools:"; ls /root/.buildozer/android/platform/android-sdk/build-tools 2>/dev/null
echo "platforms:"; ls /root/.buildozer/android/platform/android-sdk/platforms 2>/dev/null
echo "ndk:"; ls -d /root/.buildozer/android/platform/android-ndk* 2>/dev/null
echo "java:"; java -version 2>&1 | head -2
echo "--- buildozer package ---"
find /root /usr/local -path "*buildozer/__init__.py" 2>/dev/null | head -5
