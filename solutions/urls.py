from django.urls import path
from . import views

app_name = 'solutions'

urlpatterns = [
    path('', views.solution_list, name='solution_list'),
    path('nova/', views.solution_editor, name='solution_new'),
    path('<int:pk>/', views.solution_detail, name='solution_detail'),
    path('<int:pk>/editar/', views.solution_editor, name='solution_edit'),
    path('<int:pk>/excluir/', views.solution_delete, name='solution_delete'),
]
