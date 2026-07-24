# Test suite + bug fixes — summary

This project had no tests (`tests.py` in each app was an empty stub). This work added a
full test suite across all three apps, used the tests to surface real bugs in the view
layer, fixed those bugs, and committed everything in small, policy-compliant commits.

## What was added

| App | Tests | Covers |
|---|---|---|
| `announcements` | 50 | `home`, `announcement_list`, list-by-department/course, detail, create, update, delete, `csrf` |
| `accounts` | 33 | `create_user` (register), `login_user`, `logout_user`, `user_profile`, `list_users` |
| `academics` | 123 | departments, courses, enrollments, assignments, and submissions — full CRUD across the nested URL hierarchy |

**206 tests total**, all passing. Run them with:

```bash
python3 manage.py test            # everything
python3 manage.py test academics  # one app
```

Each test class targets one view (or a closely related group) and covers three things
for every endpoint: the happy path, the error paths the view already handles on purpose
(403/404/405), and edge cases — missing fields, malformed JSON, wrong-typed query
params, cross-parent mismatches in nested URLs, partial-update semantics, and so on.

## Bugs found and fixed

Writing edge-case tests surfaced several places where bad input caused an unhandled
500 instead of a clean error response, plus a couple of logic bugs. All of these were
fixed, not just documented — the tests now assert the corrected behavior.

**`announcements`**
- `announcement_create` / `announcement_update` crashed on missing `title`/`content`,
  malformed JSON, or a `department_id`/`course_id` that doesn't exist. Now return 400.
- `announcement_list_by_department` / `_by_course` crashed on a non-integer query
  param (e.g. `?department_id=abc`). Now return 400.

**`accounts`**
- `create_user` had no validation at all: an unrecognized `role` silently created a
  `User` with no profile row, and missing `first_name`/`last_name`/`semester`/etc.
  caused a raw `IntegrityError`. Now validates all required and role-specific fields
  up front, and wraps user+profile creation in `transaction.atomic()` so a bad request
  can never leave an orphaned `User` row.
- `login_user` crashed on malformed JSON or a missing `username`/`password`. Now
  returns 400.
- `user_profile` crashed if a user's role had no matching profile row (a data
  integrity edge case). Now returns 404.

**`academics`**
- `assignment_detail`, `assignment_update`, `assignment_delete`, `submission_list`,
  and `submission_detail` had URL patterns that didn't supply all the path parameters
  their view functions required — every request to these five endpoints raised an
  uncaught `TypeError`. Fixed by nesting the URLs correctly (`academics/urls.py`),
  matching the pattern already used for `course_detail` etc.
- `my_enrollments` let ADMIN users through its role check but then unconditionally
  read `request.user.student_profile`, which doesn't exist for admins — crashed for
  every admin request. Fixed to only apply the student-ownership check to STUDENT
  requests.
- `department_create` never set `Department.code`, so a second department created
  through the API collided on the unique constraint. Now requires and stores `code`,
  with a clean 400 on duplicates.
- `submit_assignment` had no duplicate-submission guard, so submitting twice for the
  same assignment hit `Submission`'s `unique_together` constraint. Now returns 400.

## How the work was committed

This repo enforces a commit policy (see `.claude/skills/commit-check`): every commit
must stay under 100 changed lines and use a `<foldername>:<title>` message whose body
names the file(s) and function(s)/class(es) touched.

Since writing ~2,000 lines of tests and fixing a dozen view functions produces diffs
far bigger than that, the work was split into commits aligned to class/function
boundaries using a second skill, `.claude/skills/commit-split`, built during this
session specifically for this purpose. It plans commits so no single commit ever cuts
a function or class in half, bin-packs those units under the 100-line cap, and
validates every commit against `scripts/check_commit.py` before creating it. The
result is on `main` as a sequence of small, reviewable commits rather than a handful
of giant ones.
