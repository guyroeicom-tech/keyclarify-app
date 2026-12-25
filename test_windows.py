# בדיקה ל-Windows: פתיחת תיקייה/תוכנה לא מכריזה על השפה, החלפת שפה רגילה כן.
# הרצה: py test_windows.py
import typesaver as t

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
