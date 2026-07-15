from django.urls import path
from . import views

app_name = 'knowledge_base'

urlpatterns = [
    path('wiki/', views.wiki_dashboard, name='dashboard'),
    path('wiki/article/new/', views.article_editor, name='article_new'),
    path('wiki/article/<int:pk>/edit/', views.article_editor, name='article_edit'),
    path('wiki/article/<int:pk>/', views.article_detail, name='article_detail'),
    path('wiki/workpanel/', views.workpanel, name='workpanel'),
    path('wiki/article/<int:pk>/approve/', views.approve_article, name='approve_article'),
    path('wiki/article/<int:pk>/reject/', views.reject_article, name='reject_article'),
    path('wiki/article/<int:pk>/delete_draft/', views.delete_draft, name='delete_draft'),
    path('wiki/article/<int:pk>/request_deletion/', views.request_deletion, name='request_deletion'),
    path('wiki/trash/', views.trash_list, name='trash_list'),
    path('wiki/trash/<int:pk>/restore/', views.restore_article, name='restore_article'),
]
