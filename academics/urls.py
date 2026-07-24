from django.urls import path
from . import views

urlpatterns = [
    # Home
    path("", views.home, name="home"),

    # ==========================
    # Department
    # ==========================
    path(
        "departments/",
        views.department_list,
        name="department_list",
    ),

    path(
        "departments/create/",
        views.department_create,
        name="department_create",
    ),

    path(
        "departments/<int:department_id>/",
        views.department_detail,
        name="department_detail",
    ),

    path(
        "departments/<int:department_id>/edit/",
        views.department_update,
        name="department_update",
    ),

    path(
        "departments/<int:department_id>/delete/",
        views.department_delete,
        name="department_delete",
    ),

    # ==========================
    # Courses
    # ==========================
    path(
        "departments/<int:department_id>/courses/",
        views.course_list,
        name="course_list",
    ),

    path(
        "departments/<int:department_id>/courses/create/",
        views.course_create,
        name="course_create",
    ),

    path(
        "departments/<int:department_id>/courses/<int:course_id>/",
        views.course_detail,
        name="course_detail",
    ),

    path(
        "departments/<int:department_id>/courses/<int:course_id>/edit/",
        views.course_update,
        name="course_update",
    ),

    path(
        "departments/<int:department_id>/courses/<int:course_id>/delete/",
        views.course_delete,
        name="course_delete",
    ),

    # ==========================
    # Enrollment
    # ==========================
    path(
        "departments/<int:department_id>/courses/<int:course_id>/enrollments/",
        views.enrollment_list,
        name="enrollment_list",
    ),

    path(
        "departments/<int:department_id>/courses/<int:course_id>/enroll/",
        views.enrollment_create,
        name="enrollment_create",
    ),

    path(
        "departments/<int:department_id>/courses/<int:course_id>/drop/",
        views.drop_course,
        name="drop_course",
    ),

    path(
        "students/<int:student_id>/enrollments/",
        views.my_enrollments,
        name="my_enrollments",
    ),

    # ==========================
    # Assignments
    # ==========================
    path(
        "departments/<int:department_id>/courses/<int:course_id>/assignments/",
        views.assignment_list,
        name="assignment_list",
    ),

    path(
        "departments/<int:department_id>/courses/<int:course_id>/assignments/create/",
        views.assignment_create,
        name="assignment_create",
    ),

    path(
        "departments/<int:department_id>/courses/<int:course_id>/assignments/<int:assignment_id>/",
        views.assignment_detail,
        name="assignment_detail",
    ),

    path(
        "departments/<int:department_id>/courses/<int:course_id>/assignments/<int:assignment_id>/edit/",
        views.assignment_update,
        name="assignment_update",
    ),

    path(
        "departments/<int:department_id>/courses/<int:course_id>/assignments/<int:assignment_id>/delete/",
        views.assignment_delete,
        name="assignment_delete",
    ),

    # ==========================
    # Submissions
    # ==========================
    path(
        "departments/<int:department_id>/courses/<int:course_id>/assignments/<int:assignment_id>/submissions/",
        views.submission_list,
        name="submission_list",
    ),

    path(
        "assignments/<int:assignment_id>/submit/",
        views.submit_assignment,
        name="submit_assignment",
    ),

    path(
        "departments/<int:department_id>/courses/<int:course_id>/assignments/<int:assignment_id>/submissions/<int:submission_id>/",
        views.submission_detail,
        name="submission_detail",
    ),

    path(
        "submissions/<int:submission_id>/grade/",
        views.grade_submission,
        name="grade_submission",
    ),

    path(
        "submissions/<int:submission_id>/delete/",
        views.submission_delete,
        name="submission_delete",
    ),
]