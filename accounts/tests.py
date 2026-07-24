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

