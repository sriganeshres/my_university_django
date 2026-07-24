from django.test import TestCase
import json
from .models import Announcement
from academics.models import Department, Course
from accounts.models import ProfessorProfile, StudentProfile, User


class AnnouncementTestHelpers:
    """Shared object-creation helpers for announcement tests."""

    def make_department(self, code="CS", name="Computer Science"):
        return Department.objects.create(code=code, name=name)

    def make_professor(self, department, username="prof1", employee_id="E1"):
        user = User.objects.create_user(username=username, password="x", role="PROFESSOR")
        return ProfessorProfile.objects.create(user=user, department=department, employee_id=employee_id)

    def make_student(self, username="stud1", roll_number="R1", semester=1):
        user = User.objects.create_user(username=username, password="x", role="STUDENT")
        return StudentProfile.objects.create(user=user, roll_number=roll_number, semester=semester)

    def make_admin(self, username="admin1"):
        return User.objects.create_user(username=username, password="x", role="ADMIN")

    def make_ta(self, username="ta1"):
        return User.objects.create_user(username=username, password="x", role="TA")

    def make_course(self, department, professor, code="CS101", name="Intro to CS"):
        return Course.objects.create(
            code=code,
            name=name,
            description="...",
            credits=4,
            department=department,
            instructor=professor,
        )


class AnnouncementListTests(AnnouncementTestHelpers, TestCase):
    """GET /announcements/announcements/"""

    def test_empty_list_returns_200_not_404(self):
        response = self.client.get("/announcements/announcements/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"announcements": []})

    def test_announcement_with_no_department_or_course(self):
        Announcement.objects.create(title="General", content="Hello Honey Bunny")
        response = self.client.get("/announcements/announcements/")
        item = response.json()["announcements"][0]
        self.assertIsNone(item["department_id"])
        self.assertIsNone(item["course_id"])

    def test_announcement_with_department_but_no_course(self):
        dept = self.make_department()
        Announcement.objects.create(title="Dept-wide", content="...", department=dept)
        item = self.client.get("/announcements/announcements/").json()["announcements"][0]
        self.assertEqual(item["department_id"], dept.id)
        self.assertIsNone(item["course_id"])

    def test_announcement_with_course_implies_department_is_still_independent(self):
        dept = self.make_department()
        prof = self.make_professor(dept)
        course = self.make_course(dept, prof)
        Announcement.objects.create(title="Course-only", content="...", course=course)
        item = self.client.get("/announcements/announcements/").json()["announcements"][0]
        self.assertEqual(item["course_id"], course.id)
        self.assertIsNone(item["department_id"])

    def test_returns_all_announcements_no_pagination(self):
        Announcement.objects.bulk_create([Announcement(title=f"A{i}", content="x") for i in range(50)])
        data = self.client.get("/announcements/announcements/").json()
        self.assertEqual(len(data["announcements"]), 50)

    def test_no_ordering_guaranteed(self):
        # Announcement has no Meta.ordering — assert membership, not list order.
        a1 = Announcement.objects.create(title="First", content="...")
        a2 = Announcement.objects.create(title="Second", content="...")
        ids = {item["id"] for item in self.client.get("/announcements/announcements/").json()["announcements"]}
        self.assertEqual(ids, {a1.id, a2.id})

    def test_no_method_restriction(self):
        # No @require_http_methods here, unlike create/update/delete — POST
        # still executes announcement_list instead of returning 405.
        response = self.client.post("/announcements/announcements/")
        self.assertEqual(response.status_code, 200)

    def test_no_auth_required(self):
        response = self.client.get("/announcements/announcements/")
        self.assertEqual(response.status_code, 200)


class AnnouncementListByDepartmentTests(AnnouncementTestHelpers, TestCase):
    """GET /announcements/announcements/department/?department_id=<id>"""

    def test_returns_only_matching_department(self):
        dept1 = self.make_department(code="CS", name="Computer Science")
        dept2 = self.make_department(code="EE", name="Electrical Engineering")
        match = Announcement.objects.create(title="CS news", content="...", department=dept1)
        Announcement.objects.create(title="EE news", content="...", department=dept2)

        response = self.client.get(f"/announcements/announcements/department/?department_id={dept1.id}")
        data = response.json()["announcements"]
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["id"], match.id)

    def test_nonexistent_department_id_returns_empty_list_not_404(self):
        response = self.client.get("/announcements/announcements/department/?department_id=999999")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"announcements": []})

    def test_missing_query_param_matches_announcements_with_null_department(self):
        # request.GET.get('department_id') is None when absent, so the filter
        # becomes department_id=None, matching department-less announcements.
        Announcement.objects.create(title="No dept", content="...")
        dept = self.make_department()
        Announcement.objects.create(title="Has dept", content="...", department=dept)

        response = self.client.get("/announcements/announcements/department/")
        data = response.json()["announcements"]
        self.assertEqual(len(data), 1)
        self.assertIsNone(data[0]["department_id"])

    def test_non_integer_department_id_returns_400(self):
        response = self.client.get("/announcements/announcements/department/?department_id=abc")
        self.assertEqual(response.status_code, 400)


class AnnouncementListByCourseTests(AnnouncementTestHelpers, TestCase):
    """GET /announcements/announcements/course/?course_id=<id>"""

    def test_returns_only_matching_course(self):
        dept = self.make_department()
        prof = self.make_professor(dept)
        course1 = self.make_course(dept, prof, code="CS101", name="Intro")
        course2 = self.make_course(dept, prof, code="CS102", name="Data Structures")
        match = Announcement.objects.create(title="CS101 news", content="...", course=course1)
        Announcement.objects.create(title="CS102 news", content="...", course=course2)

        response = self.client.get(f"/announcements/announcements/course/?course_id={course1.id}")
        data = response.json()["announcements"]
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["id"], match.id)

    def test_nonexistent_course_id_returns_empty_list_not_404(self):
        response = self.client.get("/announcements/announcements/course/?course_id=999999")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"announcements": []})

    def test_missing_query_param_matches_announcements_with_null_course(self):
        Announcement.objects.create(title="No course", content="...")
        dept = self.make_department()
        prof = self.make_professor(dept)
        course = self.make_course(dept, prof)
        Announcement.objects.create(title="Has course", content="...", course=course)

        response = self.client.get("/announcements/announcements/course/")
        data = response.json()["announcements"]
        self.assertEqual(len(data), 1)
        self.assertIsNone(data[0]["course_id"])

    def test_non_integer_course_id_returns_400(self):
        response = self.client.get("/announcements/announcements/course/?course_id=abc")
        self.assertEqual(response.status_code, 400)


class AnnouncementDetailTests(AnnouncementTestHelpers, TestCase):
    """GET /announcements/announcements/<id>/"""

    def test_existing_announcement_returns_full_fields(self):
        ann = Announcement.objects.create(title="Title", content="Body text")
        response = self.client.get(f"/announcements/announcements/{ann.id}/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["title"], "Title")
        self.assertEqual(data["content"], "Body text")

    def test_nonexistent_id_returns_404(self):
        response = self.client.get("/announcements/announcements/999999/")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json(), {"error": "Announcement not found."})

    def test_non_integer_id_in_url_404s_via_resolver(self):
        # <int:announcement_id> in urls.py rejects non-integer segments before
        # the view ever runs, so this is a different code path than the
        # "not found" JSON above (plain Django 404 page, not our JSON error).
        response = self.client.get("/announcements/announcements/abc/")
        self.assertEqual(response.status_code, 404)


class AnnouncementCreateTests(AnnouncementTestHelpers, TestCase):
    """POST /announcements/announcements/create/"""

    def setUp(self):
        self.dept = self.make_department()
        self.professor = self.make_professor(self.dept)

    def test_professor_can_create_announcement(self):
        self.client.force_login(self.professor.user)
        response = self.client.post(
            "/announcements/announcements/create/",
            data={"title": "New rule", "content": "..."},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Announcement.objects.count(), 1)
        self.assertEqual(Announcement.objects.get().title, "New rule")

    def test_ta_can_create_announcement(self):
        ta_user = self.make_ta()
        self.client.force_login(ta_user)
        response = self.client.post(
            "/announcements/announcements/create/",
            data={"title": "TA note", "content": "..."},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)

    def test_admin_can_create_announcement(self):
        admin_user = self.make_admin()
        self.client.force_login(admin_user)
        response = self.client.post(
            "/announcements/announcements/create/",
            data={"title": "Admin note", "content": "..."},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)

    def test_student_cannot_create_announcement(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self.client.post(
            "/announcements/announcements/create/",
            data={"title": "x", "content": "x"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Announcement.objects.count(), 0)

    def test_anonymous_cannot_create_announcement(self):
        response = self.client.post(
            "/announcements/announcements/create/",
            data={"title": "x", "content": "x"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_get_is_not_allowed(self):
        # @require_http_methods(["POST"]) rejects other verbs with 405.
        self.client.force_login(self.professor.user)
        response = self.client.get("/announcements/announcements/create/")
        self.assertEqual(response.status_code, 405)

    def test_missing_title_returns_400(self):
        self.client.force_login(self.professor.user)
        response = self.client.post(
            "/announcements/announcements/create/",
            data={"content": "..."},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Announcement.objects.count(), 0)

    def test_missing_content_returns_400(self):
        self.client.force_login(self.professor.user)
        response = self.client.post(
            "/announcements/announcements/create/",
            data={"title": "x"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_malformed_json_body_returns_400(self):
        self.client.force_login(self.professor.user)
        response = self.client.post(
            "/announcements/announcements/create/",
            data="not json",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_department_and_course_id_default_to_none_when_omitted(self):
        self.client.force_login(self.professor.user)
        response = self.client.post(
            "/announcements/announcements/create/",
            data={"title": "x", "content": "x"},
            content_type="application/json",
        )
        data = response.json()
        self.assertIsNone(data["department_id"])
        self.assertIsNone(data["course_id"])

    def test_nonexistent_department_id_returns_400(self):
        self.client.force_login(self.professor.user)
        response = self.client.post(
            "/announcements/announcements/create/",
            data={"title": "x", "content": "x", "department_id": 999999},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Announcement.objects.count(), 0)

    def test_nonexistent_course_id_returns_400(self):
        self.client.force_login(self.professor.user)
        response = self.client.post(
            "/announcements/announcements/create/",
            data={"title": "x", "content": "x", "course_id": 999999},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Announcement.objects.count(), 0)


class AnnouncementUpdateTests(AnnouncementTestHelpers, TestCase):
    """PUT /announcements/announcements/<id>/edit/"""

    def setUp(self):
        self.dept = self.make_department()
        self.professor = self.make_professor(self.dept)
        self.announcement = Announcement.objects.create(title="Old title", content="Old content")

    def _put(self, ann_id, data):
        return self.client.put(
            f"/announcements/announcements/{ann_id}/edit/",
            data=json.dumps(data),
            content_type="application/json",
        )

    def test_professor_can_update_announcement(self):
        self.client.force_login(self.professor.user)
        response = self._put(self.announcement.id, {"title": "New title"})
        self.assertEqual(response.status_code, 200)
        self.announcement.refresh_from_db()
        self.assertEqual(self.announcement.title, "New title")

    def test_partial_update_leaves_other_fields_untouched(self):
        self.client.force_login(self.professor.user)
        self._put(self.announcement.id, {"title": "New title"})
        self.announcement.refresh_from_db()
        self.assertEqual(self.announcement.content, "Old content")

    def test_student_cannot_update_announcement(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self._put(self.announcement.id, {"title": "Hacked"})
        self.assertEqual(response.status_code, 403)
        self.announcement.refresh_from_db()
        self.assertEqual(self.announcement.title, "Old title")

    def test_anonymous_cannot_update_announcement(self):
        response = self._put(self.announcement.id, {"title": "Hacked"})
        self.assertEqual(response.status_code, 403)

    def test_nonexistent_id_returns_404(self):
        self.client.force_login(self.professor.user)
        response = self._put(999999, {"title": "x"})
        self.assertEqual(response.status_code, 404)

    def test_get_is_not_allowed(self):
        self.client.force_login(self.professor.user)
        response = self.client.get(f"/announcements/announcements/{self.announcement.id}/edit/")
        self.assertEqual(response.status_code, 405)

    def test_department_id_explicit_null_clears_department(self):
        dept = self.make_department(code="EE", name="Electrical Engineering")
        self.announcement.department = dept
        self.announcement.save()

        self.client.force_login(self.professor.user)
        self._put(self.announcement.id, {"department_id": None})
        self.announcement.refresh_from_db()
        self.assertIsNone(self.announcement.department_id)

    def test_department_id_absent_leaves_department_untouched(self):
        dept = self.make_department(code="EE", name="Electrical Engineering")
        self.announcement.department = dept
        self.announcement.save()

        self.client.force_login(self.professor.user)
        self._put(self.announcement.id, {"title": "New title"})
        self.announcement.refresh_from_db()
        self.assertEqual(self.announcement.department_id, dept.id)

    def test_nonexistent_department_id_returns_400(self):
        self.client.force_login(self.professor.user)
        response = self._put(self.announcement.id, {"department_id": 999999})
        self.assertEqual(response.status_code, 400)
        self.announcement.refresh_from_db()
        self.assertIsNone(self.announcement.department_id)

    def test_nonexistent_course_id_returns_400(self):
        self.client.force_login(self.professor.user)
        response = self._put(self.announcement.id, {"course_id": 999999})
        self.assertEqual(response.status_code, 400)

    def test_malformed_json_body_returns_400(self):
        self.client.force_login(self.professor.user)
        response = self.client.put(
            f"/announcements/announcements/{self.announcement.id}/edit/",
            data="not json",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)


class AnnouncementDeleteTests(AnnouncementTestHelpers, TestCase):
    """DELETE /announcements/announcements/<id>/delete/"""

    def setUp(self):
        self.dept = self.make_department()
        self.professor = self.make_professor(self.dept)
        self.announcement = Announcement.objects.create(title="To delete", content="...")

    def test_professor_can_delete_announcement(self):
        self.client.force_login(self.professor.user)
        response = self.client.delete(f"/announcements/announcements/{self.announcement.id}/delete/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Announcement.objects.filter(id=self.announcement.id).exists())

    def test_student_cannot_delete_announcement(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self.client.delete(f"/announcements/announcements/{self.announcement.id}/delete/")
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Announcement.objects.filter(id=self.announcement.id).exists())

    def test_anonymous_cannot_delete_announcement(self):
        response = self.client.delete(f"/announcements/announcements/{self.announcement.id}/delete/")
        self.assertEqual(response.status_code, 403)

    def test_nonexistent_id_returns_404(self):
        self.client.force_login(self.professor.user)
        response = self.client.delete("/announcements/announcements/999999/delete/")
        self.assertEqual(response.status_code, 404)

    def test_get_is_not_allowed(self):
        self.client.force_login(self.professor.user)
        response = self.client.get(f"/announcements/announcements/{self.announcement.id}/delete/")
        self.assertEqual(response.status_code, 405)

    def test_deleting_announcement_does_not_cascade_to_course_or_department(self):
        dept = self.make_department(code="EE", name="Electrical Engineering")
        course = self.make_course(dept, self.professor, code="EE101", name="Circuits")
        self.announcement.department = dept
        self.announcement.course = course
        self.announcement.save()

        self.client.force_login(self.professor.user)
        self.client.delete(f"/announcements/announcements/{self.announcement.id}/delete/")

        self.assertTrue(Department.objects.filter(id=dept.id).exists())
        self.assertTrue(Course.objects.filter(id=course.id).exists())


class HomeViewTests(TestCase):
    """GET /announcements/"""

    def test_returns_welcome_message_and_endpoints(self):
        response = self.client.get("/announcements/")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("message", data)
        self.assertIn("endpoints", data)


class CsrfViewTests(TestCase):
    """GET /csrf/"""

    def test_sets_csrf_cookie(self):
        response = self.client.get("/csrf/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("csrftoken", response.cookies)
