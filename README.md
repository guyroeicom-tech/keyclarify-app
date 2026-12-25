# KeyClarify

[![KeyClarify: Typed in the wrong language? Fixed. Noa presents KeyClarify, made as a gift to the community, free for everyone. Click to open the site](docs/keyclarify.png)](https://guyroeicom-tech.github.io/keyclarify/)

אומר לך באיזו שפה המקלדת כבר בתו הראשון, ומתקן גיבריש (akuo ← שלום) בלחיצה כפולה על Shift.
ל-Windows ול-Mac, בחינם לכולם, בלי חיבור לאינטרנט. מה שמקלידים לא נשמר ולא נשלח לשום מקום (ראו [PRIVACY.md](PRIVACY.md)).

**הורדה:** https://guyroeicom-tech.github.io/keyclarify/

## התראה חזותית
בהחלפת שפה קופץ ליד השעון אייקון גדול בצבע השפה, גם בשביל חרשים וכבדי שמיעה (צילום מסך מ-Mac):

![אייקון ירוק גדול עם הכיתוב עב ו"עברית" בפינה העליונה של מסך Mac](docs/visual-alert-mac.png)

## הרצה מהקוד
- Windows: `pip install pystray pillow pywin32` ואז `pythonw keyclarify.py`. בנייה: `bash windows/build_windows.sh`
- Mac: `bash mac/build_mac.sh`
- בדיקה (Windows): `python test_windows.py`

## רישיון
קוד פתוח, ברישיון [MIT](LICENSE).

## Code signing policy
הקבצים להורדה נבנים אוטומטית ב-GitHub Actions מהקוד שב-repo הזה (`windows/build_windows.sh`, `mac/build_mac.sh`).
אנחנו מבקשים חתימה דיגיטלית חינמית ל-Windows מ-[SignPath Foundation](https://signpath.org/). עד שתאושר, הקבצים לא חתומים.

| תפקיד | מי |
|---|---|
| כותבים ובודקים (Committers and reviewers) | [guyroeicom-tech](https://github.com/guyroeicom-tech) |
| מאשרים (Approvers) | [guyroeicom-tech](https://github.com/guyroeicom-tech) |

**פרטיות:** התוכנה לא מעבירה שום מידע למערכות אחרות ברשת, אלא אם המשתמש או מי שמתקין או מפעיל אותה ביקשו זאת במפורש. ראו [PRIVACY.md](PRIVACY.md).

*This program will not transfer any information to other networked systems unless specifically requested by the user or the person installing or operating it.*
