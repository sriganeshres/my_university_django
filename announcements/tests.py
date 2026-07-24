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


