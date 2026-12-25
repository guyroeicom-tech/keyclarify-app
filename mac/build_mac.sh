#!/bin/bash
# בונה את KeyClarify.app למק. מריצים על Mac (או אוטומטית ב-GitHub Actions).
# התוצאה: KeyClarify_mac.zip
set -euo pipefail
cd "$(dirname "$0")/.."

python3 -m venv .venv-mac
source .venv-mac/bin/activate
# גרסאות קבועות (mac/requirements.txt): עדכון של ספרייה לא נכנס לתוכנה בלי שבדקנו אותו
pip install --quiet -r mac/requirements.txt

python mac/smoke_test.py

pyinstaller --noconfirm --windowed --name KeyClarify \
  --osx-bundle-identifier com.keyclarify.app \
  --icon mac/icon.png \
  --hidden-import pystray._darwin \
  keyclarify_mac.py

PLIST=dist/KeyClarify.app/Contents/Info.plist
# אפליקציה של שורת התפריטים בלבד - בלי אייקון ב-Dock
/usr/libexec/PlistBuddy -c "Add :LSUIElement bool true" "$PLIST" || /usr/libexec/PlistBuddy -c "Set :LSUIElement true" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString $(python -c 'import keyclarify_core as c; print(c.VERSION)')" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :NSHumanReadableCopyright string '© 2026 KeyClarify. MIT License.'" "$PLIST" || true
# חתימה מקומית (ad-hoc) - חובה כדי שהאפליקציה תרוץ על מעבדי Apple
codesign --force --deep --sign - dist/KeyClarify.app

# בדיקה: האפליקציה הבנויה עולה ולא קורסת תוך 15 שניות
dist/KeyClarify.app/Contents/MacOS/KeyClarify > launch.log 2>&1 &
APP_PID=$!
sleep 15
if kill -0 $APP_PID 2>/dev/null; then
  echo "PASS app launched and is still running"
  kill $APP_PID
else
  echo "FAIL app exited early:"; cat launch.log; exit 1
fi

ditto -c -k --keepParent dist/KeyClarify.app "KeyClarify_mac_$(uname -m).zip"
echo "Built: KeyClarify_mac_$(uname -m).zip"
