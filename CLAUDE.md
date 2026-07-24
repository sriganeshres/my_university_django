# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Commands

This is a Django 6.0 project with no requirements file, virtualenv, or test runner config checked in — dependencies (Django, httpx) are installed directly into the active Python environment.

```bash
# Run the dev server
python3 manage.py runserver

# Apply / create migrations after model changes
python3 manage.py makemigrations
python3 manage.py migrate

# Run all tests
python3 manage.py test

# Run a single app's tests
python3 manage.py test accounts

# Sanity-check the project (routing, models, etc.)
python3 manage.py check
```

`python3 manage.py check` passes cleanly.

## Architecture

Standard Django multi-app layout, project package `my_university/` (settings/urls/wsgi/asgi only, no views of its own). Three domain apps, each with `models.py`, `views.py` (function-based, no serializers/forms — views hand-parse `json.loads(request.body)` and return `JsonResponse` directly), and `urls.py`:

- **accounts** — custom user model and auth endpoints, mounted at `/accounts/`.
  - `User(AbstractUser)` has a `role` field (`STUDENT` / `PROFESSOR` / `TA` / `ADMIN`) and is `AUTH_USER_MODEL` (settings.py:85).
  - Each role has a dedicated one-to-one profile model: `StudentProfile`, `ProfessorProfile`, `TeachingAssistantProfile`, `AdminProfile`. `create_user` (accounts/views.py) creates the `User` then branches on `role` via `match/case` to create the matching profile row — any new role needs a case added here.
  - `accounts/decorators.py` defines `require_role(allowed_roles)`, the shared authorization decorator used across apps (checks `request.user.is_authenticated` and `request.user.role`). Session-based auth via `django.contrib.auth.login/logout`, not tokens.
- **academics** — courses/departments domain, mounted at `/academics/`.
  - Model chain: `Department` → `Course` (FK to `Department` and to `accounts.ProfessorProfile` as instructor) → `Assignment` → `Submission` (FK to `Assignment` and `accounts.StudentProfile`); `Enrollment` links `StudentProfile` ↔ `Course` (unique together).
  - URLs are nested/hierarchical: `departments/<id>/courses/<id>/assignments/<id>/submissions/<id>/...`, so most views take multiple ID path params and re-validate parentage via chained `get_object_or_404` filters (e.g. `course_id=course_id, department_id=department_id`) rather than trusting a single ID.
  - Role gating follows real-world responsibility: ADMIN manages departments; ADMIN/PROFESSOR manage courses; TA/PROFESSOR manage assignments; STUDENT manages their own enrollments/submissions; grading is PROFESSOR/TA/ADMIN.
- **announcements** — mounted at `/announcements/`, optionally scoped to a `Department` and/or `Course` via nullable FKs. Also owns the top-level `/csrf/` endpoint (`announcements/views.py:csrf`, wired in `my_university/urls.py`) used to seed the CSRF cookie for the JSON API.

Cross-app FKs are referenced by app label string (e.g. `'accounts.ProfessorProfile'`, `'academics.Department'`) rather than importing the model class, which is what lets `academics` depend on `accounts` and `announcements` depend on `academics` without import cycles.

## Notable conventions

- `Course` and `Department` both expose their human-readable identifier as a `code` field (not `course_code`) — API request/response JSON keys use `code` to match.
- `Submission.marks` (academics/models.py) is nullable, set via `grade_submission`; a submission with `marks=None` hasn't been graded yet.
- `announcements` list-by-department/course filtering is via query string (`?department_id=`/`?course_id=`), not URL path segments — see `announcements/urls.py` and the matching views.
