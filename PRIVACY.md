# מדיניות פרטיות – KeyClarify

**עדכון אחרון:** 26 בדצמבר 2026
**גרסת תוכנה:** 1.6.0 (בחינם לכולם)

## בקצרה
**KeyClarify לא אוספת, לא שומרת ולא שולחת את מה שאתה מקליד.** התוכנה לא מתחברת לאינטרנט בכלל, וכל מה שהיא עושה קורה במחשב שלך בלבד.

## 1. מה התוכנה עושה עם ההקלדה שלך
כדי לזהות את שפת ההקלדה ולתקן טקסט שהוקלד בשפה הלא נכונה, KeyClarify קוראת את לחיצות המקלדת בזמן שאתה מקליד. לגבי ההקשות האלה:
- **הן נשמרות בזיכרון בלבד**, ורק ההקשות מאז ההפסקה האחרונה בהקלדה. כך אפשר לתקן אותן בלחיצה כפולה על Shift.
- **הן נמחקות אוטומטית** אחרי דקה בלי הקלדה, כשעוברים לחלון אחר, בלחיצת עכבר, ב-Enter או בתזוזת הסמן.
- **הן לעולם לא נכתבות לדיסק**, לא נשמרות ביומן ולא נשלחות לשום מקום.

## 2. הלוח (Clipboard)
רק כשאתה מסמן טקסט ולוחץ פעמיים על Shift, התוכנה מעתיקה את הטקסט המסומן כדי להמיר אותו, ומיד מחזירה ללוח את מה שהיה בו קודם. אם בלוח יש תמונה או קובץ, התוכנה לא נוגעת בו. שים לב: אם הפעלת ב-Windows את היסטוריית הלוח (Win+V), Windows עשויה לשמור שם את הטקסט שהועתק. זו התנהגות של Windows ולא של KeyClarify.

## 3. מה נשמר במחשב שלך
התוכנה שומרת רק את הפרטים הבאים, ורק במחשב שלך:

| מה | איפה | למה |
|---|---|---|
| ההגדרות שלך (צפצוף/דיבור, תיקון גיבריש פועל/כבוי) | `%APPDATA%\KeyClarify\settings.json` | כדי לזכור את הבחירות שלך |
| יומן טכני קצר (גרסה, הגדרות שנטענו, תקלות) - **בלי הקשות ובלי טקסט** | `%APPDATA%\KeyClarify\keyclarify.log` | לאבחון תקלות. נשאר במחשב שלך |
| הקלטות קוליות של שמות השפות | `%APPDATA%\KeyClarify\voices` | נוצרות במחשב שלך באמצעות הקולות של Windows |

ב-Mac: `~/Library/Application Support/KeyClarify`.

**אם התקנת גרסה קודמת:** ההגדרות שלך עוברות אוטומטית לתיקייה החדשה, ונתונים ישנים שכבר לא בשימוש נמחקים מהמחשב. הם תמיד נשמרו רק אצלך, ומעולם לא נשלחו אלינו. בהצהרה על רישיון נגישות לא נשמר אף פעם שום פרט על המוגבלות.

## 4. התוכנה בחינם לכולם
KeyClarify בחינם לכל אחד: בלי תקופת ניסיון, בלי רישיון, בלי הרשמה ובלי תשלום. לכן אנחנו לא מבקשים ממך שום פרט אישי: לא שם, לא מייל ולא פרטי תשלום.

## 5. אינטרנט וצדדים שלישיים
התוכנה עצמה **לא שולחת שום מידע** לאינטרנט, לא מכילה פרסומות, לא מכילה כלי מעקב או סטטיסטיקה (אנליטיקס) ולא בודקת עדכונים. אם נוסיף אי פעם תכונה שמתחברת לאינטרנט, נעדכן את המדיניות הזו לפני כן ונבקש את הסכמתך.

**האתר של KeyClarify** (לא התוכנה) מתארח ב-GitHub Pages וטוען גופנים מ-Google Fonts. כמו כל אתר, השרתים שלהם רואים את כתובת ה-IP של הדפדפן שלך כשאתה גולש בו. לנו אין גישה למידע הזה, ובאתר אין עוגיות, אנליטיקס או כלי מעקב. אם בוחרים שפה בתפריט השפות של האתר, הדפדפן זוכר את הבחירה אצלך בלבד (localStorage), והיא לא נשלחת לשום מקום.

## 6. מחיקת המידע
כדי להסיר את כל מה שהתוכנה שמרה: סגור את KeyClarify (קליק ימני על האייקון ← יציאה), מחק את התיקייה `%APPDATA%\KeyClarify`. ב-Mac: מחק את `~/Library/Application Support/KeyClarify`.

## 7. ילדים
התוכנה לא אוספת מידע מאף אחד, כולל ילדים.

## 8. שינויים במדיניות
אם המדיניות תשתנה, נפרסם את הגרסה החדשה באתר ונעדכן את התאריך בראש העמוד.

## 9. יצירת קשר
שאלות על פרטיות: **[support@keyclarify.app]**

---

# Privacy Policy – KeyClarify

**Last updated:** December 26, 2026
**Software version:** 1.6.0 (free for everyone)

## In short
**KeyClarify does not collect, store or send what you type.** The software never connects to the internet. Everything it does happens on your computer only.

## 1. What the software does with your typing
To detect your typing language and fix text typed in the wrong layout, KeyClarify reads keystrokes as you type. These keystrokes:
- **are kept in memory only**, and only those since your last pause in typing, so they can be fixed with a double Shift press;
- **are erased automatically** after one minute without typing, or when you switch windows, click the mouse, press Enter or move the cursor;
- **are never written to disk, logged or sent anywhere.**

## 2. Clipboard
Only when you select text and double-press Shift, KeyClarify copies the selected text to convert it, then immediately restores your previous clipboard content. If the clipboard holds an image or file, KeyClarify leaves it untouched. Note: if Windows clipboard history (Win+V) is enabled, Windows may keep the copied text there. That is Windows behavior, not KeyClarify's.

## 3. What is stored on your computer
| What | Where | Why |
|---|---|---|
| Your settings (beep/speech, gibberish fix on/off) | `%APPDATA%\KeyClarify\settings.json` | To remember your choices |
| Short technical log (version, loaded settings, errors) - **no keystrokes, no text** | `%APPDATA%\KeyClarify\keyclarify.log` | Troubleshooting. Stays on your computer |
| Spoken language-name recordings | `%APPDATA%\KeyClarify\voices` | Created locally with Windows' built-in voices |

On Mac: `~/Library/Application Support/KeyClarify`.

**If you installed an earlier version:** your settings move automatically to the new folder, and old data that is no longer used is deleted from your computer. It always stayed on your computer only and was never sent to us. The accessibility-license declaration never stored any detail about a disability.

## 4. Free for everyone
KeyClarify is free for everyone: no trial, no license, no sign-up and no payment. So we ask you for no personal details at all: no name, no email and no payment details.

## 5. Internet and third parties
The software itself **sends no data** over the internet. It contains no ads, no tracking or analytics, and does not check for updates. If we ever add an online feature, we will update this policy first and ask for your consent.

**The KeyClarify website** (not the software) is hosted on GitHub Pages and loads fonts from Google Fonts. Like any website, their servers see your browser's IP address when you visit. We have no access to that data, and the site has no cookies, analytics or trackers. If you pick a language in the site's language menu, your browser remembers that choice locally (localStorage); it is never sent anywhere.

## 6. Deleting your data
Exit KeyClarify (right-click the tray icon → Exit), then delete the `%APPDATA%\KeyClarify` folder. On Mac delete `~/Library/Application Support/KeyClarify`.

## 7. Children
The software collects no data from anyone, including children.

## 8. Changes
If this policy changes, we will publish the new version on our website and update the date above.

## 9. Contact
Privacy questions: **[support@keyclarify.app]**
