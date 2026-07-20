from django.db import models
from django.conf import settings
from core.models import Area

class Visibility(models.TextChoices):
    PRIVATE = 'PRIVATE', 'Privado (Apenas Sessão, Chefia e Gerência)'
    PUBLIC = 'PUBLIC', 'Público (Toda a Empresa)'

class DocumentStatus(models.TextChoices):
    DRAFT = 'DRAFT', 'Rascunho'
    PENDING_CHIEF = 'PENDING_CHIEF', 'Pendente (Aprovação da Chefia)'
    PENDING_MANAGER = 'PENDING_MANAGER', 'Pendente (Aprovação da Gerência)'
    PENDING_DELETION_CHIEF = 'PENDING_DELETION_CHIEF', 'Pendente Exclusão (Chefia)'
    PENDING_DELETION_MANAGER = 'PENDING_DELETION_MANAGER', 'Pendente Exclusão (Gerência)'
    PUBLISHED = 'PUBLISHED', 'Publicado'
    REJECTED = 'REJECTED', 'Rejeitado / Retornado'

class Article(models.Model):
    """
    Processos e Procedimentos ricos em texto.
    """
    title = models.CharField(max_length=200, verbose_name="Título")
    content = models.TextField(verbose_name="Conteúdo (Wiki)")
    area = models.ForeignKey(Area, on_delete=models.RESTRICT, related_name='articles')
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT, related_name='authored_articles')
    parent_article = models.ForeignKey('self', on_delete=models.SET_NULL, null=True, blank=True, related_name='draft_proposals', verbose_name="Artigo Original (Pai)")
    
    visibility = models.CharField(max_length=15, choices=Visibility.choices, default=Visibility.PRIVATE)
    status = models.CharField(max_length=30, choices=DocumentStatus.choices, default=DocumentStatus.DRAFT)
    version = models.DecimalField(max_digits=4, decimal_places=1, default=0.1, verbose_name="Versão")
    rejection_reason = models.TextField(blank=True, null=True, verbose_name="Justificativa de Reprovação")
    
    is_deleted = models.BooleanField(default=False, verbose_name="Na Lixeira")
    deleted_at = models.DateTimeField(null=True, blank=True, verbose_name="Data de Exclusão")
    
    @property
    def doc_type(self):
        return 'article'

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Artigo / Procedimento"

    def get_pending_approvers(self):
        """Retorna uma string descritiva de quem é a responsabilidade pendente atual."""
        from accounts.models import User, Role
        
        if self.status == DocumentStatus.PENDING_CHIEF:
            # Pega as chefias da área do documento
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

class ArticleHistory(models.Model):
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

    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name='history')
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.RESTRICT)
    action_type = models.CharField(max_length=20, choices=Action.choices)
    comment = models.TextField(blank=True, null=True, verbose_name="Comentário/Motivo")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
