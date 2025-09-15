from django.contrib.auth.models import AbstractUser
from django.db import models

class UserProfile(models.Model):
    ROLE_CHOICES = [
        ('admin', 'Administrator'),
        ('farmer', 'Farmer'),
        ('worker', 'Worker'),
    ]
    
    user = models.OneToOneField('auth.User', on_delete=models.CASCADE)
    farm_name = models.CharField(max_length=200, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default='farmer')
    address = models.TextField(blank=True)
    avatar = models.ImageField(upload_to='avatars/', null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.get_full_name() or self.user.username} - {self.farm_name}"

    class Meta:
        db_table = 'profiles'