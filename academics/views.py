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
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    if not data.get("name") or not data.get("code"):
        return JsonResponse({"error": "'name' and 'code' are required."}, status=400)

    if Department.objects.filter(code=data["code"]).exists():
        return JsonResponse({"error": f"Department code '{data['code']}' already exists."}, status=400)

    department = Department.objects.create(
        name=data["name"],
        code=data["code"],
    )

    return JsonResponse({
        "message": "Department created successfully.",
        "department": {
            "id": department.id,
            "name": department.name,
            "code": department.code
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
    if request.user.role == "STUDENT" and request.user.student_profile.id != student_id:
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

# POST /departments/<department_id>/courses/<course_id>/enrollments/create/
@require_http_methods(["POST"])
@require_role(["STUDENT"])
def enrollment_create(request, department_id, course_id):
    course = get_object_or_404(
        Course,
        id=course_id,
        department_id=department_id
    )

    data = json.loads(request.body)

    student_id = data["student_id"]

    # Check if the student is already enrolled in the course
    if course.enrollments.filter(student_id=student_id).exists():
        return JsonResponse({
            "message": "Student is already enrolled in this course."
        }, status=400)

    enrollment = Enrollment.objects.create(
        student_id=student_id,
        course=course
    )

    return JsonResponse({
        "message": "Student enrolled successfully.",
        "enrollment": {
            "id": enrollment.id,
            "student_id": enrollment.student.id,
            "course": course.name,
            "enrollment_date": enrollment.enrollment_date
        }
    }, status=201)

# DELETE /departments/<department_id>/courses/<course_id>/enrollments/drop/
@require_http_methods(["DELETE"])
@require_role(["STUDENT"])
def drop_course(request, department_id, course_id):
    data = json.loads(request.body)

    enrollment = get_object_or_404(
        Enrollment,
        course_id=course_id,
        student_id=data["student_id"]
    )

    enrollment.delete()

    return JsonResponse({
        "message": "Student dropped successfully."
    })

# GET /departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/submissions/
@require_role(["STUDENT", "PROFESSOR", "TA", "ADMIN"])
def submission_list(request, department_id, course_id, assignment_id):
    assignment = get_object_or_404(
        Assignment,
        id=assignment_id,
        course_id=course_id,
        course__department_id=department_id
    )

    submissions = assignment.submissions.all()

    return JsonResponse({
        "assignment": assignment.title,
        "submissions": [
            {
                "id": submission.id,
                "student_name": f"{submission.student.user.first_name} {submission.student.user.last_name}",
                "submission_date": submission.submission_date,
                "file_url": submission.file.url,
            }
            for submission in submissions
        ]
    })

# GET /departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/submissions/<submission_id>/
@require_role(["STUDENT", "PROFESSOR", "TA", "ADMIN"])
def submission_detail(request, department_id, course_id, assignment_id, submission_id):
    submission = get_object_or_404(
        Submission,
        id=submission_id,
        assignment_id=assignment_id,
        assignment__course_id=course_id,
        assignment__course__department_id=department_id
    )

    return JsonResponse({
        "submission": {
            "id": submission.id,
            "student_name": f"{submission.student.user.first_name} {submission.student.user.last_name}",
            "submission_date": submission.submission_date,
            "file_url": submission.file.url,
        }
    })

# POST /departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/submissions/create/
@require_http_methods(["POST"])
@require_role(["STUDENT"])
def submit_assignment(request, assignment_id):
    assignment = get_object_or_404(
        Assignment,
        id=assignment_id
    )

    if "student_id" not in request.POST or "file" not in request.FILES:
        return JsonResponse({
            "error": "'student_id' and 'file' are required."
        }, status=400)

    student = get_object_or_404(
        StudentProfile,
        id=request.POST["student_id"]
    )

    if Submission.objects.filter(assignment=assignment, student=student).exists():
        return JsonResponse({
            "error": "Student has already submitted this assignment."
        }, status=400)

    submission = Submission.objects.create(
        assignment=assignment,
        student=student,
        file=request.FILES["file"]
    )

    return JsonResponse({
        "message": "Assignment submitted successfully.",
        "submission_id": submission.id
    }, status=201)

# PUT /departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/submissions/<submission_id>/grade/
@require_http_methods(["PUT"])
@require_role(["PROFESSOR", "TA", "ADMIN"])
def grade_submission(request, submission_id):
    submission = get_object_or_404(
        Submission,
        id=submission_id
    )

    data = json.loads(request.body)

    submission.marks = data["marks"]
    submission.save()

    return JsonResponse({
        "message": "Marks updated successfully."
    })

# DELETE /departments/<department_id>/courses/<course_id>/assignments/<assignment_id>/submissions/<submission_id>/delete/
@require_http_methods(["DELETE"])
@require_role(["STUDENT"])
def submission_delete(request, submission_id):
    submission = get_object_or_404(
        Submission,
        id=submission_id
    )

    submission.delete()

    return JsonResponse({
        "message": "Submission deleted successfully."
    })