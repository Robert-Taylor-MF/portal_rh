from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.generic import RedirectView

urlpatterns = [
    path('', RedirectView.as_view(url='/wiki/', permanent=False), name='index'),
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('', include('knowledge_base.urls')),
    path('', include('documents.urls')),
    path('accounts/', include('django.contrib.auth.urls')),
    path('accounts/manage/', include('accounts.urls')),
    path('tasks/', include('tasks.urls')),
    path('solucoes/', include('solutions.urls')),
    path('bi/', include('bi.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
