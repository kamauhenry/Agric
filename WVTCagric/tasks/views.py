from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse_lazy
from django.views.generic import ListView, CreateView, UpdateView, DetailView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db.models import Q, Count
from django.utils import timezone
from datetime import datetime, timedelta
from .models import Task, TaskCategory, TaskComment
from .forms import TaskForm, TaskCommentForm

class TaskListView(LoginRequiredMixin, ListView):
    model = Task
    template_name = 'tasks/list.html'
    context_object_name = 'tasks'
    paginate_by = 20

    def get_queryset(self):
        queryset = Task.objects.filter(user=self.request.user)
        
        # Filter by status
        status = self.request.GET.get('status')
        if status:
            queryset = queryset.filter(status=status)
        
        # Filter by priority
        priority = self.request.GET.get('priority')
        if priority:
            queryset = queryset.filter(priority=priority)
        
        # Filter by category
        category = self.request.GET.get('category')
        if category:
            queryset = queryset.filter(category_id=category)
        
        # Search
        search = self.request.GET.get('search')
        if search:
            queryset = queryset.filter(
                Q(title__icontains=search) | Q(description__icontains=search)
            )
        
        # Date filter
        date_filter = self.request.GET.get('date_filter')
        today = timezone.now().date()
        if date_filter == 'today':
            queryset = queryset.filter(scheduled_date=today)
        elif date_filter == 'tomorrow':
            queryset = queryset.filter(scheduled_date=today + timedelta(days=1))
        elif date_filter == 'week':
            queryset = queryset.filter(
                scheduled_date__range=[today, today + timedelta(days=7)]
            )
        elif date_filter == 'overdue':
            queryset = queryset.filter(
                scheduled_date__lt=today,
                status__in=['pending', 'in_progress']
            )
        
        return queryset.select_related('category', 'crop', 'rabbit')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['categories'] = TaskCategory.objects.all()
        context['status_choices'] = Task.STATUS_CHOICES
        context['priority_choices'] = Task.PRIORITY_CHOICES
        
        # Statistics
        user_tasks = Task.objects.filter(user=self.request.user)
        context['task_stats'] = {
            'total': user_tasks.count(),
            'pending': user_tasks.filter(status='pending').count(),
            'in_progress': user_tasks.filter(status='in_progress').count(),
            'completed_today': user_tasks.filter(
                status='completed',
                completed_date__date=timezone.now().date()
            ).count(),
            'overdue': user_tasks.filter(
                scheduled_date__lt=timezone.now().date(),
                status__in=['pending', 'in_progress']
            ).count(),
        }
        
        return context

class TaskCreateView(LoginRequiredMixin, CreateView):
    model = Task
    form_class = TaskForm
    template_name = 'tasks/create.html'
    success_url = reverse_lazy('tasks:list')

    def form_valid(self, form):
        form.instance.user = self.request.user
        messages.success(self.request, 'Task created successfully!')
        return super().form_valid(form)

    def get_form_kwargs(self):
        kwargs = super().get_form_kwargs()
        kwargs['user'] = self.request.user
        return kwargs

class TaskDetailView(LoginRequiredMixin, DetailView):
    model = Task
    template_name = 'tasks/detail.html'
    context_object_name = 'task'

    def get_queryset(self):
        return Task.objects.filter(user=self.request.user)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['comment_form'] = TaskCommentForm()
        context['comments'] = self.object.comments.all()[:10]  # Last 10 comments
        return context

@login_required
def task_complete(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    if task.status not in ['completed', 'cancelled']:
        task.status = 'completed'
        task.completed_date = timezone.now()
        task.save()
        messages.success(request, f'Task "{task.title}" marked as completed!')
    return redirect('tasks:detail', pk=pk)

@login_required
def add_comment(request, pk):
    task = get_object_or_404(Task, pk=pk, user=request.user)
    if request.method == 'POST':
        form = TaskCommentForm(request.POST)
        if form.is_valid():
            comment = form.save(commit=False)
            comment.task = task
            comment.user = request.user
            comment.save()
            messages.success(request, 'Comment added successfully!')
    return redirect('tasks:detail', pk=pk)

@login_required
def calendar_view(request):
    # Get tasks for calendar
    tasks = Task.objects.filter(user=request.user).exclude(status='cancelled')
    
    # Convert to calendar format
    calendar_events = []
    for task in tasks:
        color = {
            'low': '#28a745',
            'medium': '#ffc107', 
            'high': '#fd7e14',
            'critical': '#dc3545'
        }.get(task.priority, '#6c757d')
        
        calendar_events.append({
            'id': task.id,
            'title': task.title,
            'start': task.scheduled_date.isoformat(),
            'backgroundColor': color,
            'borderColor': color,
            'url': task.get_absolute_url()
        })
    
    context = {
        'calendar_events': calendar_events
    }
    return render(request, 'tasks/calendar.html', context)