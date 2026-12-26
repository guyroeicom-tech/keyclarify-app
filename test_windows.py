# בדיקה ל-Windows: פתיחת תיקייה/תוכנה לא מכריזה על השפה, החלפת שפה רגילה כן.
# הרצה: py test_windows.py
import keyclarify as t

HE, EN = 0x040D, 0x0409          # מזהי מקלדת (HKL) לדוגמה: עברית, אנגלית
said = []
he = t.primary(HE)
t.announce = said.append
t.show_badge = lambda lang: None
t.tray_icon = None
clock = [1000.0]
t.time.monotonic = lambda: clock[0]
state = {"hwnd": 1, "hkl": HE}
t.foreground_layout = lambda: (state["hwnd"], state["hkl"])


def poll(after=0.25, **change):
    clock[0] += after
    state.update(change)
    t.poll_language()


poll()
assert said == [he], f"startup announces once: {said}"
poll(hwnd=2)                  # נפתחה תיקייה. השפה שלה מגיעה רק בבדיקה הבאה
poll(hkl=EN)
assert said == [he], f"opening a window must stay silent: {said}"
poll(after=5, hkl=HE)         # Alt+Shift באותו חלון, הרבה אחרי המעבר
assert said == [he, he], f"a real language switch is announced: {said}"
assert not hasattr(t, "refresh_license"), "no license/trial left"
print("PASS")

# העברת ההגדרות מהשם הקודם של התוכנה לתיקייה החדשה
import os
import tempfile

import keyclarify_core as core

root = tempfile.mkdtemp()
old, new = os.path.join(root, core.OLD_DIR_NAME), os.path.join(root, "KeyClarify")
os.makedirs(old)
open(os.path.join(old, core.OLD_DIR_NAME.lower() + ".log"), "w").write("x")
open(os.path.join(old, "settings.json"), "w").write('{"mode": "sound", "license": "K", "accessibility": "2026-11-15"}')
assert core.migrate_old_data(new) and not os.path.exists(old), "old folder moved"
assert os.listdir(new) == ["settings.json"], f"settings kept, old log dropped: {os.listdir(new)}"
assert core._read_json(os.path.join(new, "settings.json")) == {"mode": "sound"}, "old license data deleted"
assert not core.migrate_old_data(new), "runs only once"
print("PASS migration")

# הלוח חוזר בדיוק למה שהיה: טקסט עם עיצוב נשאר עם עיצוב, לוח ריק נשאר ריק
import win32clipboard as cb

saved = t.clipboard_snapshot()  # לא לפגוע בלוח של מי שמריץ את הבדיקה
html = cb.RegisterClipboardFormat("HTML Format")
t.clipboard_restore({cb.CF_UNICODETEXT: "שלום", html: b"Version:0.9\r\n<b>x</b>"})
t.clipboard_restore(t.clipboard_snapshot())
assert t.clipboard_text() == "שלום", "text kept"
cb.OpenClipboard()
try:
    assert cb.IsClipboardFormatAvailable(html), "formatting kept"
finally:
    cb.CloseClipboard()
t.clipboard_restore({})
assert t.clipboard_text() is None, "empty clipboard stays empty"
t.clipboard_restore(saved or {})
print("PASS clipboard")

# התפריט בשפת המערכת: כל השפות עם אותם טקסטים, ושפה לא מוכרת מקבלת אנגלית
from keyclarify_core import UI_TEXT, ui_text
for code, texts in UI_TEXT.items():
    assert texts.keys() == UI_TEXT["en"].keys(), code
assert ui_text("ru-RU")["exit"] == "Выход" and ui_text("ar_SA") is UI_TEXT["ar"] and ui_text("iw") is UI_TEXT["he"]
assert ui_text("de-DE") is UI_TEXT["en"] and ui_text(None) is UI_TEXT["en"]
assert t.T in UI_TEXT.values()
print("PASS menu language")
