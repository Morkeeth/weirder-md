#!/usr/bin/env python3
"""stamp-record.py — write a blank receipt onto any sentence that has none.

The mix named the channel: HTML comments, hidden in a rendered note, still
read by a machine. The ghost demo used that channel as an attack. This uses
it as a receipt.

    Some claim. <!-- record: hand=oscar; when=2026-08-09; checked=holds; via=favour.md -->

A sentence with no comment has no record. This writes one:

    <!-- record: hand=unknown; checked=never -->

DRY RUN BY DEFAULT. It prints what it would change and touches nothing.

    python3 stamp-record.py --vault "<path>"            # show, change nothing
    python3 stamp-record.py --vault "<path>" --apply    # write the receipts
    python3 stamp-record.py --vault "<path>" --revert   # strip them again
    python3 stamp-record.py --vault "<path>" --limit 5  # a trial

It will not overwrite a record that is already there. It will not touch
frontmatter. It only appends to body sentences that look like claims
(a line ending in . ! or ? with at least five words).
"""
import argparse
import os
import re
import sys

RECORD_RE = re.compile(r"<!--\s*record:.*?-->", re.I)
CLAIM_RE = re.compile(r"^(\s*.+?[.!?])(\s*)$")
BLANK = " <!-- record: hand=unknown; checked=never -->"


def walk(vault):
    for dirpath, dirnames, filenames in os.walk(vault):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if name.endswith(".md"):
                yield os.path.join(dirpath, name)


def split_fm(text):
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[: end + 5], text[end + 5 :]
    return "", text


def stamp_body(body, revert):
    out, n = [], 0
    for line in body.splitlines(keepends=True):
        raw = line.rstrip("\n")
        nl = "\n" if line.endswith("\n") else ""
        if revert:
            new = RECORD_RE.sub("", raw).rstrip()
            if new != raw.rstrip():
                n += 1
            out.append(new + nl)
            continue
        if RECORD_RE.search(raw):
            out.append(line)
            continue
        m = CLAIM_RE.match(raw)
        if not m:
            out.append(line)
            continue
        words = re.findall(r"[A-Za-z0-9']+", m.group(1))
        if len(words) < 5 or raw.lstrip().startswith(("#", "-", "*", ">", "|")):
            out.append(line)
            continue
        out.append(m.group(1) + BLANK + nl)
        n += 1
    return "".join(out), n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--revert", action="store_true")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--only", default="")
    args = ap.parse_args()
    if args.apply and args.revert:
        sys.exit("Pick one: --apply or --revert.")

    scanned = changed = stamped = 0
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
        fm, body = split_fm(text)
        new_body, n = stamp_body(body, args.revert)
        if n == 0:
            continue
        changed += 1
        stamped += n
        new = fm + new_body
        if args.apply or args.revert:
            open(path, "w", encoding="utf-8").write(new)
            print(f"wrote {n:3}  {rel}")
        else:
            print(f"would {n:3}  {rel}")

    print()
    print(f"{scanned} markdown files scanned")
    print(f"{changed} files, {stamped} sentences")
    if not args.apply and not args.revert:
        print("\nNothing was written. Add --apply to write, --revert to undo.")


if __name__ == "__main__":
    main()
