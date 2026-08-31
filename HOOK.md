# The one hook: **your agent wrote this. is it still true?**

Ordered by Oscar, 31 Aug: *weirdMD needs ONE hook, and it should be about agent output.*

---

## The problem, and it is new

Markdown used to be written by people, slowly, and read by people, soon after. That is over.

**Agents now write markdown at volume and nobody reads most of it.** `CLAUDE.md`, `AGENTS.md`,
plans, receipts, night-run logs, memory files, handover notes. Each one states things that were
true at the moment of writing and quietly stop being true afterwards. Nothing on the page changes
when that happens. A dead claim and a live one are rendered identically, in the same font, at the
same weight, forever.

**This is not a hypothetical.** Measured on this machine today with one command:

| directory | files | carrying a staleness or rot signal |
|---|---|---|
| `~/.claude` (agent instructions + memory) | 1,185 | **629** |
| the Obsidian vault, live surface only | 474 | **320** |

More than half of the markdown an agent reads to decide what to do is making at least one claim
that has expired. And this week that cost something real: a fabricated date in one file **held five
finished essays for two days**, and two documents told a human to submit a superseded file.

## The hook

**A page where agent-written markdown visibly decays.** Drop in the folder your agents write to.
Live claims stay sharp. Expired ones erode on screen — a dot mask eats the glyphs — until a dead
document *looks* dead.

You do not read a report. You look at a wall and see which parts have rotted.

## Why this repo already is that, and did not know it

Six devices ship here. **Five of them are demos of the sixth.**

- **Decay** is the hook. Everything else is how you inspect what it finds.
- **Time travel** — the same file at two moments — is how you ask *when did this stop being true*.
- **Diff is the page** is how you see what moved.
- **Contradiction** — two files that disagree — is the failure mode agents produce most, and it is
  the whole reason the decay matters rather than being decoration.
- **One card** and **game state** are UI, not argument.

The README currently presents six peers, framed as a reply to a tweet about `.md` apps in general.
That is a nice demo and nobody installs a nice demo. **One claim, one audience, one reason to open
the page.**

## What it needs to become the hook, in order

1. **Point it at a real folder.** Right now the decay demo is self-contained. The hook requires it
   to read a directory the visitor names, in the browser, with the File System Access API — nothing
   uploaded, nothing stored, which is already this repo's rule.
2. **Derive age from the document, not from `Date.now()`.** The signals already exist and are
   already measured elsewhere: an expired date in the body, a stamp older than the file's own mtime,
   a `SUPERSEDED` marker on a file still on disk. That last class is the sharpest — a document that
   says it is retired and is still being read.
3. **Say the number on the page.** *"629 of 1,185 files here are making a claim that has expired."*
   The wall is the argument; the number is the reason to look at the wall.

## The honest limit

This is one machine's corpus, and it is a corpus written by agents that this same person configured.
It is n of 1. The hook is a claim about a problem, not a measurement of how common it is elsewhere.
**Anyone can falsify it in thirty seconds by running the same command on their own directory** —
which is exactly why the hook should ship as something they run, not something they read.
