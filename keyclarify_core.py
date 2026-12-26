# keyclarify_core.py - הקוד המשותף ל-KeyClarify ב-Windows וב-Mac.
# © 2026 KeyClarify. MIT License (see LICENSE).
# כל שינוי כאן (צלילים, אייקון, הגדרות) חל על שתי הגרסאות.
import json
import os
import sys
import zlib

from PIL import Image, ImageDraw, ImageFont

VERSION = "1.6.0"

# ---------- הגדרות התנהגות ----------
ANNOUNCE_IDLE_SECONDS = 60.0     # אחרי כמה שניות בלי הקלדה התו הבא שוב מודיע על השפה (תזכורת)
TYPING_PAUSE_SECONDS = 10.0      # תיקון גיבריש מתקן רק את מה שהוקלד מאז הפסקה כזו (כדי לא למחוק פסקה שלמה)
# בהחלפת שפה (קיצור מקלדת) ההתראה נשמעת מיד, בלי לחכות להקלדה
WINDOW_SETTLE_SECONDS = 1.5      # אחרי מעבר חלון/פתיחת תוכנה: החלפת שפה בזמן הזה שקטה (החלון החדש רק מקבל את השפה שלו)
DOUBLE_SHIFT_SECONDS = 0.4       # כמה מהר צריך ללחוץ פעמיים על Shift לתיקון גיבריש
FORGET_SECONDS = 60              # פרטיות: הקשות ישנות נמחקות מהזיכרון אחרי דקה
# צלילים: רשימה של (תדר Hz, משך ms) לפי קוד שפה (ISO). תדר 0 = שקט.
# אנגלית: 2 צפצופים. כל שפה אחרת: צפצוף אחד (עברית נמוך, לשאר השפות גובה משלהן).
TONES = {
    "he": [(350, 150)],                          # עברית: צפצוף אחד נמוך
    "en": [(1000, 90), (0, 90), (1000, 90)],     # אנגלית: שני צפצופים
}
# אם רוצים שהקול יגיד מילה אחרת לשפה מסוימת (ברירת מחדל: שם השפה בשפה עצמה)
SPOKEN_NAMES = {}                # לדוגמה: {"en": "אנגלית"}

def data_dir():
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
    elif sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    else:
        base = os.path.expanduser("~/.config")
    return os.path.join(base, "KeyClarify")


OLD_DIR_NAME = "TypeSaver"       # השם הקודם של התוכנה (עד 1.5.0). רק כדי להעביר הגדרות של מי שכבר התקין
OLD_KEYS = ("license", "accessibility", "first_run")


# טקסטים בתפריט, בשפת מערכת ההפעלה. שפה שלא ברשימה מקבלת אנגלית
UI_TEXT = {
    "he": {"free": "חינם לכולם ♥", "on": "פועל", "off": "כבוי", "beep": "צפצוף", "speak": "להגיד את שם השפה",
           "fix": "תיקון גיבריש (Shift פעמיים)", "visual": "התראה חזותית (אייקון מוגדל בהחלפת שפה)",
           "perms": "הרשאות מערכת…", "exit": "יציאה",
           "perm_help": "כדי ש-KeyClarify יעבוד צריך לאשר לו שתי הרשאות:\n\n"
                        "הגדרות המערכת ← פרטיות ואבטחה ←\n"
                        "1. ניטור קלט (Input Monitoring) - להפעיל את KeyClarify\n"
                        "2. נגישות (Accessibility) - להפעיל את KeyClarify\n\n"
                        "אחרי האישור צריך לסגור ולפתוח מחדש את KeyClarify."},
    "en": {"free": "Free for everyone ♥", "on": "On", "off": "Off", "beep": "Beep", "speak": "Say the language name",
           "fix": "Gibberish fix (Shift twice)", "visual": "Visual alert (large icon on language switch)",
           "perms": "System permissions…", "exit": "Exit",
           "perm_help": "KeyClarify needs two permissions to work:\n\n"
                        "System Settings → Privacy & Security →\n"
                        "1. Input Monitoring - turn on KeyClarify\n"
                        "2. Accessibility - turn on KeyClarify\n\n"
                        "After allowing them, quit and reopen KeyClarify."},
    "ar": {"free": "مجاني للجميع ♥", "on": "يعمل", "off": "متوقف", "beep": "صفّارة", "speak": "قول اسم اللغة",
           "fix": "تصليح النص (Shift مرتين)", "visual": "تنبيه مرئي (رمز كبير عند تغيير اللغة)",
           "perms": "صلاحيات النظام…", "exit": "خروج",
           "perm_help": "يحتاج KeyClarify إلى صلاحيتين ليعمل:\n\n"
                        "إعدادات النظام ← الخصوصية والأمان ←\n"
                        "1. مراقبة الإدخال (Input Monitoring) - فعّل KeyClarify\n"
                        "2. إمكانية الوصول (Accessibility) - فعّل KeyClarify\n\n"
                        "بعد السماح، أغلق KeyClarify وافتحه من جديد."},
    "ru": {"free": "Бесплатно для всех ♥", "on": "Включено", "off": "Выключено", "beep": "Сигнал",
           "speak": "Называть язык голосом", "fix": "Исправление раскладки (Shift дважды)",
           "visual": "Визуальное оповещение (крупный значок при смене языка)",
           "perms": "Системные разрешения…", "exit": "Выход",
           "perm_help": "Для работы KeyClarify нужны два разрешения:\n\n"
                        "Системные настройки → Конфиденциальность и безопасность →\n"
                        "1. Мониторинг ввода (Input Monitoring) - включите KeyClarify\n"
                        "2. Универсальный доступ (Accessibility) - включите KeyClarify\n\n"
                        "После этого закройте и снова откройте KeyClarify."},
    "es": {"free": "Gratis para todos ♥", "on": "Activado", "off": "Desactivado", "beep": "Pitido",
           "speak": "Decir el nombre del idioma", "fix": "Corrección de texto (Shift dos veces)",
           "visual": "Aviso visual (icono grande al cambiar de idioma)",
           "perms": "Permisos del sistema…", "exit": "Salir",
           "perm_help": "KeyClarify necesita dos permisos para funcionar:\n\n"
                        "Ajustes del Sistema → Privacidad y seguridad →\n"
                        "1. Monitorización de entrada (Input Monitoring) - activa KeyClarify\n"
                        "2. Accesibilidad (Accessibility) - activa KeyClarify\n\n"
                        "Después, cierra y vuelve a abrir KeyClarify."},
}


def ui_text(lang_code):
    """הטקסטים לתפריט לפי קוד שפת המערכת (he, en-US, ar_SA...). iw הוא הקוד הישן של עברית"""
    code = (lang_code or "").replace("_", "-").split("-")[0].lower()
    return UI_TEXT.get("he" if code == "iw" else code, UI_TEXT["en"])

DATA_DIR = data_dir()
SETTINGS_FILE = os.path.join(DATA_DIR, "settings.json")
VOICES_DIR = os.path.join(DATA_DIR, "voices")


BACKUP_FILE = os.path.join(DATA_DIR, "settings.backup.json")
LOG_FILE = os.path.join(DATA_DIR, "keyclarify.log")


def migrate_old_data(data=None):
    """מעביר את תיקיית ההגדרות מהשם הקודם לחדש, פעם אחת. מחזיר True אם הועבר משהו"""
    data = data or DATA_DIR
    old = os.path.join(os.path.dirname(data), OLD_DIR_NAME)
    if not os.path.isdir(old) or os.path.exists(data):
        return False
    import glob
    import shutil
    try:
        os.replace(old, data)
        for f in glob.glob(os.path.join(data, OLD_DIR_NAME.lower() + ".log*")):
            os.remove(f)  # היומן הישן לא נחוץ
    except OSError:  # גרסה ישנה עדיין פתוחה ונועלת קבצים: מעתיקים רק את ההגדרות
        os.makedirs(data, exist_ok=True)
        for name in ("settings.json", "settings.backup.json"):
            if os.path.exists(os.path.join(old, name)):
                shutil.copy2(os.path.join(old, name), os.path.join(data, name))
    for name in ("settings.json", "settings.backup.json"):  # רישיון, הצהרה ותאריך ניסיון כבר לא בשימוש
        path = os.path.join(data, name)
        settings = _read_json(path)
        if settings:
            for key in OLD_KEYS:
                settings.pop(key, None)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(settings, f, ensure_ascii=False)
    return True


def log(message):
    """יומן טכני קצר לאבחון תקלות. לעולם לא נכתבות אליו הקשות או טקסט שהוקלד"""
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        if os.path.exists(LOG_FILE) and os.path.getsize(LOG_FILE) > 100_000:
            os.replace(LOG_FILE, LOG_FILE + ".old")
        import time
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')}  {VERSION}  {message}\n")
    except OSError:
        pass


def install_crash_logging():
    """כל שגיאה לא צפויה (בכל thread, וגם בספריית האייקון) נרשמת ביומן במקום להיעלם בשקט"""
    import logging
    import threading
    import traceback

    def log_exc(exc_type, exc, tb):
        log("ERROR: " + "".join(traceback.format_exception(exc_type, exc, tb))[-2000:])
    sys.excepthook = log_exc
    threading.excepthook = lambda a: log_exc(a.exc_type, a.exc_value, a.exc_traceback)

    class _ToLog(logging.Handler):
        def emit(self, record):
            log(f"{record.name}: {self.format(record)}")
    handler = _ToLog(level=logging.WARNING)
    handler.setFormatter(logging.Formatter("%(message)s"))
    logging.getLogger().addHandler(handler)


def _read_json(path):
    """קורא קובץ הגדרות. מנסה שוב כמה פעמים, כי בהפעלת המחשב אנטי-וירוס נועל קבצים לרגע"""
    import time
    for attempt in range(10):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, dict) else None
        except FileNotFoundError:
            return None
        except ValueError:
            return None          # קובץ פגום
        except OSError as e:     # נעול זמנית
            if attempt == 9:
                log(f"settings read failed: {e}")
            time.sleep(0.3)
    return None


def load_settings():
    data = _read_json(SETTINGS_FILE)
    if data and not os.path.exists(BACKUP_FILE):
        try:  # יוצרים גיבוי מהקובץ התקין, כדי שההגנה תעבוד כבר מעכשיו
            with open(BACKUP_FILE, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False)
        except OSError:
            pass
    if data is None:
        data = _read_json(BACKUP_FILE)  # הקובץ הראשי חסר/פגום/נעול - משתמשים בגיבוי
        if data is not None:
            log("settings restored from backup")
    return data or {}


def save_settings(**values):
    data = load_settings()
    data.update(values)
    text = json.dumps(data, ensure_ascii=False)
    try:
        os.makedirs(DATA_DIR, exist_ok=True)
        for path in (SETTINGS_FILE, BACKUP_FILE):
            tmp = path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:   # כותבים לקובץ זמני ואז מחליפים -
                f.write(text)                              # כך הקובץ אף פעם לא נשאר חצי כתוב
            os.replace(tmp, path)
    except OSError as e:
        log(f"settings save failed: {e}")


def tone_for(iso):
    if iso in TONES:
        return TONES[iso]
    f = 450 + zlib.crc32((iso or "?").encode()) % 900  # צפצוף אחד, בגובה קבוע ושונה לכל שפה
    return [(f, 150)]


# ---------- התראה חזותית (לחרשים וכבדי שמיעה) ----------
BADGE_SECONDS = 1.5              # כמה זמן האייקון המוגדל מוצג בהחלפת שפה
# לכל שפה: (תווית קצרה, צבע). לשפות שלא ברשימה: קוד השפה וצבע אוטומטי.
LANG_STYLE = {
    "he": ("עב", (34, 160, 80)),     # ירוק
    "en": ("EN", (37, 99, 235)),     # כחול
}


def _rtl(text):
    import unicodedata
    return any(unicodedata.bidirectional(c) in ("R", "AL") for c in text)


def _visual(text):
    """Pillow בלי ספריית raqm מצייר עברית הפוך - הופכים מראש"""
    from PIL import features
    return text[::-1] if _rtl(text) and not features.check("raqm") else text


def _font(size):
    for name in ("arial.ttf", "Arial.ttf", "ArialHB.ttc", "Arial Unicode.ttf",
                 "/System/Library/Fonts/Supplemental/Arial Unicode.ttf", "/System/Library/Fonts/ArialHB.ttc",
                 "DejaVuSans.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def lang_style(iso):
    if iso in LANG_STYLE:
        return LANG_STYLE[iso]
    import colorsys
    hue = (zlib.crc32((iso or "?").encode()) % 360) / 360
    r, g, b = colorsys.hsv_to_rgb(hue, 0.65, 0.75)
    return (iso or "?").upper()[:2], (int(r * 255), int(g * 255), int(b * 255))


def make_lang_icon(iso, on=True):
    """אייקון לשעון/לשורת התפריטים: עיגול בצבע השפה עם התווית שלה"""
    label, color = lang_style(iso)
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((1, 1, 63, 63), fill=color if on else (130, 130, 130))
    d.text((32, 34), _visual(label), font=_font(30 if len(label) > 1 else 40), fill="white", anchor="mm")
    return img


def make_badge(iso, name, scale=1):
    """האייקון המוגדל שקופץ בהחלפת שפה. name = שם השפה לכיתוב התחתון"""
    label, color = lang_style(iso)
    s = 132 * scale
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, s - 1, s - 1), radius=28 * scale, fill=color + (240,))
    d.text((s // 2, int(s * 0.42)), _visual(label), font=_font(56 * scale), fill="white", anchor="mm")
    d.text((s // 2, int(s * 0.80)), _visual(name or label), font=_font(17 * scale), fill=(255, 255, 255, 230),
           anchor="mm")
    return img


def make_icon(on):
    # עיגול ירוק כשפועל, אפור כשכבוי, עם האות K של KeyClarify
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.ellipse((2, 2, 62, 62), fill=(34, 160, 80) if on else (130, 130, 130))
    font = None
    for name in ("arial.ttf", "Arial.ttf", "Helvetica.ttc", "DejaVuSans.ttf"):
        try:
            font = ImageFont.truetype(name, 40)
            break
        except OSError:
            pass
    d.text((32, 33), "K", font=font or ImageFont.load_default(), fill="white", anchor="mm")
    return img
