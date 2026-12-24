#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
cd "$ROOT"
SDK="${ANDROID_HOME:-${ANDROID_SDK_ROOT:-$HOME/android-sdk}}"
BT="$SDK/build-tools/33.0.2"
JAR="$SDK/platforms/android-33/android.jar"
VERSION_NAME="${VERSION_NAME:-0.7.0}"
VERSION_CODE="${VERSION_CODE:-1}"
[ -f "$JAR" ] || { echo "Missing $JAR" >&2; exit 1; }
rm -rf build/gen build/obj build/dex && mkdir -p build/gen build/obj build/dex dist
"$BT/aapt2" compile --dir res -o build/res.zip
"$BT/aapt2" link -I "$JAR" --manifest AndroidManifest.xml -R build/res.zip --auto-add-overlay --java build/gen --min-sdk-version 26 --target-sdk-version 33 --version-code "$VERSION_CODE" --version-name "$VERSION_NAME" -o build/base.apk
find src build/gen -name '*.java' > build/sources.txt
javac -encoding UTF-8 -source 8 -target 8 -classpath "$JAR" -d build/obj @build/sources.txt
CLASSES="$(find build/obj -name '*.class')"
"$BT/d8" --release --min-api 26 --lib "$JAR" --output build/dex $CLASSES
cp build/base.apk build/unsigned.apk
( cd build/dex && zip -q -j ../unsigned.apk classes.dex )
"$BT/zipalign" -f -p 4 build/unsigned.apk build/aligned.apk
KS="build/helper.jks"
if [ -n "${HELPER_KEYSTORE_BASE64:-}" ]; then
  echo "$HELPER_KEYSTORE_BASE64" | base64 -d > "$KS"
  SP="${HELPER_KEYSTORE_PASSWORD:?}"; KP="${HELPER_KEY_PASSWORD:?}"; AL="${HELPER_KEY_ALIAS:-andvm}"
else
  [ -f "$KS" ] || keytool -genkeypair -keystore "$KS" -storepass android -keypass android -alias andvm -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=AndVM Helper,O=kmh888-creator,C=CN" >/dev/null 2>&1
  SP=android; KP=android; AL=andvm
fi
"$BT/apksigner" sign --ks "$KS" --ks-key-alias "$AL" --ks-pass "pass:$SP" --key-pass "pass:$KP" --out dist/AndVM-Helper.apk build/aligned.apk
"$BT/apksigner" verify dist/AndVM-Helper.apk
echo "OK $ROOT/dist/AndVM-Helper.apk"
