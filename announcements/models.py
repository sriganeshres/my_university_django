from django.db import models

# Create your models here.
class Announcement(models.Model):
    title = models.CharField(max_length=200)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    department = models.ForeignKey('academics.Department', on_delete=models.CASCADE, null=True, blank=True, related_name='announcements')
    course = models.ForeignKey('academics.Course', on_delete=models.CASCADE, null=True, blank=True, related_name='announcements')

    def __str__(self):
        return self.title