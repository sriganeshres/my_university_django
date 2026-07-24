#!/usr/bin/env python3
"""Enforce this repo's commit policy: <=100 changed lines per commit, and a
"<foldername>:<title>" subject whose body names the file(s) and function/class
touched. Used both as a git commit-msg hook and as a standalone check.

Usage:
    check_commit.py --staged                 # fail if staged diff > 100 lines
    check_commit.py --message FILE            # validate a commit message file
    check_commit.py --message-text SUBJECT BODY [BODY ...]
"""
import re
import subprocess
import sys

MAX_LINES = 100
SUBJECT_RE = re.compile(r"^[\w./-]+:\s*\S.+$")
FUNC_OR_CLASS_RE = re.compile(r"\w+\(\)|class\s+\w+")


def staged_line_count():
    out = subprocess.run(
        ["git", "diff", "--cached", "--shortstat"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    if not out:
        return 0
    ins = re.search(r"(\d+) insertion", out)
    dele = re.search(r"(\d+) deletion", out)
    return (int(ins.group(1)) if ins else 0) + (int(dele.group(1)) if dele else 0)


def staged_files():
    out = subprocess.run(
        ["git", "diff", "--cached", "--name-only"],
        capture_output=True, text=True, check=True,
    ).stdout.strip()
    return [f for f in out.splitlines() if f]


def check_staged():
    total = staged_line_count()
    if total > MAX_LINES:
        print(f"FAIL: staged diff changes {total} lines, limit is {MAX_LINES}.\n"
              f"Split this into smaller commits (e.g. stage fewer files, or use "
              f"'git add -N <file>' + 'git add -p <file>' to stage partial hunks).")
        return False
    print(f"OK: staged diff changes {total}/{MAX_LINES} lines.")
    return True


def check_message(subject, body_lines):
    ok = True

    if not SUBJECT_RE.match(subject.strip()):
        print(f"FAIL: subject line {subject!r} must look like '<foldername>:<title>' "
              f"(e.g. 'academics:add course update view').")
        ok = False
    else:
        print(f"OK: subject line follows '<foldername>:<title>' format.")

    body = "\n".join(body_lines).strip()
    if not body:
        print("FAIL: commit message body must name the file(s) and function/class "
              "touched (e.g. 'academics/views.py: add course_update()').")
        return False

    files = staged_files()
    if files:
        referenced = any(f in body for f in files)
        if not referenced:
            print(f"FAIL: body does not mention any staged file ({', '.join(files)}). "
                  f"Name the file(s) changed, e.g. 'path/to/file.py: add my_func()'.")
            ok = False
        else:
            print("OK: body references a changed file.")
    else:
        print("WARN: no staged files to cross-check body against (nothing staged?).")

    code_files = [f for f in files if f.endswith(".py")]
    if code_files and not FUNC_OR_CLASS_RE.search(body):
        print("FAIL: body must name a function (e.g. 'my_func()') or class "
              "(e.g. 'class MyModel') that was changed.")
        ok = False
    elif code_files:
        print("OK: body names a function or class.")

    return ok


def main(argv):
    if not argv:
        print(__doc__)
        return 2

    if argv[0] == "--staged":
        return 0 if check_staged() else 1

    if argv[0] == "--message" and len(argv) == 2:
        with open(argv[1]) as f:
            lines = f.read().splitlines()
        # Drop git's trailing comment lines (git includes a "# Please enter..." block).
        lines = [l for l in lines if not l.startswith("#")]
        if not lines:
            print("FAIL: empty commit message.")
            return 1
        subject, body_lines = lines[0], lines[1:]
        return 0 if check_message(subject, body_lines) else 1

    if argv[0] == "--message-text" and len(argv) >= 2:
        subject, body_lines = argv[1], argv[2:]
        return 0 if check_message(subject, body_lines) else 1

    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
