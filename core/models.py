from django.db import models
from django.conf import settings

class SystemConfig(models.Model):
    """
    Controla o estado de inicialização do sistema (Setup Wizard).
    Garante o padrão Singleton (apenas um registro na tabela).
    """
    is_setup_complete = models.BooleanField(default=False, verbose_name="Setup Concluído")
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        verbose_name = "Configuração do Sistema"

class Area(models.Model):
    """
    Cadastro dinâmico de áreas/sessões do RH.
    """
    name = models.CharField(max_length=100, unique=True, verbose_name="Nome da Área")
    description = models.TextField(blank=True, null=True, verbose_name="Descrição")
    is_active = models.BooleanField(default=True, verbose_name="Ativo")
    created_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.name

class AuditLog(models.Model):
    """
    Log imutável de auditoria.
    O DateTimeField do Django é automaticamente mapeado para 'datetime2' no SQL Server
    ao utilizar o pacote 'mssql-django', garantindo alta precisão para ERPs.
    """
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, related_name='audit_logs')
    action = models.CharField(max_length=50, verbose_name="Ação Executada") # ex: CREATE, UPDATE, DELETE, APPROVE
    table_name = models.CharField(max_length=100, verbose_name="Tabela Afetada")
    record_id = models.CharField(max_length=50, verbose_name="ID do Registro")
    old_values = models.JSONField(null=True, blank=True, verbose_name="Valores Antigos")
    new_values = models.JSONField(null=True, blank=True, verbose_name="Valores Novos")
    timestamp = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        verbose_name = "Log de Auditoria"
        ordering = ['-timestamp']
