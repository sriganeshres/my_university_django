from django.urls import path
from . import views

urlpatterns = [
    path("register/", views.create_user, name="create_user"),
    path("login/", views.login_user, name="login_user"),
    path("logout/", views.logout_user, name="logout_user"),
    path("profile/", views.user_profile, name="user_profile"),
    path("users/", views.list_users, name="list_users")
]