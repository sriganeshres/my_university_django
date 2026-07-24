from django.contrib.auth.models import AbstractUser
from django.db import models

class User(AbstractUser):
    ROLE_CHOICES = [
        ("STUDENT", "Student"),
        ("PROFESSOR", "Professor"),
        ("TA", "Teaching Assistant"),
        ("ADMIN", "Admin"),
    ]

    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    phone_number = models.CharField(max_length=15, blank=True)

    def __str__(self):
        return self.username
    
class StudentProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='student_profile')
    roll_number = models.CharField(max_length=20, unique=True)
    semester = models.IntegerField()

    def __str__(self):
        return self.user.username
    
class ProfessorProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='professor_profile')
    department = models.ForeignKey(
        "academics.Department", on_delete=models.CASCADE, related_name="professors"
    )
    employee_id = models.CharField(max_length=20, unique=True)

    def __str__(self):
        return self.user.username

class TeachingAssistantProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='ta_profile')
    department = models.CharField(max_length=100)

    def __str__(self):
        return self.user.username
    
class AdminProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='admin_profile')

    def __str__(self):
        return self.user.username