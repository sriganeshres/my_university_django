---
name: commit-split
description: Split a large working-tree diff into multiple commits that each obey this repo's commit policy (<=100 changed lines, "<foldername>:<title>" message), without ever cutting a single function/class across two commits.
---

# Splitting a large diff into compliant commits

This repo's commit policy (see the `commit-check` skill and `scripts/check_commit.py`)
caps every commit at 100 changed lines and requires a `<foldername>:<title>` subject
whose body names the touched file(s) and function(s)/class(es). This skill is for the
case where the *actual* pending diff is bigger than that budget and needs to become
several commits — planned so that no commit slices a function or class definition in
half between two commits.

Do **not** re-implement the size/message validation here — always shell out to
`python3 scripts/check_commit.py` (see `commit-check`'s SKILL.md for its exact usage).
This skill is only about how to *partition* the diff; validation stays centralized.

## Algorithm

1. **Inventory the change.**
   `git status --porcelain` for the file list, `git diff --stat` for a size overview.

2. **Break each changed file into units.** A unit is one function or class (its full
   diff hunk), or — for hunks that don't fall inside any function/class (e.g. a
   changed import block, module-level constant, or docstring) — the smallest
   contiguous hunk of its own.

   - For a **modified** file, run `git diff -- <file>`. Git's builtin Python funcname
     heuristic prints the enclosing `def`/`class` on each hunk header
     (`@@ -10,7 +10,20 @@ def my_func():`) — use that to label each hunk's unit.
     A hunk with no such context (pure import/top-of-file changes) is its own unit.
   - For a **new** file, there's nothing to diff against, so split by reading the file
     and treating each top-level `def`/`class` block as a unit, plus one unit for
     everything above the first def/class (imports, module docstring, constants).
   - Record each unit's line count (`+`/`-` lines in its hunk, or line count of the
     block for a new file).

3. **Bin-pack units into commits**, in file order, greedily: add units to the current
   bin until the next unit would push the bin's total over 100 lines, then close the
   bin and start a new one. **Never split a unit across two bins.** If a single unit's
   own diff already exceeds 100 lines, stop and tell the user — that function's change
   is too large to split without cutting it, and needs either a manual exception or the
   function's change broken up by hand (e.g. sequential logical edits inside it), which
   this skill won't guess at.

4. **For each bin, stage exactly its units:**
   - If a bin is a whole file (every unit in that file is in this bin), `git add <file>`.
   - If a bin is a partial file (some but not all of that file's units), build a patch
     containing only the selected hunks and apply it to the index:
     ```bash
     git diff -- <file> > /tmp/full.patch   # inspect, then hand-edit to keep only the
                                             # hunks (each starts at a "@@ ... @@" line)
                                             # belonging to this bin's units
     git apply --cached /tmp/full.patch
     ```
     Use Read/Edit on the patch file to drop the unwanted hunks — each hunk is
     self-delimited by its `@@ ... @@` header and runs until the next `@@` or end of
     file, so deleting one is a clean block removal, never a mid-hunk cut.
   - For a new file split across bins, stage a partial version instead: copy the file,
     truncate it to just this bin's units (imports + the functions in this bin), `git
     add` that content for the target path (e.g. via `git show :<path> ... `, or by
     temporarily writing the trimmed content, `git add`ing it, then restoring the full
     file in the working tree for the next bin's turn — the working tree file must end
     up complete again after the *last* bin, since intermediate bins only affect the
     index, not what's on disk for the remaining units).

5. **Validate before every commit:**
   ```bash
   python3 scripts/check_commit.py --staged
   ```
   Must print `OK`. If it fails, the bin-packing in step 3 was wrong — re-check unit
   sizes, don't just shrink the message.

6. **Draft and validate the message**, naming every unit in this bin:
   ```bash
   python3 scripts/check_commit.py --message-text \
     "<foldername>:<title>" \
     "<file>: <what changed to func_a(), func_b(), class Foo>"
   ```
   Must print `OK`.

7. **Commit** with the validated subject/body, then move to the next bin. Repeat until
   `git status` shows nothing left uncommitted.

## Notes

- Prefer keeping bins file-aligned (whole files per commit) whenever a file's total
  diff already fits under 100 lines — only fall back to hunk-splitting within a file
  when the file alone busts the budget.
- If the user has files staged already from prior work, treat that staged state as
  intentional: unstage (`git restore --staged <file>`) before re-planning bins, so this
  skill's own staging steps are unambiguous.
- After the last commit, run `git status` and confirm the working tree is clean (or
  matches only what the user separately chose to leave uncommitted).
