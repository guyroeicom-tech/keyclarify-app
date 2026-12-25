#!/bin/bash
# בונה את KeyClarify.exe ל-Windows. רץ אוטומטית ב-GitHub Actions (אפשר גם מקומית ב-Git Bash).
# התוצאה: KeyClarify_beta.zip
set -euo pipefail
cd "$(dirname "$0")/.."

# גרסאות קבועות (windows/requirements.txt): עדכון של ספרייה לא נכנס לתוכנה בלי שבדקנו אותו
python -m pip install --quiet -r windows/requirements.txt

python test_windows.py

VERSION=$(python -c 'import keyclarify_core as c; print(c.VERSION)')
# שם המוצר והגרסה נשמרים בתוך ה-exe (נדרש לחתימה דיגיטלית)
python -m nuitka --onefile --assume-yes-for-downloads --windows-console-mode=disable \
  --windows-icon-from-ico=icon.ico --include-module=pystray._win32 \
  --product-name=KeyClarify --company-name=KeyClarify --file-description=KeyClarify \
  --product-version="$VERSION" --file-version="$VERSION" \
  --copyright="Copyright 2026 KeyClarify. MIT License." \
  --output-dir=build_out --output-filename=KeyClarify.exe keyclarify.py

python -c "import zipfile; z = zipfile.ZipFile('KeyClarify_beta.zip', 'w', zipfile.ZIP_DEFLATED); z.write('build_out/KeyClarify.exe', 'KeyClarify.exe'); z.close()"
echo "built KeyClarify $VERSION"
