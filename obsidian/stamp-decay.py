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
import subprocess
import sys

# FRESH_DAYS: below this a note gets NO class at all and renders clean.
# It did not exist before 2026-08-14, and its absence was the whole bug. band(0)
# returned 1, and .decay-1 is a 46% dot mask, so a note written five minutes ago
# was rendered with holes in it. Oscar hit this directly: "WHY IS THE FONT
# BLINKING AND UNCLEAR? this is fresh things no?" — on a file rewritten hours
# earlier. He was right and there was no way for the system to say so.
FRESH_DAYS = 7
BANDS = [(30, 1), (90, 2), (180, 3), (365, 4)]     # days -> class, else 5
CLASS_RE = re.compile(r"^cssclasses:\s*decay-\d\s*$\n?", re.M)
ASOF_RE = re.compile(r"^as_of:\s*([0-9]{4}-[0-9]{2}-[0-9]{2})", re.M)
FM_RE = re.compile(r"\A---\n(.*?)\n---\n", re.S)


def band(days):
    if days <= FRESH_DAYS:
        return 0                                    # 0 = clean, no class written
    for limit, cls in BANDS:
        if days <= limit:
            return cls
    return 5


def git_ages(mirror, today):
    """Last-commit date per file, from the vault's git mirror. One pass, not one call per file.

    This is the fix for the second half of the bug. The old order was `as_of:` first,
    mtime second, and BOTH are unreliable here:
      - `as_of:` is unmaintained. Probed 2026-08-14: 132 notes carry a live status and a
        date field a week or more old, including files written that same week.
      - mtime is rewritten by iCloud sync, so it records when the file synced, not when a
        human wrote it. A scan for `status: live` untouched-for-a-week returned 0 of 494.
    Git history records authorship and nothing else touches it. Where the mirror has no
    entry for a file we fall through to the old order, and say so rather than guess.
    """
    ages = {}
    if not mirror or not os.path.isdir(os.path.join(mirror, ".git")):
        return ages
    try:
        # -c core.quotePath=false is REQUIRED, not cosmetic. Without it git octal-escapes
        # any non-ASCII path, so `! ❄SLASK 🧊/…` comes back as `"vault/! \342\235\204SLASK…"`
        # and never matches a real relpath. Every emoji-named folder would have silently
        # fallen through to the unreliable mtime path — the failure would have looked like
        # "the fix works" because the ASCII files it was tested on all matched.
        out = subprocess.run(
            ["git", "-c", "core.quotePath=false", "-C", mirror,
             "log", "--name-only", "--format=%cI", "--no-renames"],
            capture_output=True, text=True, timeout=120,
        ).stdout
    except Exception:
        return ages
    cur = None
    for line in out.splitlines():
        if not line.strip():
            continue
        if line[:1].isdigit() and "T" in line[:20]:
            cur = line.strip()
            continue
        if cur and line not in ages:                # log is newest-first, so first win is latest
            ages[line] = cur
    return {k: (today - dt.date.fromisoformat(v[:10])).days for k, v in ages.items()}


def age_days(path, head, today, vault, gitages):
    rel = os.path.relpath(path, vault)
    for key in (rel, os.path.join("vault", rel)):   # mirror nests the vault one level down
        if key in gitages:
            return gitages[key]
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
    ap.add_argument("--mirror", default=os.path.expanduser("~/CODE/vault-mirror"),
                    help="git mirror of the vault; freshness is read from its history")
    ap.add_argument("--only", default="", help="substring: only consider paths containing it")
    args = ap.parse_args()

    if args.apply and args.revert:
        sys.exit("Pick one: --apply or --revert.")

    today = dt.date.today()
    changed = counts = 0
    tally = {0: 0, 1: 0, 2: 0, 3: 0, 4: 0, 5: 0}
    gitages = git_ages(args.mirror, today)
    print(f"freshness source: git mirror at {args.mirror} — {len(gitages)} files with history"
          if gitages else
          f"freshness source: NO GIT MIRROR FOUND at {args.mirror} — falling back to as_of/mtime, "
          "which this script's own docstring says is unreliable here")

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

        if args.only and args.only not in rel:
            continue

        head = text[:1200]
        days = age_days(path, head, today, args.vault, gitages)
        cls = band(days)

        fm = FM_RE.match(text)
        if cls == 0:
            # Fresh: carry NO class. If one is present it is stripped, which is how a note
            # that was written today stops rendering as rotten.
            new = CLASS_RE.sub("", text)
            if new == text:
                continue
            changed += 1
            tally[0] += 1
            if args.apply:
                open(path, "w", encoding="utf-8").write(new)
            else:
                print(f"would CLEAR (fresh, {days}d)   {rel}")
            continue

        line = f"cssclasses: decay-{cls}\n"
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
            print(f"would stamp decay-{cls} ({days}d)  {rel}")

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
