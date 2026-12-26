# KeyClarify - מודיע על שפת ההקלדה כבר בתו הראשון, ומתקן טקסט שהוקלד בשפה הלא נכונה.
# © 2026 KeyClarify. MIT License (see LICENSE).
#
# פרטיות: שום הקשה לא נשמרת לדיסק ושום מידע לא יוצא מהמחשב. התוכנה לא מתחברת לאינטרנט.
# בזיכרון נשמרות רק ההקשות מאז ההפסקה האחרונה, כדי שאפשר יהיה לתקן אותן.
# עובד עם כל שפות המקלדת שמותקנות ב-Windows.
# Windows בלבד. דורש: pip install pystray pillow pywin32
# הפעלה בלי חלון: pythonw keyclarify.py  -> אייקון ליד השעון (לחיצה = הפעלה/כיבוי, קליק ימני = תפריט)
#
# תיקון גיבריש: לחיצה כפולה מהירה על Shift.
#   - אם הרגע הקלדת משהו: הטקסט שהקלדת מאז ההפסקה האחרונה מומר לשפה הבאה, והמקלדת עוברת אליה.
#   - אם סימנת טקסט: הטקסט המסומן מומר.
#   - לחיצה כפולה נוספת עוברת לשפה הבאה ברשימה (כשמותקנות יותר משתי שפות).
import ctypes
import os
import threading
import time
import winsound
from ctypes import wintypes

import pystray
import win32clipboard
import win32com.client

# הקוד המשותף ל-Windows ול-Mac: צלילים, אייקון, הגדרות
from keyclarify_core import (ANNOUNCE_IDLE_SECONDS, BADGE_SECONDS, DATA_DIR, DOUBLE_SHIFT_SECONDS, FORGET_SECONDS,
                            TYPING_PAUSE_SECONDS, SPOKEN_NAMES, VERSION, VOICES_DIR, WINDOW_SETTLE_SECONDS,
                            install_crash_logging, load_settings, log, make_icon, make_lang_icon, tone_for, ui_text)
from keyclarify_core import save_settings as core_save_settings
from keyclarify_core import OLD_DIR_NAME, migrate_old_data

user32 = ctypes.WinDLL("user32", use_last_error=True)
kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_UI_LANGS = {0x0D: "he", 0x09: "en", 0x01: "ar", 0x19: "ru", 0x0A: "es"}  # שפת Windows (primary LANGID) -> קוד
T = ui_text(_UI_LANGS.get(kernel32.GetUserDefaultUILanguage() & 0x3FF))  # התפריט בשפת Windows

WH_KEYBOARD_LL, WH_MOUSE_LL = 13, 14
WM_KEYDOWN, WM_KEYUP, WM_SYSKEYDOWN, WM_SYSKEYUP = 0x0100, 0x0101, 0x0104, 0x0105
WM_LBUTTONDOWN, WM_RBUTTONDOWN, WM_MBUTTONDOWN = 0x0201, 0x0204, 0x0207
WM_INPUTLANGCHANGEREQUEST = 0x0050
LLKHF_INJECTED = 0x10
VK_BACK, VK_SHIFT, VK_CONTROL, VK_MENU, VK_CAPITAL, VK_SPACE = 0x08, 0x10, 0x11, 0x12, 0x14, 0x20
SHIFT_KEYS = (VK_SHIFT, 0xA0, 0xA1)
MODIFIER_KEYS = SHIFT_KEYS + (VK_CONTROL, VK_MENU, VK_CAPITAL, 0xA2, 0xA3, 0xA4, 0xA5, 0x5B, 0x5C)
INPUT_KEYBOARD, KEYEVENTF_KEYUP, KEYEVENTF_UNICODE = 1, 0x2, 0x4
LOCALE_SNATIVELANGUAGENAME, LOCALE_SENGLISHLANGUAGENAME = 0x4, 0x1001

LRESULT = ctypes.c_ssize_t
ULONG_PTR = ctypes.c_size_t


class KBDLLHOOKSTRUCT(ctypes.Structure):
    _fields_ = [("vkCode", wintypes.DWORD), ("scanCode", wintypes.DWORD),
                ("flags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [("wVk", wintypes.WORD), ("wScan", wintypes.WORD), ("dwFlags", wintypes.DWORD),
                ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", wintypes.LONG), ("dy", wintypes.LONG), ("mouseData", wintypes.DWORD),
                ("dwFlags", wintypes.DWORD), ("time", wintypes.DWORD), ("dwExtraInfo", ULONG_PTR)]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


HOOKPROC = ctypes.WINFUNCTYPE(LRESULT, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM)
user32.SetWindowsHookExW.argtypes = [ctypes.c_int, HOOKPROC, wintypes.HINSTANCE, wintypes.DWORD]
user32.SetWindowsHookExW.restype = wintypes.HHOOK
user32.CallNextHookEx.argtypes = [wintypes.HHOOK, ctypes.c_int, wintypes.WPARAM, wintypes.LPARAM]
user32.CallNextHookEx.restype = LRESULT
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
user32.GetWindowThreadProcessId.restype = wintypes.DWORD
user32.GetKeyboardLayout.argtypes = [wintypes.DWORD]
user32.GetKeyboardLayout.restype = ctypes.c_void_p
user32.GetKeyboardLayoutList.argtypes = [ctypes.c_int, ctypes.c_void_p]
user32.GetKeyboardLayoutList.restype = ctypes.c_int
user32.GetAsyncKeyState.restype = ctypes.c_short
user32.GetKeyState.restype = ctypes.c_short
user32.ToUnicodeEx.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_wchar_p,
                               ctypes.c_int, ctypes.c_uint, ctypes.c_void_p]
user32.ToUnicodeEx.restype = ctypes.c_int
user32.VkKeyScanExW.argtypes = [ctypes.c_wchar, ctypes.c_void_p]
user32.VkKeyScanExW.restype = ctypes.c_short
user32.MapVirtualKeyExW.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p]
user32.MapVirtualKeyExW.restype = ctypes.c_uint
user32.SendInput.argtypes = [ctypes.c_uint, ctypes.POINTER(INPUT), ctypes.c_int]
user32.PostMessageW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]
user32.GetClipboardSequenceNumber.restype = wintypes.DWORD
kernel32.GetModuleHandleW.restype = wintypes.HMODULE
kernel32.GetLocaleInfoW.argtypes = [wintypes.DWORD, wintypes.DWORD, ctypes.c_wchar_p, ctypes.c_int]


# ---------- שפות ומקלדות ----------

def primary(hkl):
    return (hkl or 0) & 0x3FF


def installed_layouts():
    n = user32.GetKeyboardLayoutList(0, None)
    arr = (ctypes.c_void_p * n)()
    user32.GetKeyboardLayoutList(n, arr)
    return [h or 0 for h in arr]


def foreground_layout():
    hwnd = user32.GetForegroundWindow()
    return hwnd, user32.GetKeyboardLayout(user32.GetWindowThreadProcessId(hwnd, None)) or 0


def next_layout(hkl):
    layouts = installed_layouts()
    if len(layouts) < 2:
        return None
    # עוברים לשפה הבאה שהיא באמת שפה אחרת
    start = layouts.index(hkl) if hkl in layouts else -1
    for step in range(1, len(layouts) + 1):
        cand = layouts[(start + step) % len(layouts)]
        if primary(cand) != primary(hkl):
            return cand
    return None


def language_name(langid, kind):
    buf = ctypes.create_unicode_buffer(100)
    kernel32.GetLocaleInfoW(langid, kind, buf, 100)
    return buf.value


def key_char(vk, shift, caps, hkl):
    """איזה תו המקש הזה היה מקליד במקלדת hkl"""
    state = (ctypes.c_ubyte * 256)()
    if shift:
        state[VK_SHIFT] = 0x80
    if caps:
        state[VK_CAPITAL] = 0x01
    out = ctypes.create_unicode_buffer(8)
    scan = user32.MapVirtualKeyExW(vk, 0, hkl)
    n = user32.ToUnicodeEx(vk, scan, ctypes.byref(state), out, 8, 4, hkl)  # 4 = לא לשנות מצב מקלדת
    return out.value[:1] if n != 0 and out.value else None


def char_key(ch, hkl):
    """באיזה מקש (ועם Shift או בלי) מקלידים את התו במקלדת hkl. None אם אי אפשר"""
    r = user32.VkKeyScanExW(ch, hkl)
    if r == -1 or (r >> 8) & 0x6:  # 0x6 = דורש Ctrl/Alt
        return None
    return r & 0xFF, bool((r >> 8) & 1)


def convert_text(text, src, dst):
    out = []
    for ch in text:
        key = char_key(ch, src)
        new = key_char(key[0], key[1], False, dst) if key else None
        if new == ch and key[1]:  # אות גדולה מ-Caps Lock (AKUO): במקלדת היעד בלי Shift -> שלום
            new = key_char(key[0], False, False, dst)
        out.append(new or ch)
    return "".join(out)


def guess_layout(text):
    """באיזו מקלדת הטקסט הזה הוקלד - זו שמסוגלת להקליד הכי הרבה מהאותיות שלו"""
    layouts = installed_layouts()
    letters = [ch for ch in text.lower() if ch.isalpha()]  # lower: גם מקלדת עברית מקלידה A עם Shift
    return max(layouts, key=lambda h: sum(1 for ch in letters if char_key(ch, h)), default=None)


# ---------- הקלדה בשם המשתמש ----------

def send(inputs):
    arr = (INPUT * len(inputs))(*inputs)
    user32.SendInput(len(inputs), arr, ctypes.sizeof(INPUT))


def key_event(vk=0, scan=0, flags=0):
    i = INPUT(type=INPUT_KEYBOARD)
    i.u.ki = KEYBDINPUT(vk, scan, flags, 0, 0)
    return i


def press(vk, times=1):
    send([e for _ in range(times) for e in (key_event(vk), key_event(vk, flags=KEYEVENTF_KEYUP))])


def type_text(text):
    units = text.encode("utf-16-le")
    codes = [int.from_bytes(units[i:i + 2], "little") for i in range(0, len(units), 2)]
    send([e for c in codes for e in (key_event(scan=c, flags=KEYEVENTF_UNICODE),
                                     key_event(scan=c, flags=KEYEVENTF_UNICODE | KEYEVENTF_KEYUP))])


def switch_layout(hwnd, hkl):
    user32.PostMessageW(hwnd, WM_INPUTLANGCHANGEREQUEST, 0, ctypes.c_ssize_t(hkl).value)


def clipboard_text():
    for _ in range(10):
        try:
            win32clipboard.OpenClipboard()
            try:
                if win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT):
                    return win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
                return None
            finally:
                win32clipboard.CloseClipboard()
        except Exception:
            time.sleep(0.02)
    return None


def clipboard_snapshot():
    """שומר את מה שבלוח: טקסט, וגם העיצוב שלו (HTML/RTF, למשל מ-Word או מדפדפן)"""
    formats = (win32clipboard.CF_UNICODETEXT, win32clipboard.RegisterClipboardFormat("HTML Format"),
               win32clipboard.RegisterClipboardFormat("Rich Text Format"))
    for _ in range(10):
        try:
            win32clipboard.OpenClipboard()
            try:
                return {f: win32clipboard.GetClipboardData(f) for f in formats
                        if win32clipboard.IsClipboardFormatAvailable(f)}
            finally:
                win32clipboard.CloseClipboard()
        except Exception:
            time.sleep(0.02)
    return None


def clipboard_restore(snapshot):
    """מחזיר את הלוח למה שהיה. לוח שהיה ריק נשאר ריק"""
    try:
        win32clipboard.OpenClipboard()
        try:
            win32clipboard.EmptyClipboard()
            for f, data in snapshot.items():
                win32clipboard.SetClipboardData(f, data)
        finally:
            win32clipboard.CloseClipboard()
    except Exception:
        pass


def clipboard_has_other_data():
    try:
        win32clipboard.OpenClipboard()
        try:
            return (win32clipboard.CountClipboardFormats() > 0
                    and not win32clipboard.IsClipboardFormatAvailable(win32clipboard.CF_UNICODETEXT))
        finally:
            win32clipboard.CloseClipboard()
    except Exception:
        return True  # לא בטוחים -> לא נוגעים בלוח


user32.GetClassNameW.argtypes = [wintypes.HWND, ctypes.c_wchar_p, ctypes.c_int]
# cmd/PowerShell, Windows Terminal, Git Bash. shortcut: טרמינל בתוך VS Code לא מזוהה, להוסיף אם יתלוננו
TERMINAL_CLASSES = ("ConsoleWindowClass", "CASCADIA_HOSTING_WINDOW_CLASS", "mintty")


def copy_selection():
    """מעתיק את הטקסט המסומן (Ctrl+C) ומחזיר את הלוח למה שהיה בו. None אם לא סומן כלום"""
    cls = ctypes.create_unicode_buffer(64)
    user32.GetClassNameW(user32.GetForegroundWindow(), cls, 64)
    if cls.value in TERMINAL_CLASSES:
        return None  # בטרמינל Ctrl+C עוצר את התוכנה שרצה בו - לא שולחים
    if clipboard_has_other_data():
        return None  # בלוח יש תמונה/קובץ שאי אפשר לשחזר - לא מוחקים אותו
    old = clipboard_snapshot()
    if old is None:
        return None  # הלוח נעול בידי תוכנה אחרת - לא נוגעים בו
    seq = user32.GetClipboardSequenceNumber()
    send([key_event(VK_CONTROL), key_event(0x43), key_event(0x43, flags=KEYEVENTF_KEYUP),
          key_event(VK_CONTROL, flags=KEYEVENTF_KEYUP)])
    for _ in range(25):
        time.sleep(0.02)
        if user32.GetClipboardSequenceNumber() != seq:
            break
    else:
        return None
    text = clipboard_text()
    clipboard_restore(old)
    if text and text.endswith("\n"):
        return None  # עורכי קוד מעתיקים שורה שלמה כשלא סומן כלום - לא ממירים את זה
    return text


# ---------- צלילים וקולות ----------

LOCALE_SISO639LANGNAME = 0x59
_iso_cache = {}


def iso_of(lang):
    """קוד השפה הבינלאומי (he, en, ru...) של קוד שפה של Windows"""
    if lang not in _iso_cache:
        _iso_cache[lang] = language_name((1 << 10) | lang, LOCALE_SISO639LANGNAME).lower()
    return _iso_cache[lang]


def play(sound):
    for freq, ms in sound:
        if freq:
            winsound.Beep(freq, ms)
        else:
            time.sleep(ms / 1000)  # הפסקה בין צפצופים


def voice_token(lang):
    for reg in (r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech_OneCore\Voices",
                r"HKEY_LOCAL_MACHINE\SOFTWARE\Microsoft\Speech\Voices"):
        cat = win32com.client.Dispatch("SAPI.SpObjectTokenCategory")
        cat.SetId(reg, False)
        for token in cat.EnumerateTokens():
            codes = token.GetAttribute("Language").split(";")
            if any(c.strip() and int(c, 16) & 0x3FF == lang for c in codes):
                return token
    return None


def record(token, word, path):
    voice = win32com.client.Dispatch("SAPI.SpVoice")
    voice.Voice = token
    stream = win32com.client.Dispatch("SAPI.SpFileStream")
    stream.Open(path, 3)  # 3 = יצירת קובץ לכתיבה
    voice.AudioOutputStream = stream
    voice.Speak(word)
    stream.Close()


def make_voice_file(hkl):
    """מקליט פעם אחת את שם השפה לקובץ wav, כדי שההשמעה בזמן הקלדה תהיה מיידית"""
    langid, lang = hkl & 0xFFFF, primary(hkl)
    path = os.path.join(VOICES_DIR, f"{langid:X}.wav")
    if os.path.exists(path):
        return path
    os.makedirs(VOICES_DIR, exist_ok=True)
    try:
        token = voice_token(lang)
        if token:  # קול בשפה עצמה אומר את שם השפה בשפה עצמה
            record(token, SPOKEN_NAMES.get(iso_of(lang)) or language_name(langid, LOCALE_SNATIVELANGUAGENAME), path)
            return path
        token = voice_token(0x09)
        if token:  # אין קול לשפה הזו -> קול באנגלית אומר את שם השפה באנגלית
            record(token, language_name(langid, LOCALE_SENGLISHLANGUAGENAME), path)
            return path
    except Exception:
        pass
    return None  # אין קולות בכלל -> ישמע צפצוף


def prepare_voices():
    for hkl in installed_layouts():
        if primary(hkl) not in voice_files:
            voice_files[primary(hkl)] = make_voice_file(hkl)


last_alert_time = 0.0   # מתי הושמעה ההתראה האחרונה - גם היא מאפסת את ספירת ה-60 שניות


def announce(lang):
    global last_alert_time
    last_alert_time = time.monotonic()
    path = voice_files.get(lang)
    if mode == "speech" and path:
        winsound.PlaySound(path, winsound.SND_FILENAME | winsound.SND_ASYNC)
    else:
        threading.Thread(target=play, args=(tone_for(iso_of(lang)),), daemon=True).start()


# ---------- הגדרות שנשמרות ----------

def save_settings(**extra):
    core_save_settings(mode=mode, fix=fix_enabled, visual=visual_enabled, **extra)


voice_files = {}       # קוד שפה -> נתיב לקובץ wav (או None)
mode = "speech"        # "sound" = צפצוף, "speech" = אומר את שם השפה
enabled = True         # הודעה על שפה פועלת
fix_enabled = True     # תיקון גיבריש פועל

# ---------- מעקב אחרי ההקלדה ----------
lock = threading.Lock()
last_key_time = 0.0
last_lang = None
typed = []             # המקשים שהוקלדו מאז ההפסקה האחרונה: (vk, shift, caps)
typed_hkl = None       # באיזו מקלדת הם מוצגים כרגע על המסך
typed_hwnd = None      # באיזה חלון
shift_down = False
shift_clean = False    # Shift נלחץ ושוחרר בלי מקש אחר באמצע
last_shift_tap = 0.0


def reset_typed():
    global typed, typed_hkl, typed_hwnd
    typed, typed_hkl, typed_hwnd = [], None, None


def is_text_key(vk):
    # רווח, ספרות, אותיות, מקשי סימנים (שבעברית הם גם אותיות כמו ת, ץ, ף) ומקלדת מספרים
    return (vk == VK_SPACE or 0x30 <= vk <= 0x5A or 0x60 <= vk <= 0x6F
            or 0xBA <= vk <= 0xC0 or 0xDB <= vk <= 0xDF or vk == 0xE2)


def ctrl_alt_win_down():
    return any(user32.GetAsyncKeyState(k) & 0x8000 for k in (VK_CONTROL, VK_MENU, 0x5B, 0x5C))


def on_key_down(vk):
    global last_key_time, last_lang, typed_hkl, typed_hwnd, shift_down, shift_clean, last_shift_tap
    if vk in SHIFT_KEYS:
        if not shift_down:
            shift_down, shift_clean = True, True
        return
    shift_clean, last_shift_tap = False, 0.0  # מקש אחר באמצע מבטל לחיצה כפולה
    if vk in MODIFIER_KEYS:
        return
    if is_text_key(vk) and not ctrl_alt_win_down():
        now = time.monotonic()
        hwnd, hkl = foreground_layout()
        lang = primary(hkl)
        idle = now - last_key_time
        # הודעה על השפה: בתו הראשון אחרי דקה בלי הקלדה, או אם השפה התחלפה ועוד לא הודענו
        quiet = now - max(last_key_time, last_alert_time)  # זמן מאז התו או ההתראה האחרונים
        if enabled and vk != VK_SPACE and (quiet > ANNOUNCE_IDLE_SECONDS or lang != last_lang):
            announce(lang)
        if vk != VK_SPACE:
            last_lang = lang
        last_key_time = now
        with lock:
            if idle > TYPING_PAUSE_SECONDS or hwnd != typed_hwnd or (typed_hkl is not None and hkl != typed_hkl):
                reset_typed()
            if not typed:
                typed_hkl, typed_hwnd = hkl, hwnd
            shift = bool(user32.GetAsyncKeyState(VK_SHIFT) & 0x8000)
            caps = bool(user32.GetKeyState(VK_CAPITAL) & 1)
            typed.append((vk, shift, caps))
    elif vk == VK_BACK and not ctrl_alt_win_down():
        with lock:
            if typed:
                typed.pop()
    else:
        with lock:  # Enter, חיצים, קיצורי מקלדת וכו' - הסמן זז, מתחילים מחדש
            reset_typed()


def on_key_up(vk):
    global shift_down, shift_clean, last_shift_tap
    if vk not in SHIFT_KEYS:
        return
    shift_down = False
    if shift_clean and fix_enabled:
        now = time.monotonic()
        if now - last_shift_tap < DOUBLE_SHIFT_SECONDS:
            last_shift_tap = 0.0
            threading.Thread(target=fix_gibberish, daemon=True).start()
        else:
            last_shift_tap = now
    shift_clean = False


def fixed_char(vk, sh, cp, src, dst):
    new = key_char(vk, sh, cp, dst)
    if cp and new == key_char(vk, sh, cp, src):  # Caps Lock נותן אותה אות בשתי המקלדות - מתעלמים ממנו
        new = key_char(vk, sh, False, dst)
    return new or key_char(vk, sh, cp, src) or " "


def fix_gibberish():
    global typed_hkl, last_lang, last_key_time
    hwnd = user32.GetForegroundWindow()
    with lock:
        keys, src = list(typed), typed_hkl
        recent = keys and typed_hwnd == hwnd
    if recent:
        # ממירים את מה שהוקלד מאז ההפסקה האחרונה
        dst = next_layout(src)
        if not dst:
            return
        text = "".join(fixed_char(vk, sh, cp, src, dst) for vk, sh, cp in keys)
        press(VK_BACK, len(keys))
        type_text(text)
        with lock:
            typed_hkl = dst
    else:
        # אין הקלדה טרייה -> ממירים את הטקסט המסומן
        text = copy_selection()
        if not text:
            return
        src = guess_layout(text)
        dst = next_layout(src)
        if not dst:
            return
        type_text(convert_text(text, src, dst))
        with lock:
            reset_typed()
    switch_layout(hwnd, dst)
    last_lang, last_key_time = primary(dst), time.monotonic()
    if enabled:
        announce(primary(dst))


@HOOKPROC
def keyboard_hook(n_code, w_param, l_param):
    if n_code == 0:
        info = ctypes.cast(l_param, ctypes.POINTER(KBDLLHOOKSTRUCT)).contents
        if not info.flags & LLKHF_INJECTED:  # מתעלמים ממקשים שהתוכנה עצמה הקלידה
            try:
                if w_param in (WM_KEYDOWN, WM_SYSKEYDOWN):
                    on_key_down(info.vkCode)
                elif w_param in (WM_KEYUP, WM_SYSKEYUP):
                    on_key_up(info.vkCode)
            except Exception:
                pass
    return user32.CallNextHookEx(None, n_code, w_param, l_param)


@HOOKPROC
def mouse_hook(n_code, w_param, l_param):
    if n_code == 0 and w_param in (WM_LBUTTONDOWN, WM_RBUTTONDOWN, WM_MBUTTONDOWN):
        with lock:  # קליק מזיז את הסמן - מתחילים מחדש
            reset_typed()
    return user32.CallNextHookEx(None, n_code, w_param, l_param)


WM_TIMER = 0x0113
user32.UnhookWindowsHookEx.argtypes = [wintypes.HHOOK]
user32.SetTimer.argtypes = [wintypes.HWND, ULONG_PTR, ctypes.c_uint, ctypes.c_void_p]


def install_hooks():
    module = kernel32.GetModuleHandleW(None)
    kb = user32.SetWindowsHookExW(WH_KEYBOARD_LL, keyboard_hook, module, 0)
    if not kb:  # קורה לפעמים רגע אחרי יציאה ממצב שינה - ננסה שוב בדקה הבאה במקום לקרוס
        log(f"keyboard hook install failed (error {ctypes.get_last_error()}), will retry")
    return kb, user32.SetWindowsHookExW(WH_MOUSE_LL, mouse_hook, module, 0)


# ---------- התראה חזותית: אייקון מוגדל שקופץ בהחלפת שפה (לחרשים וכבדי שמיעה) ----------
gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
WS_POPUP = 0x80000000
WS_EX_BADGE = 0x80000 | 0x8 | 0x80 | 0x8000000 | 0x20  # LAYERED|TOPMOST|TOOLWINDOW|NOACTIVATE|TRANSPARENT
SW_HIDE, SW_SHOWNOACTIVATE = 0, 4
POLL_MS = 250             # כל כמה זמן בודקים אם השפה התחלפה
BADGE_TIMER_ID = 7


class WNDCLASSEXW(ctypes.Structure):
    _fields_ = [("cbSize", ctypes.c_uint), ("style", ctypes.c_uint), ("lpfnWndProc", ctypes.c_void_p),
                ("cbClsExtra", ctypes.c_int), ("cbWndExtra", ctypes.c_int), ("hInstance", wintypes.HINSTANCE),
                ("hIcon", wintypes.HANDLE), ("hCursor", wintypes.HANDLE), ("hbrBackground", wintypes.HANDLE),
                ("lpszMenuName", wintypes.LPCWSTR), ("lpszClassName", wintypes.LPCWSTR), ("hIconSm", wintypes.HANDLE)]


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG),
                ("biPlanes", wintypes.WORD), ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD),
                ("biSizeImage", wintypes.DWORD), ("biXPelsPerMeter", wintypes.LONG),
                ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD), ("biClrImportant", wintypes.DWORD)]


class BLENDFUNCTION(ctypes.Structure):
    _fields_ = [("BlendOp", ctypes.c_ubyte), ("BlendFlags", ctypes.c_ubyte),
                ("SourceConstantAlpha", ctypes.c_ubyte), ("AlphaFormat", ctypes.c_ubyte)]


user32.DefWindowProcW.argtypes = [wintypes.HWND, ctypes.c_uint, wintypes.WPARAM, wintypes.LPARAM]
user32.DefWindowProcW.restype = LRESULT
user32.RegisterClassExW.argtypes = [ctypes.POINTER(WNDCLASSEXW)]
user32.CreateWindowExW.argtypes = [wintypes.DWORD, wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD,
                                   ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.HWND,
                                   wintypes.HMENU, wintypes.HINSTANCE, ctypes.c_void_p]
user32.CreateWindowExW.restype = wintypes.HWND
user32.ShowWindow.argtypes = [wintypes.HWND, ctypes.c_int]
user32.KillTimer.argtypes = [wintypes.HWND, ULONG_PTR]
user32.SetTimer.restype = ULONG_PTR
user32.GetDC.argtypes = [wintypes.HWND]
user32.GetDC.restype = wintypes.HDC
user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
user32.SystemParametersInfoW.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]
user32.UpdateLayeredWindow.argtypes = [wintypes.HWND, wintypes.HDC, ctypes.POINTER(wintypes.POINT),
                                       ctypes.POINTER(wintypes.SIZE), wintypes.HDC, ctypes.POINTER(wintypes.POINT),
                                       wintypes.DWORD, ctypes.POINTER(BLENDFUNCTION), wintypes.DWORD]
gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
gdi32.CreateCompatibleDC.restype = wintypes.HDC
gdi32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.c_void_p, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p),
                                   wintypes.HANDLE, wintypes.DWORD]
gdi32.CreateDIBSection.restype = wintypes.HBITMAP
gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
gdi32.SelectObject.restype = wintypes.HGDIOBJ
gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
gdi32.DeleteDC.argtypes = [wintypes.HDC]

badge_hwnd = None
visual_enabled = True     # התראה חזותית פועלת
shown_lang = None         # השפה שמוצגת כרגע באייקון
shown_hwnd = None         # החלון שהיה בפוקוס בבדיקה הקודמת
window_changed_at = 0.0   # מתי התחלף החלון בחזית לאחרונה


def screen_scale():
    try:
        return user32.GetDpiForSystem() / 96
    except Exception:
        return 1.0


def create_badge_window():
    module = kernel32.GetModuleHandleW(None)
    wc = WNDCLASSEXW(cbSize=ctypes.sizeof(WNDCLASSEXW), hInstance=module, lpszClassName="KeyClarifyBadge",
                     lpfnWndProc=ctypes.cast(user32.DefWindowProcW, ctypes.c_void_p).value)
    user32.RegisterClassExW(ctypes.byref(wc))
    return user32.CreateWindowExW(WS_EX_BADGE, "KeyClarifyBadge", "KeyClarify", WS_POPUP, 0, 0, 1, 1,
                                  None, None, module, None)


def lang_display_name(lang):
    """שם השפה לכיתוב: בשפה עצמה, או באנגלית לשפות מימין לשמאל שאינן עברית"""
    langid = (1 << 10) | lang
    native = language_name(langid, LOCALE_SNATIVELANGUAGENAME)
    if iso_of(lang) != "he" and any("֐" <= ch <= "ࣿ" for ch in native):
        return language_name(langid, LOCALE_SENGLISHLANGUAGENAME)
    return native


user32.FindWindowW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR]
user32.FindWindowW.restype = wintypes.HWND
user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
user32.GetWindowLongW.argtypes = [wintypes.HWND, ctypes.c_int]


def badge_position(size):
    """ליד השעון: בצד של אזור ההתראות (ב-Windows בעברית הוא משמאל), מעל/מתחת לשורת המשימות"""
    work = wintypes.RECT()
    user32.SystemParametersInfoW(0x30, 0, ctypes.byref(work), 0)  # אזור העבודה (בלי שורת המשימות)
    margin = round(16 * screen_scale())
    clock_on_left = False
    bar_on_top = False
    taskbar = user32.FindWindowW("Shell_TrayWnd", None)
    if taskbar:
        bar = wintypes.RECT()
        user32.GetWindowRect(taskbar, ctypes.byref(bar))
        bar_on_top = bar.top <= work.top and bar.bottom <= (work.top + work.bottom) // 2
        clock_on_left = bool(user32.GetWindowLongW(taskbar, -20) & 0x400000)  # WS_EX_LAYOUTRTL = Windows בעברית/ערבית
    x = work.left + margin if clock_on_left else work.right - size - margin
    y = work.top + margin if bar_on_top else work.bottom - size - margin
    return wintypes.POINT(x, y)


def show_badge(lang):
    """מציג את האייקון המוגדל בפינה מעל השעון, בלי לגנוב את המקלדת"""
    from PIL import Image, ImageChops
    from keyclarify_core import make_badge
    if not badge_hwnd:
        return
    size = round(132 * screen_scale())
    img = make_badge(iso_of(lang), lang_display_name(lang), 2).resize((size, size), Image.LANCZOS)
    r, g, b, a = img.split()
    data = Image.merge("RGBA", (ImageChops.multiply(b, a), ImageChops.multiply(g, a),
                                ImageChops.multiply(r, a), a)).tobytes()  # BGRA, premultiplied
    bmi = BITMAPINFOHEADER(biSize=ctypes.sizeof(BITMAPINFOHEADER), biWidth=size, biHeight=-size,
                           biPlanes=1, biBitCount=32)
    screen = user32.GetDC(None)
    mem = gdi32.CreateCompatibleDC(screen)
    bits = ctypes.c_void_p()
    bmp = gdi32.CreateDIBSection(mem, ctypes.byref(bmi), 0, ctypes.byref(bits), None, 0)
    ctypes.memmove(bits, data, len(data))
    old = gdi32.SelectObject(mem, bmp)
    pos = badge_position(size)
    user32.UpdateLayeredWindow(badge_hwnd, screen, ctypes.byref(pos), ctypes.byref(wintypes.SIZE(size, size)),
                               mem, ctypes.byref(wintypes.POINT(0, 0)), 0,
                               ctypes.byref(BLENDFUNCTION(0, 0, 255, 1)), 2)
    gdi32.SelectObject(mem, old)
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem)
    user32.ReleaseDC(None, screen)
    user32.ShowWindow(badge_hwnd, SW_SHOWNOACTIVATE)
    user32.SetTimer(badge_hwnd, BADGE_TIMER_ID, int(BADGE_SECONDS * 1000), None)


def poll_language():
    """בודק אם שפת המקלדת התחלפה (Alt+Shift, מעבר חלון או תיקון) ומעדכן את האייקון"""
    global shown_lang, shown_hwnd, window_changed_at
    hwnd, hkl = foreground_layout()
    if hwnd != shown_hwnd:
        shown_hwnd, window_changed_at = hwnd, time.monotonic()
    lang = primary(hkl)
    if not lang or lang == shown_lang:
        return
    global last_lang
    first = shown_lang is None
    shown_lang = lang
    if tray_icon:
        tray_icon.icon = make_lang_icon(iso_of(lang), enabled)
    # בעלייה: מודיעים פעם אחת על השפה הנוכחית. אחר כך - כשהשפה התחלפה (אלא אם כבר הודענו, למשל אחרי תיקון).
    # מעבר לתוכנה/חלון אחר (פתיחת קובץ או תיקייה) - בלי קול; אם יקלידו, התו הראשון עדיין יודיע.
    # חלון חדש מקבל את השפה שלו רק אחרי רגע, ולכן שקט גם כשהשפה מתחלפת קצת אחרי המעבר
    if not first and time.monotonic() - window_changed_at < WINDOW_SETTLE_SECONDS:
        last_lang = None  # כדי שהתו הראשון או Alt+Shift בחלון החדש כן יודיעו
        return
    if enabled and lang != last_lang:
        announce(lang)
    last_lang = lang
    if enabled and visual_enabled:
        show_badge(lang)


def hooks_thread():
    """מריץ את ההאזנה למקלדת, ואם משהו נשבר - רושם ביומן ומפעיל מחדש אחרי 5 שניות"""
    import traceback
    while True:
        try:
            hooks_loop()
        except Exception:
            log("ERROR in keyboard thread, restarting: " + traceback.format_exc()[-1500:])
        time.sleep(5)


def hooks_loop():
    # ה-hooks חייבים לולאת הודעות באותו thread שהתקין אותם
    hooks = list(install_hooks())
    try:
        _message_loop(hooks)
    finally:  # אחרי תקלה מסירים את ההאזנה, כדי שבהפעלה מחדש לא יהיו שתיים (כל תו היה נספר פעמיים)
        for h in hooks:
            if h:
                user32.UnhookWindowsHookEx(h)


def _message_loop(hooks):
    global badge_hwnd
    if not badge_hwnd:
        badge_hwnd = create_badge_window()
    minute_timer = user32.SetTimer(None, 0, 60_000, None)
    poll_timer = user32.SetTimer(None, 0, POLL_MS, None)
    try:
        _pump(hooks, poll_timer)
    finally:  # טיימרים שנשארים מהפעלה קודמת היו מתקינים את ההאזנה מחדש כל רבע שנייה
        user32.KillTimer(None, minute_timer)
        user32.KillTimer(None, poll_timer)


def _pump(hooks, poll_timer):
    msg = wintypes.MSG()
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == WM_TIMER and badge_hwnd and msg.hWnd == badge_hwnd:
            user32.KillTimer(badge_hwnd, BADGE_TIMER_ID)  # הזמן עבר - מסתירים את האייקון המוגדל
            user32.ShowWindow(badge_hwnd, SW_HIDE)
            continue
        if msg.message == WM_TIMER and msg.wParam == poll_timer:
            try:
                poll_language()
            except Exception:
                pass
            continue
        if msg.message == WM_TIMER:
            # Windows מסיר בשקט hook שמגיב לאט מדי - מתקינים מחדש כל דקה ליתר ביטחון
            for h in hooks:
                if h:
                    user32.UnhookWindowsHookEx(h)
            hooks[:] = install_hooks()
            if time.monotonic() - last_key_time > FORGET_SECONDS:
                with lock:
                    reset_typed()
            continue
        user32.TranslateMessage(ctypes.byref(msg))
        user32.DispatchMessageW(ctypes.byref(msg))


# ---------- אייקון ותפריט ----------

tray_icon = None


def update_icon(icon):
    if shown_lang:
        icon.icon = make_lang_icon(iso_of(shown_lang), enabled)  # האייקון מראה את השפה הנוכחית
    else:
        icon.icon = make_icon(enabled)
    icon.title = "KeyClarify: " + (T["on"] if enabled else T["off"])
    try:
        icon.update_menu()
    except Exception:
        pass  # לפני שהאייקון מוצג אין תפריט לעדכן


def toggle(icon, item=None):
    global enabled, last_lang
    enabled = not enabled
    last_lang = None  # אחרי הדלקה התו הבא ישמיע צליל
    update_icon(icon)


def set_mode(new_mode):
    def handler(icon, item):
        global mode
        mode = new_mode
        if mode == "speech":
            prepare_voices()  # למקרה שנוספה שפה חדשה
        save_settings()
    return handler


def toggle_fix(icon, item):
    global fix_enabled
    fix_enabled = not fix_enabled
    save_settings()


def toggle_visual(icon, item):
    global visual_enabled
    visual_enabled = not visual_enabled
    save_settings()


def already_running():
    # מונע הרצה כפולה: שני עותקים היו משמיעים צליל כפול ומוחקים טקסט פעמיים
    kernel32.CreateMutexW.restype = wintypes.HANDLE
    main.mutex = kernel32.CreateMutexW(None, False, "Local\\KeyClarify.SingleInstance")
    return ctypes.get_last_error() == 183  # ERROR_ALREADY_EXISTS


def main():
    global mode, fix_enabled, visual_enabled, tray_icon
    migrate_old_data()  # לפני כל כתיבה לתיקייה החדשה
    if already_running():
        return
    install_crash_logging()
    try:
        user32.SetProcessDPIAware()  # אייקון מוגדל חד גם במסכים עם הגדלה
    except Exception:
        pass
    try:  # תאריך ההפעלה הראשונה שגרסאות ישנות שמרו ברישום - כבר לא בשימוש
        import winreg
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, "Software\\" + OLD_DIR_NAME)
    except OSError:
        pass
    os.makedirs(DATA_DIR, exist_ok=True)
    settings = load_settings()
    mode, fix_enabled = settings.get("mode", "speech"), settings.get("fix", True)
    visual_enabled = settings.get("visual", True)
    prepare_voices()
    log(f"start: mode={mode} fix={fix_enabled} visual={visual_enabled} "
        f"voices={sorted(k for k, v in voice_files.items() if v)}")
    threading.Thread(target=hooks_thread, daemon=True).start()
    menu = pystray.Menu(
        pystray.MenuItem(T["free"], None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(T["on"], toggle, checked=lambda item: enabled, default=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(T["beep"], set_mode("sound"), checked=lambda item: mode == "sound", radio=True),
        pystray.MenuItem(T["speak"], set_mode("speech"), checked=lambda item: mode == "speech", radio=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(T["fix"], toggle_fix, checked=lambda item: fix_enabled),
        pystray.MenuItem(T["visual"], toggle_visual,
                         checked=lambda item: visual_enabled),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(f"KeyClarify {VERSION}  © 2026", None, enabled=False),
        pystray.MenuItem(T["exit"], quit_app),
    )
    # אם האייקון נעלם בגלל תקלה (למשל אחרי יציאה ממצב שינה) - מחזירים אותו. רק "יציאה" מהתפריט סוגרת באמת.
    restarts = 0
    while not user_exit:
        tray_icon = pystray.Icon("KeyClarify", make_icon(True), "KeyClarify: " + T["on"], menu)
        update_icon(tray_icon)
        tray_icon.run(setup=lambda icon: setattr(icon, "visible", True))
        if user_exit:
            break
        restarts += 1
        log(f"tray icon stopped unexpectedly - bringing it back (#{restarts})")
        time.sleep(min(30, 2 * restarts))
    log("exit: user chose Exit")


user_exit = False


def quit_app(icon, item):
    global user_exit
    user_exit = True
    icon.stop()


if __name__ == "__main__":
    main()
