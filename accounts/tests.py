import json

from django.test import TestCase

from academics.models import Department
from .models import AdminProfile, ProfessorProfile, StudentProfile, TeachingAssistantProfile, User


class AccountsTestHelpers:
    """Shared object-creation helpers for accounts tests."""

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


class CreateUserTests(AccountsTestHelpers, TestCase):
    """POST /accounts/register/"""

    def test_register_student(self):
        response = self.client.post(
            "/accounts/register/",
            data=json.dumps({
                "username": "newstudent",
                "email": "newstudent@example.com",
                "password": "pw",
                "first_name": "New",
                "last_name": "Student",
                "role": "STUDENT",
                "roll_number": "R100",
                "semester": 3,
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(username="newstudent")
        self.assertEqual(user.role, "STUDENT")
        profile = StudentProfile.objects.get(user=user)
        self.assertEqual(profile.roll_number, "R100")
        self.assertEqual(profile.semester, 3)

    def test_register_professor(self):
        dept = self.make_department()
        response = self.client.post(
            "/accounts/register/",
            data=json.dumps({
                "username": "newprof",
                "email": "newprof@example.com",
                "password": "pw",
                "first_name": "New",
                "last_name": "Prof",
                "role": "PROFESSOR",
                "employee_id": "E200",
                "department_id": dept.id,
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(username="newprof")
        profile = ProfessorProfile.objects.get(user=user)
        self.assertEqual(profile.employee_id, "E200")
        self.assertEqual(profile.department_id, dept.id)

    def test_register_ta(self):
        response = self.client.post(
            "/accounts/register/",
            data=json.dumps({
                "username": "newta",
                "email": "newta@example.com",
                "password": "pw",
                "first_name": "New",
                "last_name": "TA",
                "role": "TA",
                "department": "Physics",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(username="newta")
        profile = TeachingAssistantProfile.objects.get(user=user)
        self.assertEqual(profile.department, "Physics")

    def test_register_admin(self):
        response = self.client.post(
            "/accounts/register/",
            data=json.dumps({
                "username": "newadmin",
                "email": "newadmin@example.com",
                "password": "pw",
                "first_name": "New",
                "last_name": "Admin",
                "role": "ADMIN",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(username="newadmin")
        self.assertTrue(AdminProfile.objects.filter(user=user).exists())

    def test_duplicate_username_returns_400(self):
        User.objects.create_user(username="taken", password="x", role="ADMIN")
        response = self.client.post(
            "/accounts/register/",
            data=json.dumps({"username": "taken", "email": "other@example.com", "password": "pw", "role": "ADMIN"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(User.objects.filter(username="taken").count(), 1)

    def test_duplicate_email_returns_400(self):
        User.objects.create_user(username="first", email="dup@example.com", password="x", role="ADMIN")
        response = self.client.post(
            "/accounts/register/",
            data=json.dumps({"username": "second", "email": "dup@example.com", "password": "pw", "role": "ADMIN"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username="second").exists())

    def test_get_not_allowed(self):
        response = self.client.get("/accounts/register/")
        self.assertEqual(response.status_code, 405)

    def test_invalid_role_creates_user_with_no_profile(self):
        # The match/case in create_user has no default branch, so a role
        # outside STUDENT/PROFESSOR/TA/ADMIN silently creates a bare User
        # with no profile row at all, rather than rejecting the request.
        response = self.client.post(
            "/accounts/register/",
            data=json.dumps({
                "username": "norole",
                "email": "norole@example.com",
                "password": "pw",
                "first_name": "No",
                "last_name": "Role",
                "role": "BOGUS",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        user = User.objects.get(username="norole")
        self.assertFalse(StudentProfile.objects.filter(user=user).exists())
        self.assertFalse(ProfessorProfile.objects.filter(user=user).exists())
        self.assertFalse(TeachingAssistantProfile.objects.filter(user=user).exists())
        self.assertFalse(AdminProfile.objects.filter(user=user).exists())

    def test_missing_first_name_raises_integrity_error(self):
        # first_name/last_name aren't nullable on the User model, but the
        # view passes data.get('first_name') straight through — omitting
        # either field 500s instead of failing cleanly.
        from django.db.utils import IntegrityError
        with self.assertRaises(IntegrityError):
            self.client.post(
                "/accounts/register/",
                data=json.dumps({
                    "username": "noname",
                    "email": "noname@example.com",
                    "password": "pw",
                    "role": "ADMIN",
                }),
                content_type="application/json",
            )

