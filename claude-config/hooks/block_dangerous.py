"""PreToolUse hook (Bash/PowerShell/Monitor): blocks commands that destroy data or rewrite history.
Exit code 2 blocks the call and shows the reason to Claude.

One file deleted by its full name passes. A whole folder, a wildcard, a loop or a pipe into a delete does not.
Only the command text is checked: a script file that deletes things from the inside is not seen here."""
import json
import re
import sys

# On Windows a pipe defaults to the local code page, and Hebrew text would crash the hook.
for _stream in (sys.stdin, sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

DELETE = r"(?<![\w.\-$%])(?:rm|ri|del|erase|rd|rmdir|unlink|remove-item)(?:\.exe)?(?![\w\-.])"
# -r, -rf, -fr, -R, --recursive, and in PowerShell -r, -rec, -Recurse
RECURSIVE = r"\s(?:-[rfivd]*r[rfivd]*|--recursive|-re\w*)(?![\w\-])"

# נבדק על כל חלק של הפקודה בנפרד (בין && ; | ושורה חדשה)
IN_PART = [
    (DELETE + r".*" + RECURSIVE, "מחיקה של תיקייה שלמה"),
    (DELETE + r".*[*]", "מחיקה של הרבה קבצים בבת אחת (כוכבית)"),
    (DELETE + r"(?:.*\s)?(?:/[a-z])*/[sq](?:/[a-z])*(?![\w/\\])", "מחיקה המונית ב-cmd"),
    (r"\bfind\b.*\s-(?:delete\b|(?:exec|execdir|ok)\s+(?:\S*/)?(?:rm|unlink|del)\b)", "find שמוחק כל מה שהוא מוצא"),
    (r"\bgit\b.*\bpush\b.*\s(?:--force|-[a-z]*f\b|\+\w)", "דחיפה בכוח ל-git"),
    (r"\bgit\b.*\breset\b.*--hard", "git reset --hard מוחק עבודה שלא נשמרה"),
    (r"\bgit\b.*\bclean\b.*\s-(?:-force\b|[a-z]*f)", "git clean מוחק קבצים"),
    (r"\bgit\b.*\bcheckout\b.*\s(?:-f\b|--force\b|(?:--\s+)?(?:\.|\*|:/)(?:\s|$|[\"']))", "git checkout שמוחק שינויים שלא נשמרו"),
    (r"\bgit\b.*\brestore\b(?!.*--staged).*\s(?:\.|\*|:/)(?:\s|$|[\"'])", "git restore שמוחק שינויים שלא נשמרו"),
    (r"\bgit\b.*\bstash\s+(?:clear|drop)\b", "מחיקה של עבודה שמורה ב-git"),
    (r"\brobocopy\b.*\s/(?:mir|purge)\b", "robocopy שמוחק ביעד את מה שאין במקור"),
    (r"\brsync\b.*\s--delete", "rsync שמוחק ביעד את מה שאין במקור"),
    (r"\b(?:format-volume|clear-disk|initialize-disk|remove-partition|diskpart|mkfs[\w.]*)\b", "מחיקת כונן"),
    (r"(?<![\w\-])format(?:\.com)?\s+[a-z]:(?=\s|$|[\"'/\\])", "פירמוט כונן"),
    (r"\bdd\b.*\sof=", "כתיבה ישירה לכונן"),
    (r"\bclear-recyclebin\b", "ריקון סל המיחזור"),
    (r"\b(?:powershell|pwsh)(?:\.exe)?\b.*\s-e(?:c|nc\w*)?\s+[a-z0-9+/=]{16,}", "פקודה מוצפנת שאי אפשר לקרוא"),
]
# נבדק על הפקודה כולה, כי הסימן מתפרס על כמה חלקים
IN_WHOLE = [
    (r"(?<!\|)\|(?!\|)\s*(?:(?:xargs|parallel|%|\?|foreach-object|foreach|sudo)(?![\w\-])[^|;\n]*?)?" + DELETE, "מחיקה של כל מה שמגיע מפקודה אחרת"),
    (r"\b(?:for|while|foreach)\b[\s\S]*?" + DELETE + r"[^;\n|]*[$%]", "מחיקה בלולאה"),
    (r"\bshutil\s*\.\s*rmtree\b|\brmtree\s*\(|\bos\.removedirs\b|\brimraf\b|\brm(?:dir)?sync\s*\(|\bfs(?:\.promises)?\.rm(?:dir)?\s*\(", "מחיקה של תיקייה שלמה מתוך קוד"),
    (r"^(?=[\s\S]*\b(?:for|while|map|foreach)\b)[\s\S]*(?:\bos\.(?:remove|unlink)\s*\(|\.unlink\s*\(|\bunlinksync\s*\()", "מחיקה בלולאה מתוך קוד"),
    (r"\[(?:system\.)?io\.\w+\]\s*::\s*delete|\.delete\(\s*\$?true", "מחיקה מתוך קוד של PowerShell"),
]
SEARCH_ONLY = re.compile(r"^\s*(?:grep|egrep|rg|findstr|select-string|sls)\b(?!.*(?:\$\(|`))", re.IGNORECASE)


def one_line(command):
    """A command that continues on the next line (\\ in bash, ` in PowerShell, ^ in cmd) becomes one line."""
    return re.sub(r"[ \t]*[\\`^]\r?\n", " ", command)


def reason_to_block(command):
    command = one_line(command)
    for pattern, reason in IN_WHOLE:
        if re.search(pattern, command, re.IGNORECASE):
            return reason
    for part in re.split(r"&&|\|\||[;|\n]|(?<=\s)&(?=\s)", command):
        if SEARCH_ONLY.search(part):
            continue
        for pattern, reason in IN_PART:
            if re.search(pattern, part, re.IGNORECASE):
                return reason
    return None


def main():
    data = json.load(sys.stdin)
    reason = reason_to_block(data.get("tool_input", {}).get("command", ""))
    if reason:
        print(f"נחסם: {reason}. לא מחפשים דרך אחרת. אם זה באמת נחוץ, להראות למשתמש רשימה של מה יימחק, "
              "ולבקש שהוא ימחק בעצמו.", file=sys.stderr)
        sys.exit(2)
    sys.exit(0)


if __name__ == "__main__":
    main()
