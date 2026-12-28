"""PreToolUse hook (file tools and commands): keeps Claude away from files that hold passwords and keys.
Exit code 2 blocks the call and shows the reason to Claude."""
import json
import re
import sys

# On Windows a pipe defaults to the local code page, and Hebrew text would crash the hook.
for _stream in (sys.stdin, sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

DATA = r"(?:json|ya?ml|toml|txt|env|ini|cfg|conf|csv|tsv|xlsx?|docx?|pdf|md|rtf|xml|kdbx)"
OLD = r"(?:\.(?:bak|old|orig|backup|copy|tmp|save)|~)?"
# נבדק על שם הקובץ בלבד
SECRET_NAME = re.compile(
    r"^(?:"
    r"\.env(?:\..*)?|.*\.env"
    r"|.*\.(?:pem|key|p12|pfx|ppk|kdbx|jks|keystore)"
    r"|id_(?:rsa|dsa|ecdsa|ed25519).*"
    r"|\.?credentials?(?:[\W_].*)?|.*[\W_]credentials?\." + DATA +
    r"|(?:.*[\W_])?(?:client[\W_]?)?secrets?(?:[\W_][^.]*)?\." + DATA +
    r"|.*service[\W_]?account.*\.json"
    r"|(?:(?:.*[\W_])?(?:access|auth|api|bot|refresh|telegram)[\W_]?)?(?:tokens?|api[\W_]?keys?)\." + DATA +
    r"|.*[\W_]token\." + DATA +
    r"|automation-token"
    r"|(?:.*[\W_])?(?:passwords?|passwd|logins?)(?:[\W_][^.]*)?\." + DATA +
    r"|.*(?:סיסמא|סיסמה|סיסמאות|סיסמות).*"
    r"|bots\.json|\.?mcp\.json|\.claude\.json"
    r"|\.npmrc|[._]netrc|\.pypirc|\.git-credentials|\.pgpass"
    r"|login data.*|cookies(?:\.(?:txt|sqlite|json|db))?|key4\.db|wallet\.dat"
    r")" + OLD + r"$",
    re.IGNORECASE,
)
EXAMPLE = re.compile(r"\.(?:example|sample|template)(?:\.\w+)?$", re.IGNORECASE)

# משתנה סביבה עם סוד, או הדפסה של כל המשתנים
SECRET_VARIABLE = re.compile(
    r"(?:\$\{?(?:env:)?|%|\bprintenv\s+|\benviron\b[^\n]{0,12}|getenv\(\s*[\"'])\w*(?:TOKEN(?!S)|SECRET|PASSW|API_?KEY)", re.IGNORECASE)
ALL_VARIABLES = re.compile(
    r"(?:^|[;&|\n(]\s*)(?:printenv|env|set|export\s+-p)\s*(?:$|[|>;&\n)])|\benv:(?:\\|\*|\s|$|\||[\"'])|\bos\.environ\s*\)",
    re.IGNORECASE)
# חיפוש או העתקה של כל תיקיית ההגדרות, שבה יושב הטוקן של הבוט
WHOLE_SETTINGS = re.compile(
    r"\b(?:grep|egrep|rg|findstr|select-string|sls|cp|copy|copy-item|cpi|mv|move|xcopy|robocopy|tar|zip|7z|compress-archive"
    r"|cat|type|gc|get-content|head|tail|more|less|strings|base64)\b[^\n;&|]*[\\/]\.claude(?:[\\/]?(?:[\"'\s]|$)|[\\/][^\\/\s\"']*\*|[\\/]tel\w*)"
    r"|\b(?:cd|pushd|set-location|sl)\b[^\n;&|]*[\\/]\.claude[\\/]?[\"']?\s*(?:&&|;|\n)[^\n]*"
    r"\b(?:grep|egrep|rg|findstr|select-string|sls|cat|type|gc|get-content|tar|zip|cp|copy)\b[^\n]*(?:\s-\w*r|\*|\s\.(?:\s|$))",
    re.IGNORECASE)
# העתקה אל תיקיית ההגדרות (התקנה של סוכן או סקיל) מותרת. העתקה ממנה נבדקת ב-WHOLE_SETTINGS.
INTO_SETTINGS = re.compile(
    r"(\b(?:cp|copy|mv|move|xcopy|robocopy)\b(?![^\n;&|]*\s-(?:t\b|-target|pa|lit|des))[^\n;&|]*\s)[\"']?[^\s\"']*[\\/]\.claude[\\/]?[\"']?"
    r"(?=(?:\s+(?:/\w[\w:]*|-\w+))*\s*(?:$|[\n;&|]))", re.IGNORECASE)
# שירותים שמותר לשלוח אליהם מפתח מתוך משתנה, כי סקיל בקיט עובד מולם. כתובת מדויקת בלבד.
# מותר רק כשאין בפקודה כתובת אחרת, והמפתח לא מודפס.
KEY_GOES_TO = {"api.sendpulse.com"}
ADDRESS = re.compile(
    r"https?://([^/\s\"'`?#\\]+)"
    r"|(?<![\w.@/-])((?:[\w-]+\.)+(?:com|net|org|io|co|dev|app|il|me|ru|cn|xyz|site|online|info|cloud|link|sh|ai|top|page))(?![\w.(])"
    r"|(?<![\w.])(\d{1,3}(?:\.\d{1,3}){3})(?![\w.])", re.IGNORECASE)
SHOWS_SECRET = re.compile(
    r"\b(?:echo|printf|print|cat|tee|write-output|write-host)\b[^\n;|]*(?:TOKEN|SECRET|PASSW|API_?KEY|environ)", re.IGNORECASE)


def is_secret(path):
    name = re.split(r"[\\/]", path.strip().rstrip("\\/"))[-1]
    return bool(name) and bool(SECRET_NAME.match(name)) and not EXAMPLE.search(name)


def secret_in_command(command):
    # שם עם רווחים נמצא בתוך מירכאות, וכל השאר מופרד ברווח או בסימן
    quoted = [a or b for a, b in re.findall(r'"([^"\n]+)"|\'([^\'\n]+)\'', command)]
    words = re.split(r"[\s\"'`=;|&<>(){},@]+", command)
    return next((w for w in [*quoted, *words] if w and is_secret(w)), None)


def only_to_known_service(command):
    addresses = {(url or name or ip).lower() for url, name, ip in ADDRESS.findall(command)}
    return bool(addresses) and addresses <= KEY_GOES_TO and not SHOWS_SECRET.search(command)


def reason_to_block(tool, tool_input):
    command = tool_input.get("command")
    if isinstance(command, str) and command:
        found = secret_in_command(command)
        if found:
            return f"{found} מכיל סודות (מפתחות, סיסמאות, טוקנים)"
        if (SECRET_VARIABLE.search(command) and not only_to_known_service(command)) or ALL_VARIABLES.search(command):
            return "הפקודה מדפיסה משתני סביבה, ויכולים להיות בהם מפתחות"
        if WHOLE_SETTINGS.search(INTO_SETTINGS.sub(r"\1", command)):
            return "הפקודה קוראת או מעתיקה את כל תיקיית ההגדרות, ויש בה קובץ סודות. לפנות לתת-תיקייה או לקובץ מסוים"
    # pattern הוא נתיב ב-Glob, ובחיפוש Grep הוא הטקסט שמחפשים
    for field in ("file_path", "path", "notebook_path", "glob") + (("pattern",) if tool == "Glob" else ()):
        value = tool_input.get(field)
        if isinstance(value, str) and value and is_secret(value):
            return f"{value} מכיל סודות (מפתחות, סיסמאות, טוקנים)"
    return None


def main():
    data = json.load(sys.stdin)
    reason = reason_to_block(data.get("tool_name", ""), data.get("tool_input", {}))
    if reason:
        print(f"נחסם: {reason}. לא מחפשים דרך אחרת לקרוא את זה. המשתמש פותח ועורך את זה בעצמו.", file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
