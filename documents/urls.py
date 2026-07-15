from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path('manuals/', views.manual_list, name='manual_list'),
    path('manuals/upload/', views.manual_upload, name='manual_upload'),
]
