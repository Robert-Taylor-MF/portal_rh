from django.db import models
from django.conf import settings
from django.core.validators import FileExtensionValidator
from core.models import Area
from knowledge_base.models import Visibility, DocumentStatus

class Manual(models.Model):
    """
    Gestão de Manuais (Texto Rico ou Upload de PDF/DOCX).
    """
    title = models.CharField(max_length=200, verbose_name="Título do Manual")
    
    # Pode ser um arquivo...
    file = models.FileField(
        upload_to='manuais/%Y/%m/',
        validators=[FileExtensionValidator(allowed_extensions=['pdf', 'docx', 'doc'])],
        verbose_name="Arquivo Físico",
        blank=True, null=True
    )
    
    # ...ou um conteúdo rico (Google Docs style)
    content = models.TextField(verbose_name="Conteúdo do Manual", blank=True, null=True)

    area = models.ForeignKey(Area, on_delete=models.RESTRICT, related_name='manuals', null=True, blank=True)
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT, related_name='authored_manuals')
    parent_manual = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='draft_proposals', verbose_name="Manual Original (Pai)")
    
    visibility = models.CharField(max_length=15, choices=Visibility.choices, default=Visibility.PRIVATE)
    status = models.CharField(max_length=30, choices=DocumentStatus.choices, default=DocumentStatus.DRAFT)
    version = models.DecimalField(max_digits=4, decimal_places=1, default=0.1, verbose_name="Versão")
    rejection_reason = models.TextField(blank=True, null=True, verbose_name="Justificativa de Reprovação")
    
    is_deleted = models.BooleanField(default=False, verbose_name="Na Lixeira")
    deleted_at = models.DateTimeField(null=True, blank=True, verbose_name="Data de Exclusão")
    
    @property
    def doc_type(self):
        return 'manual'

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Manual"

    def clean(self):
        from django.core.exceptions import ValidationError
        if not self.file and not self.content:
            raise ValidationError("O manual deve ter um arquivo enviado ou um conteúdo de texto.")
        if self.file and self.content:
            raise ValidationError("O manual não pode ter um arquivo e um conteúdo ao mesmo tempo. Escolha apenas um.")

    def get_pending_approvers(self):
        """Retorna uma string descritiva de quem é a responsabilidade pendente atual."""
        from accounts.models import User, Role
        
        if self.status == DocumentStatus.PENDING_CHIEF:
            chiefs = User.objects.filter(role=Role.CHIEF, area=self.area)
            if chiefs.exists():
                names = ", ".join([c.first_name or c.username for c in chiefs])
                return f"Aguardando Chefia: {names}"
            return "Aguardando Chefia da Área (Nenhum cadastrado)"
            
        elif self.status == DocumentStatus.PENDING_MANAGER or self.status == DocumentStatus.PENDING_DELETION_MANAGER:
            managers = User.objects.filter(role__in=[Role.MANAGER, Role.MASTER, Role.TI])
            if managers.exists():
                names = ", ".join([c.first_name or c.username for c in managers])
                return f"Aguardando Gerência: {names}"
            return "Aguardando Gerência (Nenhum cadastrado)"
            
        elif self.status == DocumentStatus.PENDING_DELETION_CHIEF:
            chiefs = User.objects.filter(role=Role.CHIEF, area=self.area)
            if chiefs.exists():
                names = ", ".join([c.first_name or c.username for c in chiefs])
                return f"Aguardando Exclusão (Chefia): {names}"
            return "Aguardando Exclusão (Chefia da Área - Nenhum)"
            
        return None

class ManualHistory(models.Model):
    class Action(models.TextChoices):
        CREATED = 'CREATED', 'Criado (Rascunho)'
        EDITED = 'EDITED', 'Editado'
        SUBMITTED = 'SUBMITTED', 'Enviado para Aprovação'
        APPROVED_CHIEF = 'APPROVED_CHIEF', 'Aprovado pela Chefia'
        APPROVED_MANAGER = 'APPROVED_MANAGER', 'Aprovado pela Gerência'
        REJECTED = 'REJECTED', 'Rejeitado'
        DELETION_REQUESTED = 'DELETION_REQUESTED', 'Exclusão Solicitada'
        DELETED = 'DELETED', 'Movido para Lixeira'
        RESTORED = 'RESTORED', 'Restaurado da Lixeira'

    manual = models.ForeignKey(Manual, on_delete=models.CASCADE, related_name='history')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT)
    action_type = models.CharField(max_length=20, choices=Action.choices)
    comment = models.TextField(blank=True, null=True, verbose_name="Comentário/Motivo")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']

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
