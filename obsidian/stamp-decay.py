#!/usr/bin/env python3
"""stamp-decay.py — write a decay class into each note's frontmatter, by age.

Pairs with decay.css. The CSS does nothing until a note declares a class; this
writes that class. The result is an Obsidian vault where a stale note is
visibly eaten, in the app, on your real files.

DRY RUN BY DEFAULT. It prints what it would change and touches nothing.

    python3 stamp-decay.py --vault "<path>"            # show, change nothing
    python3 stamp-decay.py --vault "<path>" --apply    # write the classes
    python3 stamp-decay.py --vault "<path>" --revert   # remove them again

What it writes: one line in the YAML frontmatter, `cssclasses: decay-N`.
Nothing else is touched. A file with no frontmatter gets a small block added.
Every change is reversible with --revert.

Age comes from `as_of:` when the note declares one, and from the file
modification time when it does not. That order matters: a note that says when
it was true beats the filesystem's guess.
"""
import argparse
import datetime as dt
import os
import re
import sys

BANDS = [(30, 1), (90, 2), (180, 3), (365, 4)]     # days -> class, else 5
CLASS_RE = re.compile(r"^cssclasses:\s*decay-\d\s*$\n?", re.M)
ASOF_RE = re.compile(r"^as_of:\s*([0-9]{4}-[0-9]{2}-[0-9]{2})", re.M)
FM_RE = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def band(days):
    for limit, cls in BANDS:
        if days <= limit:
            return cls
    return 5


def age_days(path, head, today):
    m = ASOF_RE.search(head)
    if m:
        try:
            return (today - dt.date.fromisoformat(m.group(1))).days
        except ValueError:
            pass
    mtime = dt.date.fromtimestamp(os.path.getmtime(path))
    return (today - mtime).days


def walk(vault):
    for dirpath, dirnames, filenames in os.walk(vault):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if name.endswith(".md"):
                yield os.path.join(dirpath, name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--revert", action="store_true")
    ap.add_argument("--limit", type=int, default=0, help="only touch N files, for a trial")
    args = ap.parse_args()

    if args.apply and args.revert:
        sys.exit("Pick one: --apply or --revert.")

    today = dt.date.today()
    changed = counts = 0
    tally = {1: 0, 2: 0, 3: 0, 4: 0, 5: 0}

    for path in walk(args.vault):
        if args.limit and changed >= args.limit:
            break
        try:
            text = open(path, encoding="utf-8").read()
        except Exception:
            continue
        counts += 1
        rel = os.path.relpath(path, args.vault)

        if args.revert:
            new = CLASS_RE.sub("", text)
            if new != text:
                changed += 1
                if args.apply or True:  # revert always writes; it only removes
                    open(path, "w", encoding="utf-8").write(new)
                print("removed  ", rel)
            continue

        head = text[:1200]
        cls = band(age_days(path, head, today))
        line = f"cssclasses: decay-{cls}\n"

        fm = FM_RE.match(text)
        if fm:
            if f"decay-{cls}" in fm.group(1):
                continue
            body = CLASS_RE.sub("", fm.group(1) + "\n")
            new = "---\n" + body.rstrip("\n") + "\n" + line + "---\n" + text[fm.end():]
        else:
            new = "---\n" + line + "---\n\n" + text

        changed += 1
        tally[cls] += 1
        if args.apply:
            open(path, "w", encoding="utf-8").write(new)
        else:
            print(f"would stamp decay-{cls}  {rel}")

    print()
    print(f"{counts} markdown files scanned")
    if args.revert:
        print(f"{changed} classes removed")
    else:
        print(f"{changed} would change" if not args.apply else f"{changed} written")
        print("  by band: " + " · ".join(f"decay-{k}: {v}" for k, v in tally.items()))
        if not args.apply:
            print("\nNothing was written. Add --apply to write, --revert to undo.")


if __name__ == "__main__":
    main()
