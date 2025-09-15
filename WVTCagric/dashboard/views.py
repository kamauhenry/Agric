from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, F, Q
from django.utils import timezone
from datetime import datetime, timedelta
import json

from apps.crops.models import Crop, CropActivity
from apps.animals.models import Rabbit, RabbitActivity
from apps.inventory.models import InventoryItem, InventoryTransaction
from apps.tasks.models import Task

@login_required
def dashboard_home(request):
    user = request.user
    today = timezone.now().date()
    
    # Crop Statistics
    crops = Crop.objects.filter(user=user)
    crop_stats = {
        'total_crops': crops.count(),
        'active_crops': crops.exclude(status='harvested').count(),
        'harvested_this_month': crops.filter(
            actual_harvest_date__year=today.year,
            actual_harvest_date__month=today.month
        ).count(),
        'overdue_harvests': sum(1 for crop in crops if crop.is_overdue_harvest()),
    }
    
    # Animal Statistics
    rabbits = Rabbit.objects.filter(user=user)
    animal_stats = {
        'total_rabbits': rabbits.count(),
        'healthy_rabbits': rabbits.filter(health_status='healthy').count(),
        'breeding_rabbits': rabbits.filter(status='breeding').count(),
        'sick_rabbits': rabbits.filter(health_status='sick').count(),
    }
    
    # Task Statistics
    tasks = Task.objects.filter(user=user)
    task_stats = {
        'total_tasks': tasks.count(),
        'pending_tasks': tasks.filter(status='pending').count(),
        'completed_today': tasks.filter(
            status='completed',
            completed_date__date=today
        ).count(),
        'overdue_tasks': tasks.filter(
            scheduled_date__lt=today,
            status__in=['pending', 'in_progress']
        ).count(),
    }
    
    # Inventory Statistics
    inventory = InventoryItem.objects.filter(user=user)
    inventory_stats = {
        'total_items': inventory.count(),
        'low_stock_items': inventory.filter(current_stock__lte=F('minimum_stock')).count(),
        'expired_items': inventory.filter(expiry_date__lt=today).count(),
        'total_value': inventory.aggregate(
            total=Sum(F('current_stock') * F('unit_cost'))
        )['total'] or 0,
    }
    
    # Recent Activities
    recent_crop_activities = CropActivity.objects.filter(user=user).order_by('-created_at')[:5]
    recent_animal_activities = RabbitActivity.objects.filter(user=user).order_by('-created_at')[:5]
    
    # Upcoming Tasks
    upcoming_tasks = tasks.filter(
        scheduled_date__gte=today,
        status__in=['pending', 'in_progress']
    ).order_by('scheduled_date')[:10]
    
    # Chart Data
    # Crop status distribution
    crop_status_data = crops.values('status').annotate(count=Count('status'))
    crop_status_labels = [item['status'].title() for item in crop_status_data]
    crop_status_counts = [item['count'] for item in crop_status_data]
    
    # Monthly activities for the last 6 months
    six_months_ago = today - timedelta(days=180)
    monthly_activities = []
    monthly_labels = []
    
    for i in range(6):
        month_date = today - timedelta(days=30*i)
        month_start = month_date.replace(day=1)
        month_end = (month_start + timedelta(days=32)).replace(day=1) - timedelta(days=1)
        
        crop_activities_count = CropActivity.objects.filter(
            user=user,
            date_performed__range=[month_start, month_end]
        ).count()
        
        animal_activities_count = RabbitActivity.objects.filter(
            user=user,
            date_performed__range=[month_start, month_end]
        ).count()
        
        total_activities = crop_activities_count + animal_activities_count
        monthly_activities.append(total_activities)
        monthly_labels.append(month_date.strftime('%b'))
    
    monthly_activities.reverse()
    monthly_labels.reverse()
    
    # Weather data (you can integrate with a weather API)
    weather_data = {
        'temperature': 24,
        'condition': 'Sunny',
        'humidity': 65,
        'wind_speed': 10,
        'location': 'Nairobi, Kenya'
    }
    
    # Alerts and Notifications
    alerts = []
    
    # Add crop alerts
    overdue_crops = [crop for crop in crops if crop.is_overdue_harvest()]
    for crop in overdue_crops:
        alerts.append({
            'type': 'warning',
            'icon': 'exclamation-triangle',
            'message': f'Crop "{crop.field_name}" harvest is overdue!'
        })
    
    # Add inventory alerts
    low_stock_items = inventory.filter(current_stock__lte=F('minimum_stock'))
    if low_stock_items.count() > 0:
        alerts.append({
            'type': 'warning',
            '

class TaskUpdateView(LoginRequiredMixin, UpdateView):
    model = Task
    form_class = TaskForm
    template_name = 'tasks/update.html'

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)

    def form_valid(self, form):
        messages.success(self.request, 'Task updated successfully!')
        return super().form_valid(form)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs