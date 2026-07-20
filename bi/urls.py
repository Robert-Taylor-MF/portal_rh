from django.urls import path
from . import views

app_name = 'bi'

urlpatterns = [
    path('dashboard/', views.dashboard, name='dashboard'),
    path('config/', views.db_config, name='db_config'),
    path('api/turnover-data/', views.api_turnover_data, name='api_turnover_data'),
]
