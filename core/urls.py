from django.urls import path
from . import views

app_name = 'core'

urlpatterns = [
    path('setup/1/', views.setup_step_1, name='setup_step_1'),
    path('setup/2/', views.setup_step_2, name='setup_step_2'),
    path('setup/3/', views.setup_step_3, name='setup_step_3'),
    
    # Gestão de Áreas
    path('areas/', views.area_list, name='area_list'),
    path('areas/new/', views.area_create, name='area_create'),
    path('areas/<int:pk>/edit/', views.area_create, name='area_edit'),
]
