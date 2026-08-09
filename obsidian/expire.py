#!/usr/bin/env python3
"""expire.py — make `stale_when` executable.

Today a note says:

    stale_when: the audit lands

That is a sentence. Nothing can act on it, so it is never checked, and the note
stays "fresh" forever. This runs the other kind:

    stale_when: !cmd git -C ~/CODE/world-relay grep -q "CUSTODY_RETIRED = true"

Exit 0 means the condition that keeps this note true still holds. Any other exit
means the note is now stale, and it says so with the command's own output as the
receipt.

The point: a stale note stops being a matter of opinion and becomes a failing test.

    python3 expire.py --vault "<path>"            # check, report, change nothing
    python3 expire.py --vault "<path>" --stamp    # write the verdict back into the file

SECURITY: this executes commands your own notes contain. Run it on your own vault
and nowhere else. It refuses any command containing a shell redirect or `rm`.
"""
import argparse
import datetime as dt
import os
import re
import subprocess
import sys

CMD_RE = re.compile(r"^stale_when:\s*!cmd\s+(.+?)\s*$", re.M)
VERDICT_RE = re.compile(r"^verified:.*$\n?", re.M)
FM_RE = re.compile(r"\A---\n(.*?)\n---\n", re.S)
FORBIDDEN = ("rm ", "mkfs", "dd ", "sudo ", "curl ", "wget ", "chmod ", ":(){")
# A redirect to /dev/null is how you silence a probe. A redirect to a file writes.
REDIRECT = re.compile(r">\s*(?!/dev/null)\S")


def check(cmd, cwd):
    if any(f in cmd for f in FORBIDDEN) or REDIRECT.search(cmd):
        return None, "refused: the command writes, deletes or fetches. A stale_when only reads."
    try:
        r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True,
                           text=True, timeout=30)
    except subprocess.TimeoutExpired:
        return None, "refused: timed out after 30s"
    out = (r.stdout or r.stderr or "").strip().splitlines()
    return r.returncode == 0, (out[0][:120] if out else f"exit {r.returncode}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--vault", required=True)
    ap.add_argument("--stamp", action="store_true",
                    help="write the verdict back into the note's frontmatter")
    args = ap.parse_args()
    today = dt.date.today().isoformat()

    found = fresh = stale = 0
    for dirpath, dirnames, filenames in os.walk(args.vault):
        dirnames[:] = [d for d in dirnames if not d.startswith(".")]
        for name in filenames:
            if not name.endswith(".md"):
                continue
            path = os.path.join(dirpath, name)
            try:
                text = open(path, encoding="utf-8").read()
            except Exception:
                continue
            m = CMD_RE.search(text[:1500])
            if not m:
                continue
            found += 1
            cmd = m.group(1)
            ok, detail = check(cmd, os.path.expanduser("~"))
            rel = os.path.relpath(path, args.vault)
            if ok is None:
                print(f"  SKIP   {rel}\n         {detail}")
                continue
            if ok:
                fresh += 1
                print(f"  HOLDS  {rel}")
            else:
                stale += 1
                print(f"  STALE  {rel}\n         {cmd}\n         -> {detail}")

            if args.stamp:
                line = (f"verified: {today} "
                        f"{'holds' if ok else 'STALE'} :: {detail}\n")
                fm = FM_RE.match(text)
                if fm:
                    body = VERDICT_RE.sub("", fm.group(1) + "\n")
                    new = "---\n" + body.rstrip("\n") + "\n" + line + "---\n" + text[fm.end():]
                    open(path, "w", encoding="utf-8").write(new)

    print()
    print(f"{found} notes carry an executable stale_when")
    print(f"  {fresh} hold · {stale} are now stale")
    if found == 0:
        print("\nNone yet. Add one to a note:\n"
              '  stale_when: !cmd git -C ~/CODE/some-repo grep -q "SOME_FLAG = true"')
    if stale and not args.stamp:
        print("\nAdd --stamp to write each verdict back into its note.")
    sys.exit(0)


if __name__ == "__main__":
    main()
