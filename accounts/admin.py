from django.contrib import admin
from .models import User, StudentProfile, ProfessorProfile, TeachingAssistantProfile

# Register your models here.
admin.site.register(User)
admin.site.register(StudentProfile)
admin.site.register(ProfessorProfile)
admin.site.register(TeachingAssistantProfile)

