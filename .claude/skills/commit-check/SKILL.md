---
name: commit-check
description: Validate a git commit against this repo's policy (<=100 changed lines, "<foldername>:<title>" message with file/function names) before it is created, and re-runnable to test future commits.
---

# Commit policy for this repo

Every commit in this project must satisfy two rules:

1. **Size limit** — no more than 100 changed lines (insertions + deletions) per commit. If a change is bigger, split it into multiple commits (by file, or by staging partial hunks with `git add -p`).
2. **Message format** — the subject line is `<foldername>:<title>` (e.g. `academics:add course update view`, `repo:add gitignore`). Use `repo` as the foldername for root-level files (`manage.py`, `.gitignore`, `CLAUDE.md`, etc.). The body (second `-m`) must name the specific file(s) changed; when a `.py` file is touched, it must also name the function(s)/class(es) changed in that file (docs-only/config-only commits are exempt from the function/class requirement), e.g.:

   ```
   git commit -m "academics:add course update view" \
              -m "academics/views.py: add course_update()"
   ```

## How to use this skill

Before running `git commit`, validate the staged change with `scripts/check_commit.py`:

```bash
# 1. Check the staged diff stays within the size budget
python3 scripts/check_commit.py --staged

# 2. Check a drafted message follows the format (no commit made, no files touched)
python3 scripts/check_commit.py --message-text \
  "academics:add course update view" \
  "academics/views.py: add course_update()"
```

Both must print `OK` (no `FAIL` lines) before running `git commit`. If `--staged` fails because too much is staged, unstage some files/hunks (`git restore --staged <file>` or `git add -p`) and split the work into more than one commit.

To validate an already-written commit message file (e.g. from a `commit-msg` hook), use `--message <path-to-message-file>` instead of `--message-text`.

This same script is what should be used to test any future commit in this repo — it has no dependency on what changed, so it works for any file/feature.
