from django.http import HttpResponse, JsonResponse
from django.shortcuts import get_object_or_404
from django.views.decorators.http import require_http_methods
import json

from accounts.models import StudentProfile
from accounts.decorators import require_role

from .models import Department, Course, Assignment, Enrollment, Submission


# Home
def home(request):
    return HttpResponse("Welcome to the Academics section!")


# GET /departments/
def department_list(request):
    departments = Department.objects.all()

    return JsonResponse({
        "departments": list(departments.values())
    })


# GET /departments/<department_id>/
def department_detail(request, department_id):
    department = get_object_or_404(Department, id=department_id)

    return JsonResponse({
        "department": {
            "id": department.id,
            "name": department.name,
            "courses_count": department.courses.count(),
            "professors_count": department.professors.count(),
        }
    })

# POST /departments/create/
@require_http_methods(["POST"])
@require_role(["ADMIN"])
def department_create(request):
    data = json.loads(request.body)

    department = Department.objects.create(
        name=data["name"]
    )

    return JsonResponse({
        "message": "Department created successfully.",
        "department": {
            "id": department.id,
            "name": department.name
        }
    }, status=201)

# PUT /departments/<department_id>/update/
@require_http_methods(["PUT"])
@require_role(["ADMIN"])
def department_update(request, department_id):
    department = get_object_or_404(
        Department,
        id=department_id
    )

    data = json.loads(request.body)

    department.name = data.get("name", department.name)

    department.save()

    return JsonResponse({
        "message": "Department updated successfully."
    })

# DELETE /departments/<department_id>/delete/
@require_http_methods(["DELETE"])
@require_role(["ADMIN"])
def department_delete(request, department_id):
    department = get_object_or_404(
        Department,
        id=department_id
    )

    department.delete()

    return JsonResponse({
        "message": "Department deleted successfully."
    })
