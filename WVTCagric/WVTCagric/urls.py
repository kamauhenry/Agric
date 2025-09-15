from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', RedirectView.as_view(url='/dashboard/', permanent=False)),
    path('dashboard/', include('apps.dashboard.urls')),
    path('accounts/', include('apps.accounts.urls')),
    path('crops/', include('apps.crops.urls')),
    path('animals/', include('apps.animals.urls')),
    path('inventory/', include('apps.inventory.urls')),
    path('tasks/', include('apps.tasks.urls')),
    path('api/', include([
        path('accounts/', include('apps.accounts.api_urls')),
        path('crops/', include('apps.crops.api_urls')),
        path('animals/', include('apps.animals.api_urls')),
        path('inventory/', include('apps.inventory.api_urls')),
        path('tasks/', include('apps.tasks.api_urls')),
    ])),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)