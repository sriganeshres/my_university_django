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
]
