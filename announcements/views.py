import json
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
from academics.models import Department, Course
from .models import Announcement

def home(request):
    return JsonResponse({
        "message": "Welcome to the Announcements API",
        "endpoints": [
            "/announcements/",
            "/announcements/<announcement_id>/",
        ]
    })

# GET /announcements/
def announcement_list(request):
    announcements = Announcement.objects.all()
    return JsonResponse({
        "announcements": [
            {
                "id": announcement.id,
                "title": announcement.title,
                "department_id": announcement.department.id if announcement.department else None,
                "course_id": announcement.course.id if announcement.course else None,
            }
            for announcement in announcements
        ]
    })

#GET /announcements/?department_id=<department_id>
def announcement_list_by_department(request):
    department_id = request.GET.get('department_id')
    if department_id is not None:
        try:
            department_id = int(department_id)
        except ValueError:
            return JsonResponse({"error": "department_id must be an integer."}, status=400)
    announcements = Announcement.objects.filter(department_id=department_id)
    return JsonResponse({
        "announcements": [
            {
                "id": announcement.id,
                "title": announcement.title,
                "department_id": announcement.department.id if announcement.department else None,
                "course_id": announcement.course.id if announcement.course else None,
            }
            for announcement in announcements
        ]
    })

# GET /announcements/?course_id=<course_id>
def announcement_list_by_course(request):
    course_id = request.GET.get('course_id')
    if course_id is not None:
        try:
            course_id = int(course_id)
        except ValueError:
            return JsonResponse({"error": "course_id must be an integer."}, status=400)
    announcements = Announcement.objects.filter(course_id=course_id)
    return JsonResponse({
        "announcements": [
            {
                "id": announcement.id,
                "title": announcement.title,
                "department_id": announcement.department.id if announcement.department else None,
                "course_id": announcement.course.id if announcement.course else None,
            }
            for announcement in announcements
        ]
    })

# GET /announcements/<announcement_id>/
def announcement_detail(request, announcement_id):
    try:
        announcement = Announcement.objects.get(id=announcement_id)
    except Announcement.DoesNotExist:
        return JsonResponse({'error': 'Announcement not found.'}, status=404)
    return JsonResponse({
        "id": announcement.id,
        "title": announcement.title,
        "content": announcement.content,
        "department_id": announcement.department.id if announcement.department else None,
        "course_id": announcement.course.id if announcement.course else None,
    })

# POST /announcements/create/
@require_http_methods(["POST"])
def announcement_create(request):
    if not request.user.is_authenticated or request.user.role not in ["PROFESSOR", "TA", "ADMIN"]:
        return JsonResponse({
            "error": "You do not have permission to create an announcement."
        }, status=403)
    
    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    if not data.get('title') or not data.get('content'):
        return JsonResponse({"error": "'title' and 'content' are required."}, status=400)

    department_id = data.get('department_id') or None
    if department_id is not None and not Department.objects.filter(id=department_id).exists():
        return JsonResponse({"error": f"Department {department_id} does not exist."}, status=400)

    course_id = data.get('course_id') or None
    if course_id is not None and not Course.objects.filter(id=course_id).exists():
        return JsonResponse({"error": f"Course {course_id} does not exist."}, status=400)

    announcement = Announcement.objects.create(
        title=data['title'],
        content=data['content'],
        department_id=department_id,
        course_id=course_id,
    )
    return JsonResponse({
        "id": announcement.id,
        "title": announcement.title,
        "content": announcement.content,
        "department_id": announcement.department.id if announcement.department else None,
        "course_id": announcement.course.id if announcement.course else None,
    })

# PUT /announcements/<announcement_id>/edit/
@require_http_methods(["PUT"])
def announcement_update(request, announcement_id):
    if not request.user.is_authenticated or request.user.role not in ["PROFESSOR", "TA", "ADMIN"]:
        return JsonResponse({
            "error": "You do not have permission to edit an announcement."
        }, status=403)

    try:
        announcement = Announcement.objects.get(id=announcement_id)
    except Announcement.DoesNotExist:
        return JsonResponse({'error': 'Announcement not found.'}, status=404)

    try:
        data = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({"error": "Invalid JSON body."}, status=400)

    if 'department_id' in data:
        department_id = data.get('department_id') or None
        if department_id is not None and not Department.objects.filter(id=department_id).exists():
            return JsonResponse({"error": f"Department {department_id} does not exist."}, status=400)
    if 'course_id' in data:
        course_id = data.get('course_id') or None
        if course_id is not None and not Course.objects.filter(id=course_id).exists():
            return JsonResponse({"error": f"Course {course_id} does not exist."}, status=400)

    # Partial update semantics
    announcement.title = data.get('title', announcement.title)
    announcement.content = data.get('content', announcement.content)
    if 'department_id' in data:
        announcement.department_id = data.get('department_id') or None
    if 'course_id' in data:
        announcement.course_id = data.get('course_id') or None

    announcement.save()
    return JsonResponse({
        "id": announcement.id,
        "title": announcement.title,
        "content": announcement.content,
        "department_id": announcement.department.id if announcement.department else None,
        "course_id": announcement.course.id if announcement.course else None,
    })

# DELETE /announcements/<announcement_id>/delete/
@require_http_methods(["DELETE"])
def announcement_delete(request, announcement_id):
    if not request.user.is_authenticated or request.user.role not in ["PROFESSOR", "TA", "ADMIN"]:
        return JsonResponse({
            "error": "You do not have permission to delete an announcement."
        }, status=403)
    
    try:
        announcement = Announcement.objects.get(id=announcement_id)
    except Announcement.DoesNotExist:
        return JsonResponse({'error': 'Announcement not found.'}, status=404)
    announcement.delete()
    return JsonResponse({
        "message": f"Announcement with id {announcement_id} has been deleted."
    })

from django.http import HttpResponse
from django.views.decorators.csrf import ensure_csrf_cookie

# GET /csrf/
@ensure_csrf_cookie
def csrf(request):
    return HttpResponse("CSRF cookie set")