# KeyClarify for Mac - מודיע על שפת ההקלדה כבר בתו הראשון, ומתקן טקסט שהוקלד בשפה הלא נכונה.
# © 2026 KeyClarify. MIT License (see LICENSE).
#
# פרטיות: שום הקשה לא נשמרת לדיסק ושום מידע לא יוצא מהמחשב. התוכנה לא מתחברת לאינטרנט.
# דורש: pip install pyobjc-framework-Quartz pyobjc-framework-Cocoa pystray pillow
# הרשאות (הגדרות המערכת > פרטיות ואבטחה): "ניטור קלט" (להאזנה למקלדת) ו"נגישות" (לתיקון הטקסט).
#
# תיקון גיבריש: לחיצה כפולה מהירה על Shift - בדיוק כמו בגרסת Windows.
import ctypes
import fcntl
import math
import os
import re
import struct
import subprocess
import sys
import threading
import time
import wave
import zlib

import objc
import pystray
import Quartz
from AppKit import (NSAlert, NSApplication, NSColor, NSImage, NSImageView, NSLocale, NSPanel, NSPasteboard,
                    NSPasteboardTypeHTML, NSPasteboardTypeRTF, NSPasteboardTypeString, NSScreen, NSSound,
                    NSWorkspace)
from Foundation import NSData, NSDictionary, NSMakeRect
from PyObjCTools import AppHelper

from keyclarify_core import (ANNOUNCE_IDLE_SECONDS, BADGE_SECONDS, DATA_DIR, DOUBLE_SHIFT_SECONDS, FORGET_SECONDS,
                            FREE_TEXT, TYPING_PAUSE_SECONDS, SPOKEN_NAMES, VERSION, VOICES_DIR, WINDOW_SETTLE_SECONDS,
                            install_crash_logging, load_settings, log, make_badge, make_icon, make_lang_icon, tone_for)
from keyclarify_core import save_settings as core_save_settings
from keyclarify_core import OLD_DIR_NAME, migrate_old_data

# ---------- Carbon / CoreFoundation (זיהוי שפת מקלדת והמרת מקשים) ----------
carbon = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/Carbon.framework/Carbon")
cf = ctypes.cdll.LoadLibrary("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
c_void_p, c_uint16, c_uint32, c_ulong = ctypes.c_void_p, ctypes.c_uint16, ctypes.c_uint32, ctypes.c_ulong

carbon.TISCopyCurrentKeyboardInputSource.restype = c_void_p
carbon.TISGetInputSourceProperty.argtypes = [c_void_p, c_void_p]
carbon.TISGetInputSourceProperty.restype = c_void_p
carbon.TISCreateInputSourceList.argtypes = [c_void_p, ctypes.c_bool]
carbon.TISCreateInputSourceList.restype = c_void_p
carbon.TISSelectInputSource.argtypes = [c_void_p]
carbon.TISSelectInputSource.restype = ctypes.c_int32
carbon.LMGetKbdType.restype = ctypes.c_uint8
carbon.UCKeyTranslate.argtypes = [c_void_p, c_uint16, c_uint16, c_uint32, c_uint32, c_uint32,
                                  ctypes.POINTER(c_uint32), c_ulong, ctypes.POINTER(c_ulong),
                                  ctypes.POINTER(c_uint16)]
carbon.UCKeyTranslate.restype = ctypes.c_int32
cf.CFRelease.argtypes = [c_void_p]
cf.CFArrayGetCount.argtypes = [c_void_p]
cf.CFArrayGetCount.restype = ctypes.c_long
cf.CFArrayGetValueAtIndex.argtypes = [c_void_p, ctypes.c_long]
cf.CFArrayGetValueAtIndex.restype = c_void_p
cf.CFDataGetLength.argtypes = [c_void_p]
cf.CFDataGetLength.restype = ctypes.c_long
cf.CFDataGetBytePtr.argtypes = [c_void_p]
cf.CFDataGetBytePtr.restype = c_void_p


def _const(name):
    return c_void_p.in_dll(carbon, name).value


kTISPropertyInputSourceID = _const("kTISPropertyInputSourceID")
kTISPropertyInputSourceLanguages = _const("kTISPropertyInputSourceLanguages")
kTISPropertyUnicodeKeyLayoutData = _const("kTISPropertyUnicodeKeyLayoutData")
kTISPropertyInputSourceCategory = _const("kTISPropertyInputSourceCategory")
kTISPropertyInputSourceIsSelectCapable = _const("kTISPropertyInputSourceIsSelectCapable")
kTISCategoryKeyboardInputSource = _const("kTISCategoryKeyboardInputSource")


def _ns(ptr):
    """עוטף אובייקט CoreFoundation כאובייקט Python"""
    return objc.objc_object(c_void_p=ptr) if ptr else None


# ---------- קודי מקשים ב-Mac ----------
KC_BACKSPACE, KC_SPACE, KC_C = 51, 49, 8
KC_SHIFTS = (56, 60)
RESET_KEYS = {36, 48, 53, 76, 117, 115, 119, 116, 121, 123, 124, 125, 126}  # Enter, Tab, Esc, Delete, Home/End, PgUp/Dn, חיצים
F_SHIFT, F_CAPS = Quartz.kCGEventFlagMaskShift, Quartz.kCGEventFlagMaskAlphaShift
F_OTHER = Quartz.kCGEventFlagMaskCommand | Quartz.kCGEventFlagMaskControl | Quartz.kCGEventFlagMaskAlternate
MAGIC = 0x54595045  # מסמן מקשים שהתוכנה עצמה הקלידה, כדי להתעלם מהם


# ---------- מקורות קלט (שפות מקלדת) ----------
# המידע נאסף ב-thread הראשי (macOS דורש זאת) ונשמר כאן לשימוש מכל מקום
sources = []           # [{"id", "iso", "layout"}] - כל המקלדות הזמינות לפי הסדר
_layout_cache = {}     # id -> נתוני פריסת המקשים (bytes)
_reverse_cache = {}    # id -> {תו: (מקש, shift)}


def _source_info(ref):
    sid = str(_ns(carbon.TISGetInputSourceProperty(ref, kTISPropertyInputSourceID)) or "")
    langs = _ns(carbon.TISGetInputSourceProperty(ref, kTISPropertyInputSourceLanguages))
    iso = str(langs[0]).split("-")[0].split("_")[0].lower() if langs and len(langs) else ""
    if sid not in _layout_cache:
        data = carbon.TISGetInputSourceProperty(ref, kTISPropertyUnicodeKeyLayoutData)
        _layout_cache[sid] = ctypes.string_at(cf.CFDataGetBytePtr(data), cf.CFDataGetLength(data)) if data else None
    return {"id": sid, "iso": iso, "layout": _layout_cache[sid]}


def current_source():
    """המקלדת הפעילה כרגע: (מזהה, קוד שפה). חייב לרוץ ב-thread הראשי"""
    ref = carbon.TISCopyCurrentKeyboardInputSource()
    try:
        info = _source_info(ref)
    finally:
        cf.CFRelease(ref)
    return info["id"], info["iso"]


def _source_list(filter_dict):
    flt = NSDictionary.dictionaryWithDictionary_(filter_dict)
    arr = carbon.TISCreateInputSourceList(objc.pyobjc_id(flt), False)
    if not arr:
        return [], None
    return [cf.CFArrayGetValueAtIndex(arr, i) for i in range(cf.CFArrayGetCount(arr))], arr


def refresh_sources():
    """רשימת כל המקלדות הזמינות. חייב לרוץ ב-thread הראשי"""
    global sources
    flt = {_ns(kTISPropertyInputSourceCategory): _ns(kTISCategoryKeyboardInputSource),
           _ns(kTISPropertyInputSourceIsSelectCapable): True}
    refs, arr = _source_list(flt)
    try:
        sources = [s for s in (_source_info(r) for r in refs) if s["layout"] and s["iso"]]
    finally:
        if arr:
            cf.CFRelease(arr)


def select_source(sid):
    """מעביר את המקלדת לשפה אחרת. חייב לרוץ ב-thread הראשי"""
    refs, arr = _source_list({_ns(kTISPropertyInputSourceID): sid})
    try:
        if refs:
            carbon.TISSelectInputSource(refs[0])
    finally:
        if arr:
            cf.CFRelease(arr)


def on_main(fn, *args):
    """מריץ פונקציה ב-thread הראשי ומחכה לתוצאה"""
    if threading.current_thread() is threading.main_thread():
        return fn(*args)
    done, box = threading.Event(), {}

    def run():
        try:
            box["v"] = fn(*args)
        finally:
            done.set()
    AppHelper.callAfter(run)
    done.wait(2)
    return box.get("v")


def key_char(keycode, shift, caps, sid):
    """איזה תו המקש הזה היה מקליד במקלדת sid"""
    layout = _layout_cache.get(sid)
    if not layout:
        return None
    buf = ctypes.create_string_buffer(layout)
    dead, length, chars = c_uint32(0), c_ulong(0), (c_uint16 * 4)()
    mods = (2 if shift else 0) | (4 if caps else 0)  # (shiftKey >> 8), (alphaLock >> 8)
    status = carbon.UCKeyTranslate(buf, keycode, 0, mods, carbon.LMGetKbdType(), 1,
                                   ctypes.byref(dead), 4, ctypes.byref(length), chars)
    if status != 0 or not length.value:
        return None
    ch = struct.pack(f"<{length.value}H", *chars[:length.value]).decode("utf-16-le", "ignore")[:1]
    return ch if ch and ch.isprintable() else None


def char_key(ch, sid):
    if sid not in _reverse_cache:
        rev = {}
        for kc in range(128):
            for shift in (False, True):
                c = key_char(kc, shift, False, sid)
                if c:
                    rev.setdefault(c, (kc, shift))
        _reverse_cache[sid] = rev
    return _reverse_cache[sid].get(ch)


def convert_text(text, src, dst):
    out = []
    for ch in text:
        key = char_key(ch, src)
        new = key_char(key[0], key[1], False, dst) if key else None
        out.append(new or ch)
    return "".join(out)


def guess_source(text):
    letters = [ch for ch in text if ch.isalpha()]
    return max((s["id"] for s in sources), key=lambda sid: sum(1 for ch in letters if char_key(ch, sid)),
               default=None)


def iso_of(sid):
    return next((s["iso"] for s in sources if s["id"] == sid), "")


def next_source(sid):
    ids = [s["id"] for s in sources]
    if len(ids) < 2:
        return None
    start = ids.index(sid) if sid in ids else -1
    for step in range(1, len(ids) + 1):
        cand = ids[(start + step) % len(ids)]
        if iso_of(cand) != iso_of(sid):
            return cand
    return None


# ---------- הקלדה בשם המשתמש ----------

def _post(keycode, down, text=None, flags=0):
    ev = Quartz.CGEventCreateKeyboardEvent(None, keycode, down)
    Quartz.CGEventSetFlags(ev, flags)
    if text:
        Quartz.CGEventKeyboardSetUnicodeString(ev, len(text.encode("utf-16-le")) // 2, text)
    Quartz.CGEventSetIntegerValueField(ev, Quartz.kCGEventSourceUserData, MAGIC)
    Quartz.CGEventPost(Quartz.kCGHIDEventTap, ev)
    time.sleep(0.004)


def press(keycode, times=1, flags=0):
    for _ in range(times):
        _post(keycode, True, flags=flags)
        _post(keycode, False, flags=flags)


def type_text(text):
    for ch in text:
        _post(0, True, ch)
        _post(0, False, ch)


# ---------- לוח (Clipboard) ----------

def pasteboard_text():
    return NSPasteboard.generalPasteboard().stringForType_(NSPasteboardTypeString)


def copy_selection():
    """מעתיק את הטקסט המסומן (Cmd+C) ומחזיר את הלוח למה שהיה בו. None אם לא סומן כלום"""
    pb = NSPasteboard.generalPasteboard()
    types = list(pb.types() or [])
    if types and NSPasteboardTypeString not in types:
        return None  # בלוח יש תמונה/קובץ - לא מוחקים אותו
    # שומרים גם את העיצוב (HTML/RTF), כדי שהלוח יחזור בדיוק למה שהיה
    old = {t: pb.dataForType_(t) for t in (NSPasteboardTypeString, NSPasteboardTypeHTML, NSPasteboardTypeRTF)
           if t in types}
    count = pb.changeCount()
    press(KC_C, flags=Quartz.kCGEventFlagMaskCommand)
    for _ in range(25):
        time.sleep(0.02)
        if pb.changeCount() != count:
            break
    else:
        return None
    text = pb.stringForType_(NSPasteboardTypeString)
    pb.clearContents()  # לוח שהיה ריק נשאר ריק
    for t, data in old.items():
        if data is not None:
            pb.setData_forType_(data, t)
    if text and str(text).endswith("\n"):
        return None  # עורכי קוד מעתיקים שורה שלמה כשלא סומן כלום
    return str(text) if text else None


# ---------- צלילים וקולות ----------
_sounds = {}       # נתיב -> NSSound (שומרים הפניה כדי שהצליל לא יימחק באמצע)
voice_files = {}   # קוד שפה -> נתיב להקלטה (או None)


def tone_file(iso):
    """יוצר פעם אחת קובץ wav עם הצליל של השפה"""
    tones = tone_for(iso)
    sig = zlib.crc32(repr(tones).encode())  # שם הקובץ תלוי בצליל - שינוי צליל יוצר קובץ חדש
    path = os.path.join(VOICES_DIR, f"tone_{iso or 'x'}_{sig:08x}.wav")
    if not os.path.exists(path):
        os.makedirs(VOICES_DIR, exist_ok=True)
        rate, frames = 44100, bytearray()
        for freq, ms in tones:
            n = int(rate * ms / 1000)
            for i in range(n):
                fade = min(1.0, i / 200, (n - i) / 200)  # בלי "קליק" בהתחלה ובסוף
                sample = 12000 * fade * math.sin(2 * math.pi * freq * i / rate) if freq else 0  # 0 = שקט
                frames += struct.pack("<h", int(sample))
        with wave.open(path, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(bytes(frames))
    return path


def play_file(path):
    snd = _sounds.get(path)
    if snd is None:
        snd = NSSound.alloc().initWithContentsOfFile_byReference_(path, True)
        _sounds[path] = snd
    if snd:
        snd.stop()
        snd.play()


def _voices():
    """קולות הדיבור של ה-Mac: [(שם, קוד שפה)]"""
    try:
        out = subprocess.run(["/usr/bin/say", "-v", "?"], capture_output=True, text=True, timeout=10).stdout
    except Exception:
        return []
    found = []
    for line in out.splitlines():
        m = re.match(r"^(.+?)\s{2,}([a-z]{2,3})[_-][A-Za-z0-9]+\s", line)
        if m:
            found.append((m.group(1).strip(), m.group(2)))
    return found


def make_voice_file(iso, voices):
    path = os.path.join(VOICES_DIR, f"{iso}.aiff")
    if os.path.exists(path):
        return path
    os.makedirs(VOICES_DIR, exist_ok=True)
    native = next((v for v, lang in voices if lang == iso), None)
    if native:  # קול בשפה עצמה אומר את שם השפה בשפה עצמה
        word = SPOKEN_NAMES.get(iso) or str(NSLocale.localeWithLocaleIdentifier_(iso)
                                            .localizedStringForLanguageCode_(iso) or iso)
        voice = native
    else:       # אין קול לשפה הזו -> קול באנגלית אומר את שם השפה באנגלית
        voice = next((v for v, lang in voices if lang == "en"), None)
        word = str(NSLocale.localeWithLocaleIdentifier_("en").localizedStringForLanguageCode_(iso) or iso)
    if not voice:
        return None
    try:
        subprocess.run(["/usr/bin/say", "-v", voice, "-o", path, word[:1].upper() + word[1:]],
                       timeout=20, check=True)
        return path
    except Exception:
        return None


def prepare_voices():
    voices = None
    for iso in {s["iso"] for s in sources}:
        tone_file(iso)
        if iso not in voice_files:
            voices = voices if voices is not None else _voices()
            voice_files[iso] = make_voice_file(iso, voices)


last_alert_time = 0.0   # מתי הושמעה ההתראה האחרונה - גם היא מאפסת את ספירת ה-60 שניות


def announce(iso):
    global last_alert_time
    last_alert_time = time.monotonic()
    path = voice_files.get(iso) if mode == "speech" else None
    play_file(path or tone_file(iso))


# ---------- הגדרות ----------
mode = "speech"
enabled = True
fix_enabled = True


def save_settings(**extra):
    core_save_settings(mode=mode, fix=fix_enabled, visual=visual_enabled, **extra)


def message(text, title="KeyClarify"):
    def show():
        NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
        alert = NSAlert.alloc().init()
        alert.setMessageText_(title)
        alert.setInformativeText_(text)
        alert.runModal()
    on_main(show)


# ---------- מעקב אחרי ההקלדה ----------
lock = threading.Lock()
last_key_time = 0.0
last_iso = None
typed = []            # (קוד מקש, shift, caps) מאז ההפסקה האחרונה
typed_src = None      # באיזו מקלדת הם מוצגים כרגע
typed_app = None      # באיזו אפליקציה
shift_down = False
shift_clean = False
last_shift_tap = 0.0


def reset_typed():
    global typed, typed_src, typed_app
    typed, typed_src, typed_app = [], None, None


def frontmost_pid():
    app = NSWorkspace.sharedWorkspace().frontmostApplication()
    return app.processIdentifier() if app else None


def on_key_down(keycode, flags):
    global last_key_time, last_iso, typed_src, typed_app, shift_clean, last_shift_tap
    shift_clean, last_shift_tap = False, 0.0  # מקש אחר באמצע מבטל לחיצה כפולה
    if flags & F_OTHER or keycode in RESET_KEYS:
        with lock:  # קיצורי מקלדת, Enter, חיצים - הסמן זז, מתחילים מחדש
            reset_typed()
        return
    if keycode == KC_BACKSPACE:
        with lock:
            if typed:
                typed.pop()
        return
    sid, iso = current_source()
    shift, caps = bool(flags & F_SHIFT), bool(flags & F_CAPS)
    if not key_char(keycode, shift, caps, sid):
        with lock:  # מקש שלא מקליד תו (F1 וכו')
            reset_typed()
        return
    now = time.monotonic()
    idle = now - last_key_time
    # הודעה על השפה: בתו הראשון אחרי דקה בלי הקלדה, או אם השפה התחלפה ועוד לא הודענו
    quiet = now - max(last_key_time, last_alert_time)  # זמן מאז התו או ההתראה האחרונים
    if enabled and keycode != KC_SPACE and (quiet > ANNOUNCE_IDLE_SECONDS or iso != last_iso):
        announce(iso)
    if keycode != KC_SPACE:
        last_iso = iso
    last_key_time = now
    app = frontmost_pid()
    with lock:
        if idle > TYPING_PAUSE_SECONDS or app != typed_app or (typed_src is not None and sid != typed_src):
            reset_typed()
        if not typed:
            typed_src, typed_app = sid, app
        typed.append((keycode, shift, caps))


def on_flags_changed(keycode, flags):
    global shift_down, shift_clean, last_shift_tap
    if keycode not in KC_SHIFTS:
        shift_clean, last_shift_tap = False, 0.0
        return
    if flags & F_SHIFT and not shift_down:
        shift_down, shift_clean = True, True
    elif not flags & F_SHIFT:
        shift_down = False
        if shift_clean and fix_enabled:
            now = time.monotonic()
            if now - last_shift_tap < DOUBLE_SHIFT_SECONDS:
                last_shift_tap = 0.0
                threading.Thread(target=fix_gibberish, daemon=True).start()
            else:
                last_shift_tap = now
        shift_clean = False


def fix_gibberish():
    global typed_src, last_iso, last_key_time
    app = frontmost_pid()
    with lock:
        keys, src = list(typed), typed_src
        recent = keys and typed_app == app
    if recent:
        dst = next_source(src)
        if not dst:
            return
        text = "".join(key_char(kc, sh, cp, dst) or key_char(kc, sh, cp, src) or " " for kc, sh, cp in keys)
        press(KC_BACKSPACE, len(keys))
        type_text(text)
        with lock:
            typed_src = dst
    else:
        text = copy_selection()
        if not text:
            return
        src = guess_source(text)
        dst = next_source(src)
        if not dst:
            return
        type_text(convert_text(text, src, dst))
        with lock:
            reset_typed()
    on_main(select_source, dst)
    last_iso, last_key_time = iso_of(dst), time.monotonic()
    if enabled:
        on_main(announce, iso_of(dst))


# ---------- האזנה למקלדת (Event Tap) ----------
tap = None


def tap_callback(proxy, etype, event, refcon):
    try:
        if etype in (Quartz.kCGEventTapDisabledByTimeout, Quartz.kCGEventTapDisabledByUserInput):
            Quartz.CGEventTapEnable(tap, True)  # macOS כיבה את ההאזנה - מפעילים מחדש
            return event
        if Quartz.CGEventGetIntegerValueField(event, Quartz.kCGEventSourceUserData) == MAGIC:
            return event
        if etype in (Quartz.kCGEventLeftMouseDown, Quartz.kCGEventRightMouseDown, Quartz.kCGEventOtherMouseDown):
            with lock:
                reset_typed()
            return event
        keycode = Quartz.CGEventGetIntegerValueField(event, Quartz.kCGKeyboardEventKeycode)
        flags = Quartz.CGEventGetFlags(event)
        if etype == Quartz.kCGEventKeyDown:
            on_key_down(keycode, flags)
        elif etype == Quartz.kCGEventFlagsChanged:
            on_flags_changed(keycode, flags)
    except Exception:
        pass
    return event


def install_tap():
    global tap
    mask = 0
    for t in (Quartz.kCGEventKeyDown, Quartz.kCGEventFlagsChanged, Quartz.kCGEventLeftMouseDown,
              Quartz.kCGEventRightMouseDown, Quartz.kCGEventOtherMouseDown):
        mask |= Quartz.CGEventMaskBit(t)
    tap = Quartz.CGEventTapCreate(Quartz.kCGSessionEventTap, Quartz.kCGHeadInsertEventTap,
                                  Quartz.kCGEventTapOptionListenOnly, mask, tap_callback, None)
    if not tap:
        return False
    src = Quartz.CFMachPortCreateRunLoopSource(None, tap, 0)
    Quartz.CFRunLoopAddSource(Quartz.CFRunLoopGetMain(), src, Quartz.kCFRunLoopCommonModes)
    Quartz.CGEventTapEnable(tap, True)
    return True


def request_permissions():
    """מבקש הרשאות ניטור קלט ונגישות. מחזיר True אם שתיהן קיימות"""
    listen = getattr(Quartz, "CGPreflightListenEventAccess", lambda: True)()
    post = getattr(Quartz, "CGPreflightPostEventAccess", lambda: True)()
    if not listen:
        getattr(Quartz, "CGRequestListenEventAccess", lambda: None)()
    if not post:
        getattr(Quartz, "CGRequestPostEventAccess", lambda: None)()
    return listen and post


def open_permissions(icon=None, item=None):
    subprocess.run(["/usr/bin/open",
                    "x-apple.systempreferences:com.apple.preference.security?Privacy_ListenEvent"])


PERMISSION_HELP = ("כדי ש-KeyClarify יעבוד צריך לאשר לו שתי הרשאות:\n\n"
                   "הגדרות המערכת ← פרטיות ואבטחה ←\n"
                   "1. ניטור קלט (Input Monitoring) - להפעיל את KeyClarify\n"
                   "2. נגישות (Accessibility) - להפעיל את KeyClarify\n\n"
                   "אחרי האישור צריך לסגור ולפתוח מחדש את KeyClarify.")


# ---------- תחזוקה כל דקה ----------

def every_minute():
    def tick():
        refresh_sources()
        if tap:
            Quartz.CGEventTapEnable(tap, True)
        if time.monotonic() - last_key_time > FORGET_SECONDS:
            with lock:
                reset_typed()
    while True:
        time.sleep(60)
        AppHelper.callAfter(tick)


# ---------- התראה חזותית: אייקון מוגדל שקופץ בהחלפת שפה (לחרשים וכבדי שמיעה) ----------
visual_enabled = True
shown_iso = None
shown_app = None          # התוכנה שהייתה בחזית בבדיקה הקודמת
app_changed_at = 0.0      # מתי התחלפה התוכנה בחזית לאחרונה
_panel = None
_badge_gen = 0
POLL_SECONDS = 0.25


def lang_display_name(iso):
    native = str(NSLocale.localeWithLocaleIdentifier_(iso).localizedStringForLanguageCode_(iso) or iso)
    if iso != "he" and any("֐" <= ch <= "ࣿ" for ch in native):
        native = str(NSLocale.localeWithLocaleIdentifier_("en").localizedStringForLanguageCode_(iso) or iso)
    return native[:1].upper() + native[1:]


def _nsimage(img, points):
    import io
    buf = io.BytesIO()
    img.save(buf, "PNG")
    data = buf.getvalue()
    ns = NSImage.alloc().initWithData_(NSData.dataWithBytes_length_(data, len(data)))
    ns.setSize_((points, points))  # תמונה ברזולוציה כפולה - חדה במסכי Retina
    return ns


def show_badge(iso):
    """מציג את האייקון המוגדל מתחת לשורת התפריטים, בלי לגנוב את המקלדת. ב-thread הראשי"""
    global _panel, _badge_gen
    size = 132
    frame = NSScreen.mainScreen().visibleFrame()
    x = frame.origin.x + frame.size.width - size - 16
    y = frame.origin.y + frame.size.height - size - 8
    if _panel is None:
        _panel = NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(x, y, size, size), 1 << 7, 2, False)  # Borderless + NonactivatingPanel
        _panel.setOpaque_(False)
        _panel.setBackgroundColor_(NSColor.clearColor())
        _panel.setHasShadow_(True)
        _panel.setLevel_(25)                     # מעל חלונות רגילים (status level)
        _panel.setIgnoresMouseEvents_(True)
        _panel.setCollectionBehavior_((1 << 0) | (1 << 4) | (1 << 8))  # כל השולחנות, גם במסך מלא
        _panel.setContentView_(NSImageView.alloc().initWithFrame_(NSMakeRect(0, 0, size, size)))
    _panel.setFrame_display_(NSMakeRect(x, y, size, size), True)
    _panel.contentView().setImage_(_nsimage(make_badge(iso, lang_display_name(iso), 2), size))
    _panel.orderFrontRegardless()
    _badge_gen += 1
    gen = _badge_gen
    AppHelper.callLater(BADGE_SECONDS, lambda: gen == _badge_gen and _panel.orderOut_(None))


def poll_language():
    """בודק אם שפת המקלדת התחלפה (קיצור מקלדת, מעבר חלון או תיקון) ומעדכן את האייקון"""
    global shown_iso, last_iso, shown_app, app_changed_at
    try:
        _, iso = current_source()
        app = NSWorkspace.sharedWorkspace().frontmostApplication()
        pid = app.processIdentifier() if app else None
        if pid != shown_app:
            shown_app, app_changed_at = pid, time.monotonic()
        app_changed = time.monotonic() - app_changed_at < WINDOW_SETTLE_SECONDS  # התוכנה החדשה מקבלת שפה רק אחרי רגע
        if iso and iso != shown_iso:
            first = shown_iso is None
            shown_iso = iso
            if tray_icon:
                tray_icon.icon = make_lang_icon(iso, enabled)
            # בעלייה מודיעים פעם אחת. מעבר לתוכנה אחרת - בלי קול; אם יקלידו, התו הראשון עדיין יודיע
            if first or not app_changed:
                # השפה התחלפה: מיד הצליל/הקול שנבחר (אלא אם כבר הודענו, למשל אחרי תיקון)
                if enabled and iso != last_iso:
                    announce(iso)
                last_iso = iso
                if enabled and visual_enabled:
                    show_badge(iso)
            else:
                last_iso = None  # כדי שהתו הראשון או החלפת שפה בתוכנה החדשה כן יודיעו
    except Exception:
        pass
    AppHelper.callLater(POLL_SECONDS, poll_language)


def toggle_visual(icon, item):
    global visual_enabled
    visual_enabled = not visual_enabled
    save_settings()


# ---------- אייקון ותפריט ----------
tray_icon = None


def update_icon(icon):
    if shown_iso:
        icon.icon = make_lang_icon(shown_iso, enabled)  # האייקון מראה את השפה הנוכחית
    else:
        icon.icon = make_icon(enabled)
    icon.title = "KeyClarify: פועל" if enabled else "KeyClarify: כבוי"
    try:
        icon.update_menu()
    except Exception:
        pass


def toggle(icon, item=None):
    global enabled, last_iso
    enabled = not enabled
    last_iso = None
    update_icon(icon)


def set_mode(new_mode):
    def handler(icon, item):
        global mode
        mode = new_mode
        save_settings()
    return handler


def toggle_fix(icon, item):
    global fix_enabled
    fix_enabled = not fix_enabled
    save_settings()


_lock_file = None


def already_running():
    global _lock_file
    os.makedirs(DATA_DIR, exist_ok=True)
    _lock_file = open(os.path.join(DATA_DIR, ".lock"), "w")
    try:
        fcntl.flock(_lock_file, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return False
    except OSError:
        return True


def on_start(icon):
    icon.visible = True
    threading.Thread(target=prepare_voices, daemon=True).start()
    AppHelper.callAfter(poll_language)
    if not tap:
        message(PERMISSION_HELP)


def main():
    global mode, fix_enabled, visual_enabled, tray_icon
    migrate_old_data()  # לפני כל כתיבה לתיקייה החדשה
    if already_running():
        return
    # העדפות שגרסאות ישנות שמרו תחת המזהה הקודם - כבר לא בשימוש
    subprocess.run(["/usr/bin/defaults", "delete", f"com.{OLD_DIR_NAME.lower()}.app"], capture_output=True)
    install_crash_logging()  # שגיאות נרשמות ביומן במקום להיעלם בשקט
    settings = load_settings()
    mode, fix_enabled = settings.get("mode", "speech"), settings.get("fix", True)
    visual_enabled = settings.get("visual", True)
    refresh_sources()
    request_permissions()
    install_tap()
    log(f"start: mode={mode} fix={fix_enabled} visual={visual_enabled} "
        f"tap={bool(tap)} keyboards={[s['iso'] for s in sources]}")
    threading.Thread(target=every_minute, daemon=True).start()
    menu = pystray.Menu(
        pystray.MenuItem(FREE_TEXT, None, enabled=False),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("פועל", toggle, checked=lambda item: enabled, default=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("צפצוף", set_mode("sound"), checked=lambda item: mode == "sound", radio=True),
        pystray.MenuItem("להגיד את שם השפה", set_mode("speech"), checked=lambda item: mode == "speech", radio=True),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem("תיקון גיבריש (Shift פעמיים)", toggle_fix, checked=lambda item: fix_enabled),
        pystray.MenuItem("התראה חזותית (אייקון מוגדל בהחלפת שפה)", toggle_visual,
                         checked=lambda item: visual_enabled),
        pystray.MenuItem("הרשאות מערכת…", open_permissions, visible=lambda item: not tap),
        pystray.Menu.SEPARATOR,
        pystray.MenuItem(f"KeyClarify {VERSION}  © 2026", None, enabled=False),
        pystray.MenuItem("יציאה", lambda icon, item: (log("exit: user chose Exit"), icon.stop())),
    )
    tray_icon = pystray.Icon("KeyClarify", make_icon(True), "KeyClarify", menu)
    update_icon(tray_icon)
    tray_icon.run(setup=on_start)


if __name__ == "__main__":
    if sys.platform != "darwin":
        sys.exit("This is the Mac version. On Windows run keyclarify.py")
    main()
