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
            data=json.dumps({
                "username": "taken",
                "email": "other@example.com",
                "password": "pw",
                "first_name": "Other",
                "last_name": "User",
                "role": "ADMIN",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(User.objects.filter(username="taken").count(), 1)

    def test_duplicate_email_returns_400(self):
        User.objects.create_user(username="first", email="dup@example.com", password="x", role="ADMIN")
        response = self.client.post(
            "/accounts/register/",
            data=json.dumps({
                "username": "second",
                "email": "dup@example.com",
                "password": "pw",
                "first_name": "Second",
                "last_name": "User",
                "role": "ADMIN",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username="second").exists())

    def test_get_not_allowed(self):
        response = self.client.get("/accounts/register/")
        self.assertEqual(response.status_code, 405)

    def test_invalid_role_returns_400(self):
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
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username="norole").exists())

    def test_missing_first_name_returns_400(self):
        response = self.client.post(
            "/accounts/register/",
            data=json.dumps({
                "username": "noname",
                "email": "noname@example.com",
                "password": "pw",
                "last_name": "Body",
                "role": "ADMIN",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username="noname").exists())

    def test_missing_semester_for_student_returns_400(self):
        response = self.client.post(
            "/accounts/register/",
            data=json.dumps({
                "username": "nosemester",
                "email": "nosemester@example.com",
                "password": "pw",
                "first_name": "No",
                "last_name": "Semester",
                "role": "STUDENT",
                "roll_number": "R999",
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        # Validated before the atomic user+profile creation, so no orphan
        # User row is left behind either.
        self.assertFalse(User.objects.filter(username="nosemester").exists())

    def test_register_professor_with_nonexistent_department_returns_400(self):
        response = self.client.post(
            "/accounts/register/",
            data=json.dumps({
                "username": "orphanprof",
                "email": "orphanprof@example.com",
                "password": "pw",
                "first_name": "Orphan",
                "last_name": "Prof",
                "role": "PROFESSOR",
                "employee_id": "E999",
                "department_id": 999999,
            }),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(User.objects.filter(username="orphanprof").exists())


class LoginUserTests(AccountsTestHelpers, TestCase):
    """POST /accounts/login/"""

    def setUp(self):
        self.user = User.objects.create_user(username="loginuser", password="correct-pw", role="STUDENT")

    def test_valid_credentials_logs_in(self):
        response = self.client.post(
            "/accounts/login/",
            data=json.dumps({"username": "loginuser", "password": "correct-pw"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["username"], "loginuser")
        self.assertEqual(data["role"], "STUDENT")

    def test_wrong_password_returns_400(self):
        response = self.client.post(
            "/accounts/login/",
            data=json.dumps({"username": "loginuser", "password": "wrong-pw"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_nonexistent_username_returns_400(self):
        response = self.client.post(
            "/accounts/login/",
            data=json.dumps({"username": "ghost", "password": "whatever"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_missing_password_returns_400(self):
        response = self.client.post(
            "/accounts/login/",
            data=json.dumps({"username": "loginuser"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_malformed_json_body_returns_400(self):
        response = self.client.post(
            "/accounts/login/",
            data="not json",
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_get_not_allowed(self):
        response = self.client.get("/accounts/login/")
        self.assertEqual(response.status_code, 405)

    def test_login_actually_establishes_session(self):
        self.client.post(
            "/accounts/login/",
            data=json.dumps({"username": "loginuser", "password": "correct-pw"}),
            content_type="application/json",
        )
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.id)


class LogoutUserTests(AccountsTestHelpers, TestCase):
    """POST /accounts/logout/"""

    def test_logout_clears_session(self):
        user = User.objects.create_user(username="logoutuser", password="x", role="STUDENT")
        self.client.force_login(user)
        response = self.client.post("/accounts/logout/")
        self.assertEqual(response.status_code, 200)
        profile_response = self.client.get("/accounts/profile/")
        self.assertEqual(profile_response.status_code, 401)

    def test_logout_without_session_is_a_no_op(self):
        response = self.client.post("/accounts/logout/")
        self.assertEqual(response.status_code, 200)

    def test_get_not_allowed(self):
        response = self.client.get("/accounts/logout/")
        self.assertEqual(response.status_code, 405)


class UserProfileTests(AccountsTestHelpers, TestCase):
    """GET /accounts/profile/"""

    def test_student_profile_fields(self):
        student = self.make_student(roll_number="R42", semester=5)
        self.client.force_login(student.user)
        data = self.client.get("/accounts/profile/").json()
        self.assertEqual(data["role"], "STUDENT")
        self.assertEqual(data["roll_number"], "R42")
        self.assertEqual(data["semester"], 5)

    def test_professor_profile_fields(self):
        dept = self.make_department()
        professor = self.make_professor(dept, employee_id="E7")
        self.client.force_login(professor.user)
        data = self.client.get("/accounts/profile/").json()
        self.assertEqual(data["role"], "PROFESSOR")
        self.assertEqual(data["employee_id"], "E7")
        self.assertEqual(data["department_id"], dept.id)

    def test_ta_profile_fields(self):
        ta_user = self.make_ta()
        TeachingAssistantProfile.objects.create(user=ta_user, department="Math")
        self.client.force_login(ta_user)
        data = self.client.get("/accounts/profile/").json()
        self.assertEqual(data["role"], "TA")
        self.assertEqual(data["department"], "Math")

    def test_admin_profile_fields(self):
        admin_user = self.make_admin()
        AdminProfile.objects.create(user=admin_user)
        self.client.force_login(admin_user)
        response = self.client.get("/accounts/profile/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["role"], "ADMIN")

    def test_anonymous_returns_401(self):
        response = self.client.get("/accounts/profile/")
        self.assertEqual(response.status_code, 401)

    def test_post_not_allowed(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self.client.post("/accounts/profile/")
        self.assertEqual(response.status_code, 405)

    def test_user_without_matching_profile_row_returns_404(self):
        # A STUDENT-role user with no StudentProfile row (e.g. created
        # directly via the ORM, bypassing create_user) is a data-integrity
        # edge case the view now degrades gracefully for.
        orphan = User.objects.create_user(username="orphan", password="x", role="STUDENT")
        self.client.force_login(orphan)
        response = self.client.get("/accounts/profile/")
        self.assertEqual(response.status_code, 404)


class ListUsersTests(AccountsTestHelpers, TestCase):
    """GET /accounts/users/"""

    def test_admin_sees_all_users(self):
        admin = self.make_admin()
        self.make_student(username="s1")
        self.make_student(username="s2", roll_number="R2")
        self.client.force_login(admin)
        data = self.client.get("/accounts/users/").json()["users"]
        self.assertEqual(len(data), 3)

    def test_empty_beyond_requester_never_happens_but_list_shape_is_correct(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        data = self.client.get("/accounts/users/").json()
        self.assertEqual([u["username"] for u in data["users"]], ["admin1"])

    def test_non_admin_forbidden(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self.client.get("/accounts/users/")
        self.assertEqual(response.status_code, 403)

    def test_anonymous_forbidden(self):
        response = self.client.get("/accounts/users/")
        self.assertEqual(response.status_code, 403)

    def test_post_not_allowed(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.post("/accounts/users/")
        self.assertEqual(response.status_code, 405)
