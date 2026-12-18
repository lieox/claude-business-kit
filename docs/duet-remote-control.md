# Claude Duet מחובר למחשב

Claude Duet הוא האפליקציה הפרואקטיבית של אנתרופיק בטלפון. הוא רץ בענן ומכיר את המחברים (מייל, יומן) והזיכרון של החשבון ב-claude.ai, אבל **לא רואה את הקבצים, הסוכנים והכללים שבמחשב**. המדריך הזה מחבר אותו לסביבת Claude Code במחשב, כך שתשובה בטלפון מגיעה עם כל ההקשר של העסק, והקבצים לא עולים לענן.

נבנה ונבדק אצל ליאל במק ב-18.12.2026. בווינדוס עוד לא נבדק.

## לפני שמתחילים
- **מנוי בתשלום** (Pro, Max, Ultra או Team), בחיוב ממדינה נתמכת. ישראל נתמכת; אירופה, בריטניה ושווייץ עדיין לא. Duet משתמש באותה מכסה של המנוי, כולל עבודת הרקע שלו.
- **Claude Code מותקן ומחובר:** `claude --version`, ואם צריך `/login`.
- **תיקיית העבודה** שבה נמצאים ה-CLAUDE.md, הסוכנים והסקילים.
- **המחשב ער** בשעות שרוצים לעבוד ממנו. מחשב ישן או כבוי לא עונה.
- ⛔ **לא מפעילים את זה מהמחשב של LvlUp מול לקוח.** סשן במחשב של ליאל טוען את הזיכרון והלקוחות שלו.

## שלב 1: Remote Control על תיקיית העבודה
**1א. הפעלה ראשונה, ידנית.** בטרמינל (בווינדוס: Command Prompt), בתוך תיקיית העבודה:
```
claude remote-control --name "Mac · claude" --permission-mode default --capacity 3
```
בפעם הראשונה הוא שואל `Enable Remote Control? (y/n)`. עונים `y`.
← בדיקה: באפליקציית Claude בטלפון, לשונית **Code**, מופיע סשן בשם שנתתם עם אייקון מחשב ירוק. שולחים "מה יש בתיקייה הזאת? 5 שורות" ומקבלים תשובה מהקבצים.

`--permission-mode default` מבקש אישור בטלפון לכל פעולה. אם הסביבה כבר עובדת במצב `auto`, אפשר להעביר ל-`auto`.

**1ב. שירות קבוע**, שעולה עם המחשב וחוזר אם נופל. עוצרים קודם את ההרצה הידנית (Ctrl+C).

*מק (launchd):*
1. מעתיקים את `tools/remote-control/remote-control-server.py` ל-`~/.claude/`.
2. מעתיקים את `tools/remote-control/com.lvlup.remote-control.plist.template` ל-`~/Library/LaunchAgents/com.lvlup.remote-control.plist`, ומחליפים את `__HOME__`, `__FOLDER__` ו-`__NAME__`.
3. `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.lvlup.remote-control.plist`
4. ← בדיקה: `launchctl print gui/$(id -u)/com.lvlup.remote-control | grep state` מחזיר `running`, וב-`~/Library/Logs/remote-control.log` מופיע `Connected`.

python3 הוא המריץ כי יש לו הרשאת Full Disk Access; תיקייה על השולחן מוגנת, ו-bash בלי ההרשאה הזו נכשל. אם python3 לא ב-`/opt/homebrew/bin`, מעדכנים את הנתיב ב-plist.

*ווינדוס (Task Scheduler):* מ-Command Prompt, בתוך `tools\remote-control`:
```
powershell -ExecutionPolicy Bypass -File register-remote-control.ps1 -Folder "C:\Users\<שם>\claude" -Name "PC · claude"
```
← בדיקה: ב-Task Scheduler יש משימה `ClaudeRemoteControl` במצב Running, והסשן מופיע בטלפון. ⚠️ ריצה ראשונה בווינדוס: אם הסשן לא מופיע, לבדוק שהנתיב `%USERPROFILE%\.local\bin\claude.exe` קיים.

## שלב 2: Duet פותח סשנים במחשב
באפליקציית Duet: **Settings** ← **Change Claude's access** ← לאפשר **Claude Code sessions**. להשאיר את "לשאול לפני" שהוא שולח הודעה לסשן. אם הוא מבקש להגביל ל-trusted devices, לאשר.
← בדיקה: כותבים ל-Duet "תפתח סשן Claude Code על המחשב שלי בתיקייה <שם> ותשאל אותו מה 3 הדברים הכי דחופים היום", ומקבלים תשובה מהקבצים.

## שלב 3: שהטיוטות יישמעו כמוכם
- **סקיל כתיבה:** ב-claude.ai, דף **Plugins** (`claude.ai/plugins`) ← **Add** ← **Upload plugin** ← קובץ zip שבראשו תיקייה עם `SKILL.md`. התיאור (`description`) עד 1024 תווים. אם בתפריט כתוב Customize: Customize ← Skills ← + ← Upload a skill.
- **העדפות:** ראשי התיבות בפינה ← **Settings** ← **Your Claude** ← **Instructions**. מדביקים את הכללים: שפה ולשון פנייה, אורך הודעות ללקוחות, בלי מקף ארוך, לא שולחים בלי אישור מפורש, ועבודה שצריכה את הסביבה נעשית דרך סשן במחשב. מוסיפים: "טיוטה ללקוח: קודם לבדוק בסשן במחשב אם כבר יש טיוטה מוכנה ואת השיחה האחרונה איתו".
← בדיקה: מבקשים מ-Duet טיוטת מייל קצרה ללקוח עם "אל תשלח", ובודקים שהיא בשפה ובאורך הנכונים ושלא נשלחה.

## שלב 4: בריף אחד בבוקר
1. לכבות את בריף הבוקר של Duet. הכי בטוח לבקש ממנו בצ'אט: "תכבה את בריף הבוקר היומי שלך, אל תעצור שגרות אחרות". **לא** ללחוץ על Pause all scheduled tasks, הוא עוצר גם את השגרה שבשלב הבא.
2. שגרה שמביאה את הבריף מהמחשב. ⚠️ שגרה מתוזמנת של Duet **לא יכולה לפתוח סשן חדש** במחשב, רק לשלוח הודעה לסשן פתוח (השירות משלב 1 משאיר סשן אחד פתוח תמיד). המערכת חוסמת את זה עד שמאשרים **את השגרה הספציפית** במילים. לא לתת אישור כללי לשלוח הוראות לסשנים: Duet קורא מיילים.
   - יש קובץ בריף יומי: "כל בוקר ב-09:15 תשלח לסשן הפתוח בתיקייה <שם> בקשה לקרוא את <הקובץ של היום> ולהחזיר רק את הדבר הראשון ושלוש העדיפויות".
   - אין קובץ, יש `/chief-of-staff brief`: אותה שגרה, עם בקשה להריץ אותו ולהחזיר רק את הדבר הראשון ושלוש העדיפויות.
← בדיקה: "תריץ את השגרה עכשיו פעם אחת", ומשווים לבריף במחשב.

## לבטל
- מק: `launchctl bootout gui/$(id -u)/com.lvlup.remote-control` ולמחוק את ה-plist מ-`~/Library/LaunchAgents`.
- ווינדוס: `schtasks /End /TN ClaudeRemoteControl` ו-`schtasks /Delete /TN ClaudeRemoteControl /F`.
- ב-Duet: לבטל את ההרשאה ל-Claude Code sessions.
