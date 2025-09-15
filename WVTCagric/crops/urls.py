from django.urls import path, include
from rest_framework.routers import DefaultRouter
from . import views

app_name = 'crops'

router = DefaultRouter()
router.register(r'crops', views.CropViewSet, basename='crop')
router.register(r'crop-types', views.CropTypeViewSet)

urlpatterns = [
    path('api/', include(router.urls)),
    path('', views.CropListView.as_view(), name='list'),
    path('create/', views.CropCreateView.as_view(), name='create'),
    path('<int:pk>/', views.CropDetailView.as_view(), name='detail'),
    path('<int:pk>/update/', views.CropUpdateView.as_view(), name='update'),
]