from django.urls import path
from . import views

app_name = 'documents'

urlpatterns = [
    path('manuals/', views.manual_area_list, name='manual_area_list'),
    path('manuals/area/<int:area_id>/', views.manual_list_by_area, name='manual_list_by_area'),
    path('manuals/upload/', views.manual_upload, name='manual_upload'),
    path('manuals/<int:pk>/upload/', views.manual_upload, name='manual_upload_edit'),
    path('manuals/create/', views.manual_create_rich, name='manual_create'),
    path('manuals/<int:pk>/edit/', views.manual_create_rich, name='manual_edit'),
    path('manuals/<int:pk>/', views.manual_detail, name='manual_detail'),
    path('manuals/<int:pk>/approve/', views.approve_manual, name='approve_manual'),
    path('manuals/<int:pk>/reject/', views.reject_manual, name='reject_manual'),
    path('manuals/<int:pk>/delete_draft/', views.delete_draft_manual, name='delete_draft'),
    path('manuals/<int:pk>/request_deletion/', views.request_deletion_manual, name='request_deletion'),
]
