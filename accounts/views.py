from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
import json

from .models import AdminProfile, ProfessorProfile, StudentProfile, TeachingAssistantProfile, User
from django.contrib.auth import authenticate, login, logout

# POST /accounts/register/
@require_http_methods(["POST"])
def create_user(request):
    data = json.loads(request.body)
    username = data.get('username')
    email = data.get('email')
    if User.objects.filter(username=username).exists():
        return JsonResponse({
            "error": "Username already exists."
        }, status=400)

    if User.objects.filter(email=email).exists():
        return JsonResponse({
            "error": "Email already exists."
        }, status=400)
    user = User.objects.create_user(
        username=username,
        email=email,
        first_name=data.get('first_name'),
        last_name=data.get('last_name'),
        role=data.get('role'),
        phone_number=data.get('phone_number', ''),
        password=data.get('password')
    )

    match user.role:
        case "STUDENT":
            StudentProfile.objects.create(
                user=user,
                roll_number=data.get('roll_number'),
                semester=data.get('semester')
            )
        case "PROFESSOR":
            ProfessorProfile.objects.create(
                user=user,
                employee_id=data.get('employee_id'),
                department_id=data.get('department_id')
            )
        case "TA":
            TeachingAssistantProfile.objects.create(
                user=user,
                department=data.get('department')
            )
        case "ADMIN":
            AdminProfile.objects.create(
                user=user
            )

    return JsonResponse({
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name
    })


# POST /accounts/login/
@require_http_methods(["POST"])
def login_user(request):
    data = json.loads(request.body)
    username = data['username']
    password = data['password']

    user = authenticate(request, username=username, password=password)
    if user is None:
        return JsonResponse({"error": "Invalid username or password."}, status=400)
    
    login(request, user)
    return JsonResponse({
        "id": user.id,
        "username": user.username,
        "role": user.role
    })

# POST /accounts/logout/
@require_http_methods(["POST"])
def logout_user(request):
    logout(request)
    return JsonResponse({"message": "Logged out successfully."})
