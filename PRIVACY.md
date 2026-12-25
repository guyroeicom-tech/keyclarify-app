# מדיניות פרטיות – KeyClarify

**עדכון אחרון:** 25 בדצמבר 2026
**גרסת תוכנה:** 1.5.0 (בחינם לכולם)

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
| ההגדרות שלך (צפצוף/דיבור, תיקון גיבריש פועל/כבוי) | `%APPDATA%\TypeSaver\settings.json` | כדי לזכור את הבחירות שלך |
| יומן טכני קצר (גרסה, הגדרות שנטענו, תקלות) - **בלי הקשות ובלי טקסט** | `%APPDATA%\TypeSaver\typesaver.log` | לאבחון תקלות. נשאר במחשב שלך |
| הקלטות קוליות של שמות השפות | `%APPDATA%\TypeSaver\voices` | נוצרות במחשב שלך באמצעות הקולות של Windows |

התיקייה עדיין נקראת `TypeSaver`, השם הקודם של התוכנה, כדי שמי שכבר התקין ישמור את ההגדרות שלו. ב-Mac: `~/Library/Application Support/TypeSaver`.

**אם התקנת גרסה קודמת (עד 1.4.3):** ייתכן שנשארו במחשב שלך תאריך ההפעלה הראשונה (גם ברישום `HKEY_CURRENT_USER\Software\TypeSaver`, וב-Mac בהעדפות `com.typesaver.app`), מפתח רישיון אם הפעלת, ואם הצהרת על "רישיון נגישות" רק תאריך ההצהרה, **בלי שום פרט על המוגבלות**. הפרטים האלה נשמרו רק במחשב שלך, מעולם לא נשלחו אלינו, והגרסה החדשה כבר לא משתמשת בהם.

## 4. התוכנה בחינם לכולם
KeyClarify בחינם לכל אחד: בלי תקופת ניסיון, בלי רישיון, בלי הרשמה ובלי תשלום. לכן אנחנו לא מבקשים ממך שום פרט אישי: לא שם, לא מייל ולא פרטי תשלום.

## 5. אינטרנט וצדדים שלישיים
התוכנה עצמה **לא שולחת שום מידע** לאינטרנט, לא מכילה פרסומות, לא מכילה כלי מעקב או סטטיסטיקה (אנליטיקס) ולא בודקת עדכונים. אם נוסיף אי פעם תכונה שמתחברת לאינטרנט, נעדכן את המדיניות הזו לפני כן ונבקש את הסכמתך.

## 6. מחיקת המידע
כדי להסיר את כל מה שהתוכנה שמרה: סגור את KeyClarify (קליק ימני על האייקון ← יציאה), מחק את התיקייה `%APPDATA%\TypeSaver`, ואם התקנת גרסה קודמת גם את המפתח `HKEY_CURRENT_USER\Software\TypeSaver` ברישום. ב-Mac: מחק את `~/Library/Application Support/TypeSaver`, ואם התקנת גרסה קודמת הרץ `defaults delete com.typesaver.app`.

## 7. ילדים
התוכנה לא אוספת מידע מאף אחד, כולל ילדים.

## 8. שינויים במדיניות
אם המדיניות תשתנה, נפרסם את הגרסה החדשה באתר ונעדכן את התאריך בראש העמוד.

## 9. יצירת קשר
שאלות על פרטיות: **[support@keyclarify.app]**

---

# Privacy Policy – KeyClarify

**Last updated:** December 25, 2026
**Software version:** 1.5.0 (free for everyone)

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
| Your settings (beep/speech, gibberish fix on/off) | `%APPDATA%\TypeSaver\settings.json` | To remember your choices |
| Short technical log (version, loaded settings, errors) - **no keystrokes, no text** | `%APPDATA%\TypeSaver\typesaver.log` | Troubleshooting. Stays on your computer |
| Spoken language-name recordings | `%APPDATA%\TypeSaver\voices` | Created locally with Windows' built-in voices |

The folder keeps the old name `TypeSaver` so existing users keep their settings. On Mac: `~/Library/Application Support/TypeSaver`.

**If you installed an earlier version (up to 1.4.3):** your computer may still hold the first-launch date (also in `HKEY_CURRENT_USER\Software\TypeSaver`, and on Mac in the `com.typesaver.app` preferences), a license key if you activated one, and, if you declared the accessibility license, only the date of that declaration, **with no detail about any disability**. These stayed on your computer only, were never sent to us, and the new version no longer uses them.

## 4. Free for everyone
KeyClarify is free for everyone: no trial, no license, no sign-up and no payment. So we ask you for no personal details at all: no name, no email and no payment details.

## 5. Internet and third parties
The software itself **sends no data** over the internet. It contains no ads, no tracking or analytics, and does not check for updates. If we ever add an online feature, we will update this policy first and ask for your consent.

## 6. Deleting your data
Exit KeyClarify (right-click the tray icon → Exit), then delete the `%APPDATA%\TypeSaver` folder and, if you installed an earlier version, the `HKEY_CURRENT_USER\Software\TypeSaver` registry key. On Mac delete `~/Library/Application Support/TypeSaver` and, after an earlier version, run `defaults delete com.typesaver.app`.

## 7. Children
The software collects no data from anyone, including children.

## 8. Changes
If this policy changes, we will publish the new version on our website and update the date above.

## 9. Contact
Privacy questions: **[support@keyclarify.app]**
