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

# GET /departments/<department_id>/courses/
def course_list(request, department_id):
    department = get_object_or_404(Department, id=department_id)

    courses = department.courses.all()

    return JsonResponse({
        "department": {
            "id": department.id,
            "name": department.name,
        },
        "courses": list(
            courses.values(
                "id",
                "name",
                "code",
                "credits",
            )
        )
    })


# GET /departments/<department_id>/courses/<course_id>/
def course_detail(request, department_id, course_id):
    course = get_object_or_404(
        Course,
        id=course_id,
        department_id=department_id
    )

    return JsonResponse({
        "course": {
            "id": course.id,
            "code": course.code,
            "name": course.name,
            "credits": course.credits,
            "department": course.department.name,
            "total_students_enrolled": course.enrollments.count(),
            "instructor": {
                "name": f"{course.instructor.user.first_name} {course.instructor.user.last_name}",
                "email": course.instructor.user.email,
            },
            "total_assignments": course.assignments.count(),
        }
    })

#POST /departments/<department_id>/courses/create/
@require_http_methods(["POST"])
@require_role(["ADMIN", "PROFESSOR"])
def course_create(request, department_id):
    department = get_object_or_404(Department, id=department_id)

    data = json.loads(request.body)

    course = Course.objects.create(
        name=data["name"],
        code=data["code"],
        description=data.get("description", ""),
        credits=data["credits"],
        department=department,
        instructor_id=data["instructor_id"]
    )

    return JsonResponse({
        "message": "Course created successfully.",
        "course": {
            "id": course.id,
            "name": course.name,
            "code": course.code,
            "credits": course.credits,
            "department": department.name,
            "instructor_id": course.instructor.id
        }
    }, status=201)

#PUT /departments/<department_id>/courses/<course_id>/update/
@require_http_methods(["PUT"])
@require_role(["ADMIN", "PROFESSOR"])
def course_update(request, department_id, course_id):
    course = get_object_or_404(
        Course,
        id=course_id,
        department_id=department_id
    )

    data = json.loads(request.body)

    course.name = data.get("name", course.name)
    course.code = data.get("code", course.code)
    course.description = data.get("description", course.description)
    course.credits = data.get("credits", course.credits)
    if "instructor_id" in data:
        course.instructor_id = data["instructor_id"]

    course.save()

    return JsonResponse({
        "message": "Course updated successfully."
    })

#DELETE /departments/<department_id>/courses/<course_id>/delete/
@require_http_methods(["DELETE"])
@require_role(["ADMIN", "PROFESSOR"])
def course_delete(request, department_id, course_id):
    course = get_object_or_404(
        Course,
        id=course_id,
        department_id=department_id
    )

    course.delete()

    return JsonResponse({
        "message": "Course deleted successfully."
    })

#GET /departments/<department_id>/courses/<course_id>/assignments/
def assignment_list(request, department_id, course_id):
    course = get_object_or_404(
        Course,
        id=course_id,
        department_id=department_id
    )

    assignments = course.assignments.all()

    return JsonResponse({
        "assignments": list(
            assignments.values(
                "id",
                "title",
                "due_date",
                "weight",
            )
        )
    })

#GET /departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/
def assignment_detail(request, department_id, course_id, assignment_id):
    assignment = get_object_or_404(
        Assignment,
        id=assignment_id,
        course_id=course_id,
        course__department_id=department_id
    )

    return JsonResponse({
        "assignment": {
            "id": assignment.id,
            "title": assignment.title,
            "description": assignment.description,
            "due_date": assignment.due_date,
            "weight": assignment.weight,
            "course": assignment.course.name,
            "total_submissions": assignment.submissions.count(),
        }
    })

# POST /departments/<department_id>/courses/<course_id>/assignments/create/
@require_http_methods(["POST"])
@require_role(["TA", "PROFESSOR"])
def assignment_create(request, department_id, course_id):
    course = get_object_or_404(
        Course,
        id=course_id,
        department_id=department_id
    )

    data = json.loads(request.body)

    assignment = Assignment.objects.create(
        title=data["title"],
        description=data.get("description", ""),
        due_date=data["due_date"],
        weight=data.get("weight", 10.0),
        course=course
    )

    return JsonResponse({
        "message": "Assignment created successfully.",
        "assignment": {
            "id": assignment.id,
            "title": assignment.title,
            "due_date": assignment.due_date,
            "weight": assignment.weight,
            "course": course.name
        }
    }, status=201)

# PUT /departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/update/
@require_http_methods(["PUT"])
@require_role(["TA", "PROFESSOR"])
def assignment_update(request, department_id, course_id, assignment_id):
    assignment = get_object_or_404(
        Assignment,
        id=assignment_id,
        course_id=course_id,
        course__department_id=department_id
    )

    data = json.loads(request.body)

    assignment.title = data.get("title", assignment.title)
    assignment.description = data.get("description", assignment.description)
    assignment.due_date = data.get("due_date", assignment.due_date)
    assignment.weight = data.get("weight", assignment.weight)

    assignment.save()

    return JsonResponse({
        "message": "Assignment updated successfully."
    })

# DELETE /departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/delete/
@require_http_methods(["DELETE"])
@require_role(["TA", "PROFESSOR"])
def assignment_delete(request, department_id, course_id, assignment_id):
    assignment = get_object_or_404(
        Assignment,
        id=assignment_id,
        course_id=course_id,
        course__department_id=department_id
    )

    assignment.delete()

    return JsonResponse({
        "message": "Assignment deleted successfully."
    })

# GET /departments/<department_id>/courses/<course_id>/enrollments/
@require_role(["ADMIN", "PROFESSOR", "TA"])
def enrollment_list(request, department_id, course_id):
    course = get_object_or_404(
        Course,
        id=course_id,
        department_id=department_id
    )

    enrollments = course.enrollments.all()

    return JsonResponse({
        "course": course.name,
        "students": [
            {
                "id": enrollment.student.id,
                "name": f"{enrollment.student.user.first_name} {enrollment.student.user.last_name}",
                "roll_number": enrollment.student.roll_number,
                "semester": enrollment.student.semester,
            }
            for enrollment in enrollments
        ]
    })

# GET /students/<student_id>/enrollments/
@require_role(["ADMIN", "STUDENT"])
def my_enrollments(request, student_id):
    if request.user.student_profile.id != student_id:
        return JsonResponse({
            "error": "You do not have permission to view this student's enrollments."
        }, status=403)
    
    student = get_object_or_404(
        StudentProfile,
        id=student_id
    )

    enrollments = student.enrollments.all()

    return JsonResponse({
        "student": student.user.username,
        "courses": [
            {
                "id": enrollment.course.id,
                "code": enrollment.course.code,
                "name": enrollment.course.name,
            }
            for enrollment in enrollments
        ]
    })
