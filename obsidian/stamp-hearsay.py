#!/usr/bin/env python3
"""stamp-hearsay.py — mark live notes that have never been checked.

Pairs with hearsay.css. Decay was age, and age is the wrong signal. This
stamps the actual one: a note that declares itself live and names no test.

    ---
    status: live
    ---

That is a wish. This writes `cssclasses: hearsay` so the note sits slightly
out of register inside Obsidian, and a line at the top says why.

If expire.py has already written `verified: … STALE`, this stamps `falsified`
instead. If it wrote `verified: … holds`, any hearsay/falsified class is
stripped and the note renders clean.

DRY RUN BY DEFAULT. It prints what it would change and touches nothing.

    python3 stamp-hearsay.py --vault "<path>"            # show, change nothing
    python3 stamp-hearsay.py --vault "<path>" --apply    # write the classes
    python3 stamp-hearsay.py --vault "<path>" --revert   # remove them again
    python3 stamp-hearsay.py --vault "<path>" --limit 5  # a trial

SECURITY OF SCOPE: this will want to mark most of a vault. That is the
measurement talking. Use --limit and --only first. The snippet is a 1px
misregister, not the page demo, but a thousand notes with a banner is still
a lot of shouting.
"""
import argparse
import os
import re
import sys

CLASS_LINE_RE = re.compile(r"^cssclasses:\s*(.+)\s*$", re.M)
OURS = ("hearsay", "falsified")
STATUS_RE = re.compile(r"^status:\s*['\"]?(.+?)['\"]?\s*$", re.M)
STALE_RE = re.compile(r"^stale_when:", re.M)
VERDICT_RE = re.compile(r"^verified:\s*(.+)$", re.M)
FM_RE = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def walk(vault):
    for dirpath, dirnames, filenames in os.walk(vault):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if name.endswith(".md"):
                yield os.path.join(dirpath, name)


def parse_classes(raw):
    raw = raw.strip()
    if raw.startswith("["):
        return [x.strip().strip("'\"") for x in raw.strip("[]").split(",") if x.strip()]
    if raw:
        return [raw]
    return []


def split_classes(text):
    m = CLASS_LINE_RE.search(text)
    if not m:
        return [], text
    names = parse_classes(m.group(1))
    return names, CLASS_LINE_RE.sub("", text)


def class_line(names):
    names = [n for n in names if n]
    if not names:
        return ""
    if len(names) == 1:
        return f"cssclasses: {names[0]}\n"
    return "cssclasses: [" + ", ".join(names) + "]\n"


def verdict(head):
    m = VERDICT_RE.search(head)
    if not m:
        return None
    line = m.group(1)
    if "STALE" in line:
        return "falsified"
    if "holds" in line:
        return "clean"
    return None


def wanted_class(head):
    v = verdict(head)
    if v == "falsified":
        return "falsified"
    if v == "clean":
        return None
    status = STATUS_RE.search(head)
    live = bool(status and status.group(1).strip().lower() == "live")
    has_check = bool(STALE_RE.search(head))
    if live and not has_check:
        return "hearsay"
    return None


def write_class(text, cls):
    names, stripped = split_classes(text)
    kept = [n for n in names if n not in OURS]
    if cls:
        kept.append(cls)
    line = class_line(kept)
    if not line:
        return stripped
    fm = FM_RE.match(stripped)
    if fm:
        body = fm.group(1) + "\n"
        return "---\n" + body.rstrip("\n") + "\n" + line + "---\n" + stripped[fm.end():]
    return "---\n" + line + "---\n\n" + stripped


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--revert", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="only touch N files, for a trial")
    ap.add_argument("--only", default="", help="substring: only consider paths containing it")
    args = ap.parse_args()

    if args.apply and args.revert:
        sys.exit("Pick one: --apply or --revert.")

    scanned = changed = 0
    tally = {"hearsay": 0, "falsified": 0, "cleared": 0}

    for path in walk(args.vault):
        if args.limit and changed >= args.limit:
            break
        try:
            text = open(path, encoding="utf-8").read()
        except Exception:
            continue
        scanned += 1
        rel = os.path.relpath(path, args.vault)
        if args.only and args.only not in rel:
            continue

        names, _ = split_classes(text)
        ours_now = [n for n in names if n in OURS]
        if args.revert:
            if not ours_now:
                continue
            new = write_class(text, None)
            kind = "cleared"
        else:
            cls = wanted_class(text[:1500])
            target = [cls] if cls else []
            if ours_now == target:
                continue
            new = write_class(text, cls)
            kind = cls or "cleared"
        if new == text:
            continue
        changed += 1
        tally[kind] = tally.get(kind, 0) + 1
        if args.apply or args.revert:
            open(path, "w", encoding="utf-8").write(new)
            print(f"wrote {kind:10}  {rel}")
        else:
            print(f"would {kind:10}  {rel}")

    print()
    print(f"{scanned} markdown files scanned")
    if args.revert:
        print(f"{changed} classes removed")
    else:
        print(f"{changed} would change" if not args.apply else f"{changed} written")
        print("  " + " · ".join(f"{k}: {v}" for k, v in tally.items()))
        if not args.apply:
            print("\nNothing was written. Add --apply to write, --revert to undo.")
            print("Use --limit 5 the first time. This marks live notes with no check.")


if __name__ == "__main__":
    main()
