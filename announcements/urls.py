from django.urls import path
from . import views

app_name = "announcements"

urlpatterns = [
    path("", views.home, name="home"),

    # Announcement list and create
    path("announcements/", views.announcement_list, name="announcement_list"),
    path("announcements/create/", views.announcement_create, name="announcement_create"),

    # Announcement detail, update and delete
    path("announcements/<int:announcement_id>/", views.announcement_detail, name="announcement_detail"),
    path("announcements/<int:announcement_id>/edit/", views.announcement_update, name="announcement_update"),
    path("announcements/<int:announcement_id>/delete/", views.announcement_delete, name="announcement_delete"),

    # Filtered lists (department_id / course_id passed as query params, e.g. ?department_id=1)
    path("announcements/department/", views.announcement_list_by_department, name="announcement_list_by_department"),
    path("announcements/course/", views.announcement_list_by_course, name="announcement_list_by_course"),
]