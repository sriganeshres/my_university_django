from django.apps import apps
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.http import require_http_methods
import json

from .models import AdminProfile, ProfessorProfile, StudentProfile, TeachingAssistantProfile, User
from django.contrib.auth import authenticate, login, logout

# POST /accounts/register/
@require_http_methods(["POST"])
def create_user(request):
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    required_fields = ["username", "email", "password", "first_name", "last_name", "role"]
    missing = [f for f in required_fields if not data.get(f)]
    if missing:
        return JsonResponse({"error": f"Missing required field(s): {', '.join(missing)}."}, status=400)

    role = data['role']
    if role not in dict(User.ROLE_CHOICES):
        return JsonResponse({"error": f"Invalid role '{role}'."}, status=400)

    username = data['username']
    email = data['email']
    if User.objects.filter(username=username).exists():
        return JsonResponse({
            "error": "Username already exists."
        }, status=400)

    if User.objects.filter(email=email).exists():
        return JsonResponse({
            "error": "Email already exists."
        }, status=400)

    # Validate role-specific required fields before touching the DB, so a
    # bad request never leaves behind a User row with no matching profile.
    if role == "STUDENT":
        if not data.get('roll_number') or data.get('semester') is None:
            return JsonResponse({
                "error": "'roll_number' and 'semester' are required for STUDENT."
            }, status=400)
    elif role == "PROFESSOR":
        if not data.get('employee_id') or not data.get('department_id'):
            return JsonResponse({
                "error": "'employee_id' and 'department_id' are required for PROFESSOR."
            }, status=400)
        Department = apps.get_model('academics', 'Department')
        if not Department.objects.filter(id=data['department_id']).exists():
            return JsonResponse({
                "error": f"Department {data['department_id']} does not exist."
            }, status=400)
    elif role == "TA":
        if not data.get('department'):
            return JsonResponse({"error": "'department' is required for TA."}, status=400)

    with transaction.atomic():
        user = User.objects.create_user(
            username=username,
            email=email,
            first_name=data['first_name'],
            last_name=data['last_name'],
            role=role,
            phone_number=data.get('phone_number', ''),
            password=data.get('password')
        )

        match role:
            case "STUDENT":
                StudentProfile.objects.create(
                    user=user,
                    roll_number=data['roll_number'],
                    semester=data['semester']
                )
            case "PROFESSOR":
                ProfessorProfile.objects.create(
                    user=user,
                    employee_id=data['employee_id'],
                    department_id=data['department_id']
                )
            case "TA":
                TeachingAssistantProfile.objects.create(
                    user=user,
                    department=data['department']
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
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        return JsonResponse({"error": "'username' and 'password' are required."}, status=400)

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

# GET /accounts/profile/
@require_http_methods(["GET"])
def user_profile(request):
    if not request.user.is_authenticated:
        return JsonResponse({"error": "User is not authenticated."}, status=401)

    user = request.user
    profile_data = {
        "id": user.id,
        "username": user.username,
        "email": user.email,
        "first_name": user.first_name,
        "last_name": user.last_name,
        "role": user.role,
        "phone_number": user.phone_number
    }

    try:
        match user.role:
            case "STUDENT":
                student_profile = StudentProfile.objects.get(user=user)
                profile_data.update({
                    "roll_number": student_profile.roll_number,
                    "semester": student_profile.semester
                })
            case "PROFESSOR":
                professor_profile = ProfessorProfile.objects.get(user=user)
                profile_data.update({
                    "employee_id": professor_profile.employee_id,
                    "department_id": professor_profile.department.id
                })
            case "TA":
                ta_profile = TeachingAssistantProfile.objects.get(user=user)
                profile_data.update({
                    "department": ta_profile.department
                })
            case "ADMIN":
                AdminProfile.objects.get(user=user)
    except (StudentProfile.DoesNotExist, ProfessorProfile.DoesNotExist,
            TeachingAssistantProfile.DoesNotExist, AdminProfile.DoesNotExist):
        return JsonResponse({
            "error": "No profile record found for this user's role."
        }, status=404)

    return JsonResponse(profile_data)

# GET /accounts/users/
@require_http_methods(["GET"])
def list_users(request):
    if not request.user.is_authenticated or request.user.role != "ADMIN":
        return JsonResponse({"error": "User is not authorized to view this information."}, status=403)
    users = User.objects.all()
    users_data = []
    for user in users:
        user_data = {
            "id": user.id,
            "username": user.username,
            "email": user.email,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "role": user.role,
            "phone_number": user.phone_number
        }
        users_data.append(user_data)

    return JsonResponse({"users": users_data})