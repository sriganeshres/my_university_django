import json
from django.http import JsonResponse
from django.views.decorators.http import require_http_methods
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
    
    data = json.loads(request.body)
    announcement = Announcement.objects.create(
        title=data['title'],
        content=data['content'],
        department_id=data.get('department_id') or None,
        course_id=data.get('course_id') or None,
    )
    return JsonResponse({
        "id": announcement.id,
        "title": announcement.title,
        "content": announcement.content,
        "department_id": announcement.department.id if announcement.department else None,
        "course_id": announcement.course.id if announcement.course else None,
    })
