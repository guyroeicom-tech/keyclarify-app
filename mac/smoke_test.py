# בדיקה אוטומטית לגרסת ה-Mac: רצה על Mac אמיתי (GitHub Actions) לפני כל בנייה.
# בודקת את החלקים שלא דורשים הרשאות: זיהוי מקלדות, המרת מקשים, צלילים, קולות.
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import keyclarify_core as core  # noqa: E402
import keyclarify_mac as m  # noqa: E402

ok = True


def check(name, cond, detail=""):
    global ok
    print(("PASS " if cond else "FAIL ") + name, detail)
    ok &= bool(cond)


m.refresh_sources()
sid, iso = m.current_source()
check("current keyboard detected", sid and iso, f"{sid} / {iso}")
check("keyboard list", m.sources, [s["id"] for s in m.sources])

us = next((s["id"] for s in m.sources if s["iso"] == "en"), sid)
check("US key 0 = 'a'", m.key_char(0, False, False, us) == "a", repr(m.key_char(0, False, False, us)))
check("US shift+key 0 = 'A'", m.key_char(0, True, False, us) == "A")

# טוענים את פריסת העברית גם אם היא לא מופעלת במחשב הזה
refs, arr = m._source_list({m._ns(m.kTISPropertyInputSourceID): "com.apple.keylayout.Hebrew"})
if not refs:
    flt = m.NSDictionary.dictionaryWithDictionary_({m._ns(m.kTISPropertyInputSourceID): "com.apple.keylayout.Hebrew"})
    a2 = m.carbon.TISCreateInputSourceList(m.objc.pyobjc_id(flt), True)
    refs = [m.cf.CFArrayGetValueAtIndex(a2, i) for i in range(m.cf.CFArrayGetCount(a2))] if a2 else []
he = m._source_info(refs[0]) if refs else None
check("Hebrew layout loaded", he and he["layout"], he and he["iso"])
if he:
    m.sources = [{"id": us, "iso": "en", "layout": m._layout_cache[us]}, he]
    typed = "".join(m.key_char(m.char_key(c, us)[0], False, False, he["id"]) for c in "akuo")
    check("akuo -> שלום (keystroke path)", typed == "שלום", typed)
    check("convert_text akuo -> שלום", m.convert_text("akuo", us, he["id"]) == "שלום")
    check("convert_text יקךךם -> hello", m.convert_text("יקךךם", he["id"], us) == "hello")
    check("guess source of 'akuo' is US", m.guess_source("akuo") == us)
    check("next source after US is Hebrew", m.next_source(us) == he["id"])

check("tone file created", os.path.getsize(m.tone_file("he")) > 1000)
voices = m._voices()
check("voices listed", voices, f"{len(voices)} voices, he: {[v for v, l in voices if l == 'he']}")
path = m.make_voice_file("en", voices)
check("English voice recorded", path and os.path.getsize(path) > 1000, path)
check("icon renders", core.make_icon(True).size == (64, 64))

# התראה חזותית: האייקון המוגדל מופיע ונעלם לבד
from AppKit import NSApplication  # noqa: E402
from Foundation import NSDate, NSRunLoop  # noqa: E402
import subprocess  # noqa: E402

NSApplication.sharedApplication()
check("Hebrew display name", m.lang_display_name("he") == "עברית", m.lang_display_name("he"))
check("lang icon renders", core.make_lang_icon("he").size == (64, 64))
m.show_badge("he")
NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(0.5))
check("badge visible", m._panel.isVisible())
subprocess.run(["screencapture", "-x", "badge_screen.png"])
NSRunLoop.currentRunLoop().runUntilDate_(NSDate.dateWithTimeIntervalSinceNow_(core.BADGE_SECONDS + 0.5))
check("badge hides by itself", not m._panel.isVisible())

# הלוח חוזר למה שהיה אחרי תיקון טקסט מסומן: כולל עיצוב, ולוח ריק נשאר ריק
pb = m.NSPasteboard.generalPasteboard()
html = m.NSData.dataWithBytes_length_(b"<b>x</b>", 8)


def fake_copy(*args, **kwargs):  # במקום Cmd+C אמיתי (שדורש הרשאות): "הטקסט המסומן" נכנס ללוח
    pb.clearContents()
    pb.setString_forType_("akuo", m.NSPasteboardTypeString)


m.press = fake_copy
pb.clearContents()
pb.setString_forType_("old", m.NSPasteboardTypeString)
pb.setData_forType_(html, m.NSPasteboardTypeHTML)
got = m.copy_selection()
check("selection copied", got == "akuo", repr(got))
check("clipboard text restored", pb.stringForType_(m.NSPasteboardTypeString) == "old")
check("clipboard formatting restored", pb.dataForType_(m.NSPasteboardTypeHTML) is not None)
pb.clearContents()
m.copy_selection()
check("empty clipboard stays empty", not list(pb.types() or []), list(pb.types() or []))

print("\nALL PASSED" if ok else "\nSOME CHECKS FAILED")
sys.exit(0 if ok else 1)
