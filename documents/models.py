from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator
from core.models import Area
from knowledge_base.models import Visibility, DocumentStatus

class Manual(models.Model):
    """
    Gestão de Arquivos Físicos (PDF/DOCX).
    A validação de extensão garante segurança adicional contra scripts maliciosos.
    """
    title = models.CharField(max_length=200, verbose_name="Título do Manual")
    file = models.FileField(
        upload_to='manuais/%Y/%m/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'docx', 'doc'])],
        verbose_name="Arquivo Físico"
    )
    area = models.ForeignKey(Area, on_delete=models.RESTRICT, related_name='manuals')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT, related_name='uploaded_manuals')
    
    visibility = models.CharField(max_length=15, choices=Visibility.choices, default=Visibility.PRIVATE)
    status = models.CharField(max_length=30, choices=DocumentStatus.choices, default=DocumentStatus.DRAFT)
    rejection_reason = models.TextField(blank=True, null=True)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

class TaskDelegation(models.Model):
    """
    Ordem de serviço / Delegação de tarefas (Gestão Ativa).
    """
    title = models.CharField(max_length=200)
    description = models.TextField()
    assigner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT, related_name='tasks_assigned')
    assignee = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT, related_name='tasks_received')
    is_completed = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
