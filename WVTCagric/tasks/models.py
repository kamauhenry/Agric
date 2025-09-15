from django.db import models
from django.contrib.auth.models import User
from django.urls import reverse

class TaskCategory(models.Model):
    MODULE_CHOICES = [
        ('crops', 'Crops'),
        ('animals', 'Animals'),
        ('general', 'General'),
    ]
    
    name = models.CharField(max_length=100, unique=True)
    module = models.CharField(max_length=20, choices=MODULE_CHOICES)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=50, blank=True, help_text="Font Awesome icon class")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.name} ({self.get_module_display()})"

    class Meta:
        verbose_name_plural = "Task Categories"
        ordering = ['module', 'name']

class Task(models.Model):
    PRIORITY_CHOICES = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
        ('critical', 'Critical'),
    ]

    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('in_progress', 'In Progress'),
        ('completed', 'Completed'),
        ('cancelled', 'Cancelled'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE)
    category = models.ForeignKey(TaskCategory, on_delete=models.CASCADE)
    crop = models.ForeignKey('crops.Crop', on_delete=models.CASCADE, null=True, blank=True)
    rabbit = models.ForeignKey('animals.Rabbit', on_delete=models.CASCADE, null=True, blank=True)
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    scheduled_date = models.DateField()
    scheduled_time = models.TimeField(null=True, blank=True)
    completed_date = models.DateTimeField(null=True, blank=True)
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='medium')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    estimated_duration = models.DurationField(null=True, blank=True)
    actual_duration = models.DurationField(null=True, blank=True)
    notes = models.TextField(blank=True)
    reminder_sent = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.title} - {self.scheduled_date}"

    def get_absolute_url(self):
        return reverse('tasks:detail', kwargs={'pk': self.pk})

    def is_overdue(self):
        from django.utils import timezone
        if self.status not in ['completed', 'cancelled']:
            return timezone.now().date() > self.scheduled_date
        return False

    def get_priority_class(self):
        priority_classes = {
            'low': 'success',
            'medium': 'warning',
            'high': 'danger',
            'critical': 'dark'
        }
        return priority_classes.get(self.priority, 'secondary')

    def get_status_class(self):
        status_classes = {
            'pending': 'secondary',
            'in_progress': 'primary',
            'completed': 'success',
            'cancelled': 'danger'
        }
        return status_classes.get(self.status, 'secondary')

    class Meta:
        ordering = ['scheduled_date', 'scheduled_time', '-priority']

class TaskAttachment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='attachments')
    file = models.FileField(upload_to='task_attachments/')
    original_name = models.CharField(max_length=255)
    uploaded_at = models.DateTimeField(auto_now_add=True)
    uploaded_by = models.ForeignKey(User, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.task.title} - {self.original_name}"

    class Meta:
        ordering = ['-uploaded_at']

class TaskComment(models.Model):
    task = models.ForeignKey(Task, on_delete=models.CASCADE, related_name='comments')
    user = models.ForeignKey(User, on_delete=models.CASCADE)
    comment = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Comment on {self.task.title} by {self.user.username}"

    class Meta:
        ordering = ['-created_at']