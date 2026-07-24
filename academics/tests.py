import json
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
from django.db.utils import IntegrityError
from django.test import TestCase, override_settings

from accounts.models import (
    AdminProfile,
    ProfessorProfile,
    StudentProfile,
    TeachingAssistantProfile,
    User,
)

from .models import Assignment, Course, Department, Enrollment, Submission

# Submission.file is a required FileField; writing through the real storage
# backend during tests would otherwise drop files under the project's cwd.
TEMP_MEDIA_ROOT = tempfile.mkdtemp(prefix="academics_test_media_")


class AcademicsTestHelpers:
    """Shared object-creation helpers for academics tests."""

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

    def make_course(self, department, professor, code="CS101", name="Intro to CS", credits=4):
        return Course.objects.create(
            code=code,
            name=name,
            description="...",
            credits=credits,
            department=department,
            instructor=professor,
        )

    def make_assignment(self, course, title="HW1", due_date="2026-12-31", weight=10.0):
        return Assignment.objects.create(
            course=course,
            title=title,
            description="...",
            due_date=due_date,
            weight=weight,
        )

    def make_enrollment(self, student, course):
        return Enrollment.objects.create(student=student, course=course)

    def make_submission(self, assignment, student, marks=None, filename="sub.txt"):
        return Submission.objects.create(
            assignment=assignment,
            student=student,
            file=SimpleUploadedFile(filename, b"file contents"),
            marks=marks,
        )


@override_settings(MEDIA_ROOT=TEMP_MEDIA_ROOT)
class AcademicsTestCase(AcademicsTestHelpers, TestCase):
    """Common base: redirects FileField writes to a throwaway temp dir."""


class HomeViewTests(AcademicsTestCase):
    """GET /academics/"""

    def test_returns_plain_text_not_json(self):
        response = self.client.get("/academics/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"Welcome to the Academics section!")
        self.assertTrue(response["Content-Type"].startswith("text/html"))

    def test_no_auth_required(self):
        response = self.client.get("/academics/")
        self.assertEqual(response.status_code, 200)


class DepartmentListTests(AcademicsTestCase):
    """GET /academics/departments/"""

    def test_empty_list_returns_200(self):
        response = self.client.get("/academics/departments/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {"departments": []})

    def test_returns_all_departments_with_code_and_name(self):
        self.make_department(code="CS", name="Computer Science")
        self.make_department(code="EE", name="Electrical Engineering")
        data = self.client.get("/academics/departments/").json()["departments"]
        self.assertEqual(len(data), 2)
        codes = {d["code"] for d in data}
        self.assertEqual(codes, {"CS", "EE"})

    def test_no_auth_required(self):
        response = self.client.get("/academics/departments/")
        self.assertEqual(response.status_code, 200)


class DepartmentDetailTests(AcademicsTestCase):
    """GET /academics/departments/<department_id>/"""

    def test_returns_counts(self):
        dept = self.make_department()
        prof = self.make_professor(dept)
        self.make_course(dept, prof)
        response = self.client.get(f"/academics/departments/{dept.id}/")
        self.assertEqual(response.status_code, 200)
        data = response.json()["department"]
        self.assertEqual(data["name"], dept.name)
        self.assertEqual(data["courses_count"], 1)
        self.assertEqual(data["professors_count"], 1)

    def test_zero_courses_and_professors(self):
        dept = self.make_department()
        data = self.client.get(f"/academics/departments/{dept.id}/").json()["department"]
        self.assertEqual(data["courses_count"], 0)
        self.assertEqual(data["professors_count"], 0)

    def test_nonexistent_id_returns_404(self):
        response = self.client.get("/academics/departments/999999/")
        self.assertEqual(response.status_code, 404)

    def test_no_auth_required(self):
        dept = self.make_department()
        response = self.client.get(f"/academics/departments/{dept.id}/")
        self.assertEqual(response.status_code, 200)


