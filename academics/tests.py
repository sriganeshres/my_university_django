import json
import tempfile

from django.core.files.uploadedfile import SimpleUploadedFile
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


class DepartmentCreateTests(AcademicsTestCase):
    """POST /academics/departments/create/"""

    def test_admin_can_create_department(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.post(
            "/academics/departments/create/",
            data=json.dumps({"name": "Physics", "code": "PHY"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Department.objects.count(), 1)
        dept = Department.objects.get()
        self.assertEqual(dept.name, "Physics")
        self.assertEqual(dept.code, "PHY")

    def test_non_admin_forbidden(self):
        dept = self.make_department()
        prof = self.make_professor(dept)
        self.client.force_login(prof.user)
        response = self.client.post(
            "/academics/departments/create/",
            data=json.dumps({"name": "Physics", "code": "PHY"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Department.objects.count(), 1)

    def test_anonymous_forbidden(self):
        response = self.client.post(
            "/academics/departments/create/",
            data=json.dumps({"name": "Physics", "code": "PHY"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 403)

    def test_get_not_allowed(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.get("/academics/departments/create/")
        self.assertEqual(response.status_code, 405)

    def test_missing_name_returns_400(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.post(
            "/academics/departments/create/",
            data=json.dumps({"code": "PHY"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Department.objects.count(), 0)

    def test_missing_code_returns_400(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.post(
            "/academics/departments/create/",
            data=json.dumps({"name": "Physics"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Department.objects.count(), 0)

    def test_duplicate_code_returns_400(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        self.client.post(
            "/academics/departments/create/",
            data=json.dumps({"name": "Physics", "code": "PHY"}),
            content_type="application/json",
        )
        response = self.client.post(
            "/academics/departments/create/",
            data=json.dumps({"name": "Physics II", "code": "PHY"}),
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Department.objects.count(), 1)


class DepartmentUpdateTests(AcademicsTestCase):
    """PUT /academics/departments/<department_id>/edit/"""

    def setUp(self):
        self.admin = self.make_admin()
        self.dept = self.make_department(code="CS", name="Computer Science")

    def _put(self, dept_id, data):
        return self.client.put(
            f"/academics/departments/{dept_id}/edit/",
            data=json.dumps(data),
            content_type="application/json",
        )

    def test_admin_can_update_name(self):
        self.client.force_login(self.admin)
        response = self._put(self.dept.id, {"name": "Comp Sci"})
        self.assertEqual(response.status_code, 200)
        self.dept.refresh_from_db()
        self.assertEqual(self.dept.name, "Comp Sci")

    def test_partial_update_with_empty_body_preserves_name(self):
        self.client.force_login(self.admin)
        self._put(self.dept.id, {})
        self.dept.refresh_from_db()
        self.assertEqual(self.dept.name, "Computer Science")

    def test_non_admin_forbidden(self):
        prof = self.make_professor(self.dept)
        self.client.force_login(prof.user)
        response = self._put(self.dept.id, {"name": "Hacked"})
        self.assertEqual(response.status_code, 403)
        self.dept.refresh_from_db()
        self.assertEqual(self.dept.name, "Computer Science")

    def test_anonymous_forbidden(self):
        response = self._put(self.dept.id, {"name": "Hacked"})
        self.assertEqual(response.status_code, 403)

    def test_nonexistent_id_returns_404(self):
        self.client.force_login(self.admin)
        response = self._put(999999, {"name": "x"})
        self.assertEqual(response.status_code, 404)

    def test_get_not_allowed(self):
        self.client.force_login(self.admin)
        response = self.client.get(f"/academics/departments/{self.dept.id}/edit/")
        self.assertEqual(response.status_code, 405)


class DepartmentDeleteTests(AcademicsTestCase):
    """DELETE /academics/departments/<department_id>/delete/"""

    def setUp(self):
        self.admin = self.make_admin()
        self.dept = self.make_department()

    def test_admin_can_delete_department(self):
        self.client.force_login(self.admin)
        response = self.client.delete(f"/academics/departments/{self.dept.id}/delete/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Department.objects.filter(id=self.dept.id).exists())

    def test_deleting_department_cascades_to_courses(self):
        prof = self.make_professor(self.dept)
        course = self.make_course(self.dept, prof)
        self.client.force_login(self.admin)
        self.client.delete(f"/academics/departments/{self.dept.id}/delete/")
        self.assertFalse(Course.objects.filter(id=course.id).exists())

    def test_non_admin_forbidden(self):
        prof = self.make_professor(self.dept)
        self.client.force_login(prof.user)
        response = self.client.delete(f"/academics/departments/{self.dept.id}/delete/")
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Department.objects.filter(id=self.dept.id).exists())

    def test_anonymous_forbidden(self):
        response = self.client.delete(f"/academics/departments/{self.dept.id}/delete/")
        self.assertEqual(response.status_code, 403)

    def test_nonexistent_id_returns_404(self):
        self.client.force_login(self.admin)
        response = self.client.delete("/academics/departments/999999/delete/")
        self.assertEqual(response.status_code, 404)


class CourseListTests(AcademicsTestCase):
    """GET /academics/departments/<department_id>/courses/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)

    def test_empty_list_returns_200(self):
        response = self.client.get(f"/academics/departments/{self.dept.id}/courses/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["courses"], [])

    def test_returns_courses_for_department(self):
        self.make_course(self.dept, self.prof, code="CS101", name="Intro")
        data = self.client.get(f"/academics/departments/{self.dept.id}/courses/").json()
        self.assertEqual(len(data["courses"]), 1)
        self.assertEqual(data["courses"][0]["code"], "CS101")

    def test_nonexistent_department_returns_404(self):
        response = self.client.get("/academics/departments/999999/courses/")
        self.assertEqual(response.status_code, 404)

    def test_no_auth_required(self):
        response = self.client.get(f"/academics/departments/{self.dept.id}/courses/")
        self.assertEqual(response.status_code, 200)


class CourseDetailTests(AcademicsTestCase):
    """GET /academics/departments/<department_id>/courses/<course_id>/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)

    def test_returns_course_with_instructor_and_counts(self):
        response = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/"
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()["course"]
        self.assertEqual(data["code"], self.course.code)
        self.assertEqual(data["instructor"]["email"], self.prof.user.email)
        self.assertEqual(data["total_students_enrolled"], 0)
        self.assertEqual(data["total_assignments"], 0)

    def test_course_under_wrong_department_returns_404(self):
        other_dept = self.make_department(code="EE", name="Electrical Engineering")
        response = self.client.get(
            f"/academics/departments/{other_dept.id}/courses/{self.course.id}/"
        )
        self.assertEqual(response.status_code, 404)

    def test_nonexistent_course_returns_404(self):
        response = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/999999/"
        )
        self.assertEqual(response.status_code, 404)

    def test_no_auth_required(self):
        response = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/"
        )
        self.assertEqual(response.status_code, 200)


class CourseCreateTests(AcademicsTestCase):
    """POST /academics/departments/<department_id>/courses/create/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)

    def _post(self, dept_id, data):
        return self.client.post(
            f"/academics/departments/{dept_id}/courses/create/",
            data=json.dumps(data),
            content_type="application/json",
        )

    def test_admin_can_create_course(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self._post(self.dept.id, {
            "name": "Data Structures",
            "code": "CS102",
            "credits": 4,
            "instructor_id": self.prof.id,
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Course.objects.count(), 1)

    def test_professor_can_create_course(self):
        self.client.force_login(self.prof.user)
        response = self._post(self.dept.id, {
            "name": "Data Structures",
            "code": "CS102",
            "credits": 4,
            "instructor_id": self.prof.id,
        })
        self.assertEqual(response.status_code, 201)

    def test_student_forbidden(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self._post(self.dept.id, {
            "name": "Data Structures",
            "code": "CS102",
            "credits": 4,
            "instructor_id": self.prof.id,
        })
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Course.objects.count(), 0)

    def test_anonymous_forbidden(self):
        response = self._post(self.dept.id, {
            "name": "Data Structures",
            "code": "CS102",
            "credits": 4,
            "instructor_id": self.prof.id,
        })
        self.assertEqual(response.status_code, 403)

    def test_nonexistent_department_returns_404(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self._post(999999, {
            "name": "Data Structures",
            "code": "CS102",
            "credits": 4,
            "instructor_id": self.prof.id,
        })
        self.assertEqual(response.status_code, 404)

    def test_zero_credits_allowed(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self._post(self.dept.id, {
            "name": "Seminar",
            "code": "CS999",
            "credits": 0,
            "instructor_id": self.prof.id,
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["course"]["credits"], 0)

    def test_get_not_allowed(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.get(f"/academics/departments/{self.dept.id}/courses/create/")
        self.assertEqual(response.status_code, 405)


class CourseUpdateTests(AcademicsTestCase):
    """PUT /academics/departments/<department_id>/courses/<course_id>/edit/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof, code="CS101", name="Intro", credits=3)

    def _put(self, dept_id, course_id, data):
        return self.client.put(
            f"/academics/departments/{dept_id}/courses/{course_id}/edit/",
            data=json.dumps(data),
            content_type="application/json",
        )

    def test_admin_can_update_course(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self._put(self.dept.id, self.course.id, {"credits": 5})
        self.assertEqual(response.status_code, 200)
        self.course.refresh_from_db()
        self.assertEqual(self.course.credits, 5)

    def test_partial_update_preserves_unset_fields(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        self._put(self.dept.id, self.course.id, {"credits": 5})
        self.course.refresh_from_db()
        self.assertEqual(self.course.name, "Intro")
        self.assertEqual(self.course.code, "CS101")

    def test_instructor_id_only_updated_when_present(self):
        other_prof = self.make_professor(self.dept, username="prof2", employee_id="E2")
        admin = self.make_admin()
        self.client.force_login(admin)
        self._put(self.dept.id, self.course.id, {"instructor_id": other_prof.id})
        self.course.refresh_from_db()
        self.assertEqual(self.course.instructor_id, other_prof.id)

    def test_student_forbidden(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self._put(self.dept.id, self.course.id, {"credits": 5})
        self.assertEqual(response.status_code, 403)
        self.course.refresh_from_db()
        self.assertEqual(self.course.credits, 3)

    def test_anonymous_forbidden(self):
        response = self._put(self.dept.id, self.course.id, {"credits": 5})
        self.assertEqual(response.status_code, 403)

    def test_course_under_wrong_department_returns_404(self):
        other_dept = self.make_department(code="EE", name="Electrical Engineering")
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self._put(other_dept.id, self.course.id, {"credits": 5})
        self.assertEqual(response.status_code, 404)


class CourseDeleteTests(AcademicsTestCase):
    """DELETE /academics/departments/<department_id>/courses/<course_id>/delete/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)

    def test_admin_can_delete_course(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.delete(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/delete/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Course.objects.filter(id=self.course.id).exists())

    def test_student_forbidden(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self.client.delete(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/delete/"
        )
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Course.objects.filter(id=self.course.id).exists())

    def test_anonymous_forbidden(self):
        response = self.client.delete(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/delete/"
        )
        self.assertEqual(response.status_code, 403)

    def test_course_under_wrong_department_returns_404(self):
        other_dept = self.make_department(code="EE", name="Electrical Engineering")
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.delete(
            f"/academics/departments/{other_dept.id}/courses/{self.course.id}/delete/"
        )
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Course.objects.filter(id=self.course.id).exists())


class AssignmentListTests(AcademicsTestCase):
    """GET /academics/departments/<department_id>/courses/<course_id>/assignments/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)

    def test_empty_list_returns_200(self):
        response = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/assignments/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["assignments"], [])

    def test_returns_assignments_for_course(self):
        self.make_assignment(self.course, title="HW1")
        data = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/assignments/"
        ).json()
        self.assertEqual(len(data["assignments"]), 1)
        self.assertEqual(data["assignments"][0]["title"], "HW1")

    def test_course_under_wrong_department_returns_404(self):
        other_dept = self.make_department(code="EE", name="Electrical Engineering")
        response = self.client.get(
            f"/academics/departments/{other_dept.id}/courses/{self.course.id}/assignments/"
        )
        self.assertEqual(response.status_code, 404)

    def test_no_auth_required(self):
        response = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/assignments/"
        )
        self.assertEqual(response.status_code, 200)


class AssignmentDetailTests(AcademicsTestCase):
    """GET /academics/departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)
        self.assignment = self.make_assignment(self.course, title="HW1")

    def _url(self, department_id, course_id, assignment_id):
        return f"/academics/departments/{department_id}/courses/{course_id}/assignments/{assignment_id}/"

    def test_returns_assignment_details(self):
        response = self.client.get(self._url(self.dept.id, self.course.id, self.assignment.id))
        self.assertEqual(response.status_code, 200)
        data = response.json()["assignment"]
        self.assertEqual(data["title"], "HW1")
        self.assertEqual(data["total_submissions"], 0)

    def test_assignment_under_wrong_course_returns_404(self):
        other_course = self.make_course(self.dept, self.prof, code="CS102", name="Other")
        response = self.client.get(self._url(self.dept.id, other_course.id, self.assignment.id))
        self.assertEqual(response.status_code, 404)

    def test_nonexistent_id_returns_404(self):
        response = self.client.get(self._url(self.dept.id, self.course.id, 999999))
        self.assertEqual(response.status_code, 404)

    def test_no_auth_required(self):
        response = self.client.get(self._url(self.dept.id, self.course.id, self.assignment.id))
        self.assertEqual(response.status_code, 200)


class AssignmentCreateTests(AcademicsTestCase):
    """POST /academics/departments/<department_id>/courses/<course_id>/assignments/create/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)

    def _post(self, dept_id, course_id, data):
        return self.client.post(
            f"/academics/departments/{dept_id}/courses/{course_id}/assignments/create/",
            data=json.dumps(data),
            content_type="application/json",
        )

    def test_professor_can_create_assignment(self):
        self.client.force_login(self.prof.user)
        response = self._post(self.dept.id, self.course.id, {
            "title": "HW1", "due_date": "2026-12-31",
        })
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Assignment.objects.count(), 1)

    def test_ta_can_create_assignment(self):
        ta = self.make_ta()
        self.client.force_login(ta)
        response = self._post(self.dept.id, self.course.id, {
            "title": "HW1", "due_date": "2026-12-31",
        })
        self.assertEqual(response.status_code, 201)

    def test_admin_forbidden(self):
        # Unlike course/department create, this view's allowed roles are
        # only ["TA", "PROFESSOR"] -- ADMIN is not included.
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self._post(self.dept.id, self.course.id, {
            "title": "HW1", "due_date": "2026-12-31",
        })
        self.assertEqual(response.status_code, 403)

    def test_student_forbidden(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self._post(self.dept.id, self.course.id, {
            "title": "HW1", "due_date": "2026-12-31",
        })
        self.assertEqual(response.status_code, 403)

    def test_anonymous_forbidden(self):
        response = self._post(self.dept.id, self.course.id, {
            "title": "HW1", "due_date": "2026-12-31",
        })
        self.assertEqual(response.status_code, 403)

    def test_course_under_wrong_department_returns_404(self):
        other_dept = self.make_department(code="EE", name="Electrical Engineering")
        self.client.force_login(self.prof.user)
        response = self._post(other_dept.id, self.course.id, {
            "title": "HW1", "due_date": "2026-12-31",
        })
        self.assertEqual(response.status_code, 404)

    def test_default_weight_used_when_omitted(self):
        self.client.force_login(self.prof.user)
        response = self._post(self.dept.id, self.course.id, {
            "title": "HW1", "due_date": "2026-12-31",
        })
        self.assertEqual(response.json()["assignment"]["weight"], 10.0)

    def test_zero_weight_allowed(self):
        self.client.force_login(self.prof.user)
        response = self._post(self.dept.id, self.course.id, {
            "title": "HW1", "due_date": "2026-12-31", "weight": 0,
        })
        self.assertEqual(response.json()["assignment"]["weight"], 0)


class AssignmentUpdateTests(AcademicsTestCase):
    """PUT /academics/departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/edit/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)
        self.assignment = self.make_assignment(self.course, title="HW1", weight=10.0)

    def _put(self, department_id, course_id, assignment_id, data):
        return self.client.put(
            f"/academics/departments/{department_id}/courses/{course_id}/assignments/{assignment_id}/edit/",
            data=json.dumps(data),
            content_type="application/json",
        )

    def test_professor_can_update_assignment(self):
        self.client.force_login(self.prof.user)
        response = self._put(self.dept.id, self.course.id, self.assignment.id, {"weight": 25.5})
        self.assertEqual(response.status_code, 200)
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.weight, 25.5)

    def test_ta_can_update_assignment(self):
        ta = self.make_ta()
        self.client.force_login(ta)
        response = self._put(self.dept.id, self.course.id, self.assignment.id, {"weight": 30.0})
        self.assertEqual(response.status_code, 200)

    def test_partial_update_preserves_unset_fields(self):
        self.client.force_login(self.prof.user)
        self._put(self.dept.id, self.course.id, self.assignment.id, {"weight": 25.5})
        self.assignment.refresh_from_db()
        self.assertEqual(self.assignment.title, "HW1")

    def test_student_forbidden(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self._put(self.dept.id, self.course.id, self.assignment.id, {"weight": 30.0})
        self.assertEqual(response.status_code, 403)

    def test_anonymous_forbidden(self):
        response = self._put(self.dept.id, self.course.id, self.assignment.id, {"weight": 30.0})
        self.assertEqual(response.status_code, 403)

    def test_assignment_under_wrong_course_returns_404(self):
        other_course = self.make_course(self.dept, self.prof, code="CS102", name="Other")
        self.client.force_login(self.prof.user)
        response = self._put(self.dept.id, other_course.id, self.assignment.id, {"weight": 30.0})
        self.assertEqual(response.status_code, 404)


class AssignmentDeleteTests(AcademicsTestCase):
    """DELETE /academics/departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/delete/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)
        self.assignment = self.make_assignment(self.course)

    def _url(self, department_id, course_id, assignment_id):
        return f"/academics/departments/{department_id}/courses/{course_id}/assignments/{assignment_id}/delete/"

    def test_professor_can_delete_assignment(self):
        self.client.force_login(self.prof.user)
        response = self.client.delete(self._url(self.dept.id, self.course.id, self.assignment.id))
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Assignment.objects.filter(id=self.assignment.id).exists())

    def test_student_forbidden(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self.client.delete(self._url(self.dept.id, self.course.id, self.assignment.id))
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Assignment.objects.filter(id=self.assignment.id).exists())

    def test_anonymous_forbidden(self):
        response = self.client.delete(self._url(self.dept.id, self.course.id, self.assignment.id))
        self.assertEqual(response.status_code, 403)

    def test_assignment_under_wrong_course_returns_404(self):
        other_course = self.make_course(self.dept, self.prof, code="CS102", name="Other")
        self.client.force_login(self.prof.user)
        response = self.client.delete(self._url(self.dept.id, other_course.id, self.assignment.id))
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Assignment.objects.filter(id=self.assignment.id).exists())


class EnrollmentListTests(AcademicsTestCase):
    """GET /academics/departments/<department_id>/courses/<course_id>/enrollments/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)

    def test_admin_can_list_enrollments(self):
        student = self.make_student()
        self.make_enrollment(student, self.course)
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/enrollments/"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["students"]), 1)

    def test_professor_can_list_enrollments(self):
        self.client.force_login(self.prof.user)
        response = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/enrollments/"
        )
        self.assertEqual(response.status_code, 200)

    def test_ta_can_list_enrollments(self):
        ta = self.make_ta()
        self.client.force_login(ta)
        response = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/enrollments/"
        )
        self.assertEqual(response.status_code, 200)

    def test_student_forbidden(self):
        student = self.make_student()
        self.client.force_login(student.user)
        response = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/enrollments/"
        )
        self.assertEqual(response.status_code, 403)

    def test_anonymous_forbidden(self):
        response = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/enrollments/"
        )
        self.assertEqual(response.status_code, 403)

    def test_empty_list_returns_200(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.get(
            f"/academics/departments/{self.dept.id}/courses/{self.course.id}/enrollments/"
        )
        self.assertEqual(response.json()["students"], [])

    def test_course_under_wrong_department_returns_404(self):
        other_dept = self.make_department(code="EE", name="Electrical Engineering")
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.get(
            f"/academics/departments/{other_dept.id}/courses/{self.course.id}/enrollments/"
        )
        self.assertEqual(response.status_code, 404)


class MyEnrollmentsTests(AcademicsTestCase):
    """GET /academics/students/<student_id>/enrollments/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)
        self.student = self.make_student()
        self.make_enrollment(self.student, self.course)

    def test_student_can_view_own_enrollments(self):
        self.client.force_login(self.student.user)
        response = self.client.get(f"/academics/students/{self.student.id}/enrollments/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["courses"]), 1)

    def test_student_forbidden_from_other_students_enrollments(self):
        other_student = self.make_student(username="stud2", roll_number="R2")
        self.client.force_login(other_student.user)
        response = self.client.get(f"/academics/students/{self.student.id}/enrollments/")
        self.assertEqual(response.status_code, 403)

    def test_professor_forbidden_by_role_decorator(self):
        # require_role only allows ADMIN/STUDENT here.
        self.client.force_login(self.prof.user)
        response = self.client.get(f"/academics/students/{self.student.id}/enrollments/")
        self.assertEqual(response.status_code, 403)

    def test_anonymous_forbidden(self):
        response = self.client.get(f"/academics/students/{self.student.id}/enrollments/")
        self.assertEqual(response.status_code, 403)

    def test_admin_can_view_any_students_enrollments(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self.client.get(f"/academics/students/{self.student.id}/enrollments/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["courses"]), 1)


class EnrollmentCreateTests(AcademicsTestCase):
    """POST /academics/departments/<department_id>/courses/<course_id>/enroll/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)
        self.student = self.make_student()

    def _post(self, dept_id, course_id, data):
        return self.client.post(
            f"/academics/departments/{dept_id}/courses/{course_id}/enroll/",
            data=json.dumps(data),
            content_type="application/json",
        )

    def test_student_can_enroll(self):
        self.client.force_login(self.student.user)
        response = self._post(self.dept.id, self.course.id, {"student_id": self.student.id})
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Enrollment.objects.count(), 1)

    def test_duplicate_enrollment_returns_400(self):
        self.make_enrollment(self.student, self.course)
        self.client.force_login(self.student.user)
        response = self._post(self.dept.id, self.course.id, {"student_id": self.student.id})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Enrollment.objects.count(), 1)

    def test_non_student_forbidden(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self._post(self.dept.id, self.course.id, {"student_id": self.student.id})
        self.assertEqual(response.status_code, 403)

    def test_anonymous_forbidden(self):
        response = self._post(self.dept.id, self.course.id, {"student_id": self.student.id})
        self.assertEqual(response.status_code, 403)

    def test_course_under_wrong_department_returns_404(self):
        other_dept = self.make_department(code="EE", name="Electrical Engineering")
        self.client.force_login(self.student.user)
        response = self._post(other_dept.id, self.course.id, {"student_id": self.student.id})
        self.assertEqual(response.status_code, 404)


class DropCourseTests(AcademicsTestCase):
    """DELETE /academics/departments/<department_id>/courses/<course_id>/drop/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)
        self.student = self.make_student()
        self.enrollment = self.make_enrollment(self.student, self.course)

    def _delete(self, dept_id, course_id, data):
        return self.client.delete(
            f"/academics/departments/{dept_id}/courses/{course_id}/drop/",
            data=json.dumps(data),
            content_type="application/json",
        )

    def test_student_can_drop_course(self):
        self.client.force_login(self.student.user)
        response = self._delete(self.dept.id, self.course.id, {"student_id": self.student.id})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Enrollment.objects.filter(id=self.enrollment.id).exists())

    def test_dropping_nonexistent_enrollment_returns_404(self):
        other_student = self.make_student(username="stud2", roll_number="R2")
        self.client.force_login(other_student.user)
        response = self._delete(self.dept.id, self.course.id, {"student_id": other_student.id})
        self.assertEqual(response.status_code, 404)

    def test_non_student_forbidden(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self._delete(self.dept.id, self.course.id, {"student_id": self.student.id})
        self.assertEqual(response.status_code, 403)

    def test_anonymous_forbidden(self):
        response = self._delete(self.dept.id, self.course.id, {"student_id": self.student.id})
        self.assertEqual(response.status_code, 403)


class SubmissionListTests(AcademicsTestCase):
    """GET /academics/departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/submissions/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)
        self.assignment = self.make_assignment(self.course)

    def _url(self, department_id, course_id, assignment_id):
        return (
            f"/academics/departments/{department_id}/courses/{course_id}"
            f"/assignments/{assignment_id}/submissions/"
        )

    def test_allowed_role_can_list_submissions(self):
        student = self.make_student()
        self.make_submission(self.assignment, student)
        self.client.force_login(student.user)
        response = self.client.get(self._url(self.dept.id, self.course.id, self.assignment.id))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()["submissions"]), 1)

    def test_anonymous_forbidden(self):
        response = self.client.get(self._url(self.dept.id, self.course.id, self.assignment.id))
        self.assertEqual(response.status_code, 403)

    def test_assignment_under_wrong_course_returns_404(self):
        other_course = self.make_course(self.dept, self.prof, code="CS102", name="Other")
        student = self.make_student()
        self.client.force_login(student.user)
        response = self.client.get(self._url(self.dept.id, other_course.id, self.assignment.id))
        self.assertEqual(response.status_code, 404)


class SubmissionDetailTests(AcademicsTestCase):
    """GET .../assignments/<assignment_id>/submissions/<submission_id>/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)
        self.assignment = self.make_assignment(self.course)
        self.student = self.make_student()
        self.submission = self.make_submission(self.assignment, self.student)

    def _url(self, department_id, course_id, assignment_id, submission_id):
        return (
            f"/academics/departments/{department_id}/courses/{course_id}"
            f"/assignments/{assignment_id}/submissions/{submission_id}/"
        )

    def test_allowed_role_can_view_submission(self):
        self.client.force_login(self.prof.user)
        response = self.client.get(
            self._url(self.dept.id, self.course.id, self.assignment.id, self.submission.id)
        )
        self.assertEqual(response.status_code, 200)

    def test_anonymous_forbidden(self):
        response = self.client.get(
            self._url(self.dept.id, self.course.id, self.assignment.id, self.submission.id)
        )
        self.assertEqual(response.status_code, 403)

    def test_submission_under_wrong_assignment_returns_404(self):
        other_assignment = self.make_assignment(self.course, title="HW2")
        self.client.force_login(self.prof.user)
        response = self.client.get(
            self._url(self.dept.id, self.course.id, other_assignment.id, self.submission.id)
        )
        self.assertEqual(response.status_code, 404)


class SubmitAssignmentTests(AcademicsTestCase):
    """POST /academics/assignments/<assignment_id>/submit/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)
        self.assignment = self.make_assignment(self.course)
        self.student = self.make_student()

    def test_student_can_submit_assignment(self):
        self.client.force_login(self.student.user)
        upload = SimpleUploadedFile("essay.txt", b"my homework answer")
        response = self.client.post(
            f"/academics/assignments/{self.assignment.id}/submit/",
            {"student_id": self.student.id, "file": upload},
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(Submission.objects.count(), 1)

    def test_non_student_forbidden(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        upload = SimpleUploadedFile("essay.txt", b"my homework answer")
        response = self.client.post(
            f"/academics/assignments/{self.assignment.id}/submit/",
            {"student_id": self.student.id, "file": upload},
        )
        self.assertEqual(response.status_code, 403)

    def test_anonymous_forbidden(self):
        upload = SimpleUploadedFile("essay.txt", b"my homework answer")
        response = self.client.post(
            f"/academics/assignments/{self.assignment.id}/submit/",
            {"student_id": self.student.id, "file": upload},
        )
        self.assertEqual(response.status_code, 403)

    def test_nonexistent_assignment_returns_404(self):
        self.client.force_login(self.student.user)
        upload = SimpleUploadedFile("essay.txt", b"my homework answer")
        response = self.client.post(
            "/academics/assignments/999999/submit/",
            {"student_id": self.student.id, "file": upload},
        )
        self.assertEqual(response.status_code, 404)

    def test_missing_file_raises_key_error(self):
        # request.FILES["file"] is a plain dict access -- omitting the
        # file is an uncaught KeyError (500), not a clean 400.
        self.client.force_login(self.student.user)
        with self.assertRaises(KeyError):
            self.client.post(
                f"/academics/assignments/{self.assignment.id}/submit/",
                {"student_id": self.student.id},
            )

    def test_duplicate_submission_raises_integrity_error(self):
        # Submission has unique_together = ('assignment', 'student'); the
        # view never checks for an existing row before creating one, so a
        # second submission for the same assignment+student pair 500s.
        self.make_submission(self.assignment, self.student)
        self.client.force_login(self.student.user)
        upload = SimpleUploadedFile("essay2.txt", b"second attempt")
        with self.assertRaises(IntegrityError):
            self.client.post(
                f"/academics/assignments/{self.assignment.id}/submit/",
                {"student_id": self.student.id, "file": upload},
            )


class GradeSubmissionTests(AcademicsTestCase):
    """PUT /academics/submissions/<submission_id>/grade/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)
        self.assignment = self.make_assignment(self.course)
        self.student = self.make_student()
        self.submission = self.make_submission(self.assignment, self.student)

    def _put(self, submission_id, data):
        return self.client.put(
            f"/academics/submissions/{submission_id}/grade/",
            data=json.dumps(data),
            content_type="application/json",
        )

    def test_professor_can_grade(self):
        self.client.force_login(self.prof.user)
        response = self._put(self.submission.id, {"marks": 87.5})
        self.assertEqual(response.status_code, 200)
        self.submission.refresh_from_db()
        self.assertEqual(self.submission.marks, 87.5)

    def test_ta_can_grade(self):
        ta = self.make_ta()
        self.client.force_login(ta)
        response = self._put(self.submission.id, {"marks": 50.0})
        self.assertEqual(response.status_code, 200)

    def test_admin_can_grade(self):
        admin = self.make_admin()
        self.client.force_login(admin)
        response = self._put(self.submission.id, {"marks": 50.0})
        self.assertEqual(response.status_code, 200)

    def test_zero_marks_allowed(self):
        self.client.force_login(self.prof.user)
        response = self._put(self.submission.id, {"marks": 0})
        self.assertEqual(response.status_code, 200)
        self.submission.refresh_from_db()
        self.assertEqual(self.submission.marks, 0)

    def test_student_forbidden(self):
        self.client.force_login(self.student.user)
        response = self._put(self.submission.id, {"marks": 100})
        self.assertEqual(response.status_code, 403)

    def test_anonymous_forbidden(self):
        response = self._put(self.submission.id, {"marks": 100})
        self.assertEqual(response.status_code, 403)

    def test_nonexistent_submission_returns_404(self):
        self.client.force_login(self.prof.user)
        response = self._put(999999, {"marks": 100})
        self.assertEqual(response.status_code, 404)


class SubmissionDeleteTests(AcademicsTestCase):
    """DELETE /academics/submissions/<submission_id>/delete/"""

    def setUp(self):
        self.dept = self.make_department()
        self.prof = self.make_professor(self.dept)
        self.course = self.make_course(self.dept, self.prof)
        self.assignment = self.make_assignment(self.course)
        self.student = self.make_student()
        self.submission = self.make_submission(self.assignment, self.student)

    def test_owning_student_can_delete(self):
        self.client.force_login(self.student.user)
        response = self.client.delete(f"/academics/submissions/{self.submission.id}/delete/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Submission.objects.filter(id=self.submission.id).exists())

    def test_any_student_can_delete_regardless_of_ownership(self):
        # Edge case: submission_delete only checks role == STUDENT, with
        # no comparison against submission.student -- a different student
        # can delete someone else's submission.
        other_student = self.make_student(username="stud2", roll_number="R2")
        self.client.force_login(other_student.user)
        response = self.client.delete(f"/academics/submissions/{self.submission.id}/delete/")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Submission.objects.filter(id=self.submission.id).exists())

    def test_professor_forbidden(self):
        self.client.force_login(self.prof.user)
        response = self.client.delete(f"/academics/submissions/{self.submission.id}/delete/")
        self.assertEqual(response.status_code, 403)
        self.assertTrue(Submission.objects.filter(id=self.submission.id).exists())

    def test_anonymous_forbidden(self):
        response = self.client.delete(f"/academics/submissions/{self.submission.id}/delete/")
        self.assertEqual(response.status_code, 403)

    def test_nonexistent_submission_returns_404(self):
        self.client.force_login(self.student.user)
        response = self.client.delete("/academics/submissions/999999/delete/")
        self.assertEqual(response.status_code, 404)
