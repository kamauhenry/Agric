from django.urls import path
from . import views

app_name = 'tasks'

urlpatterns = [
    path('', views.TaskListView.as_view(), name='list'),
    path('create/', views.TaskCreateView.as_view(), name='create'),
    path('<int:pk>/', views.TaskDetailView.as_view(), name='detail'),
    path('<int:pk>/update/', views.TaskUpdateView.as_view(), name='update'),
    path('<int:pk>/complete/', views.task_complete, name='complete'),
    path('<int:pk>/comment/', views.add_comment, name='add_comment'),
    path('calendar/', views.calendar_view, name='calendar'),
]