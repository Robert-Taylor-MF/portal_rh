from django.db import models

class CorporeRMConfig(models.Model):
    """
    Configuração única para conexão com o banco de dados TOTVS CorporeRM.
    Padrão Singleton: haverá apenas um registro ativo.
    """
    host = models.CharField(max_length=255, default='129.200.19.30', verbose_name='Endereço IP/Host')
    port = models.IntegerField(default=1433, verbose_name='Porta')
    database_name = models.CharField(max_length=255, default='CorporeRM', verbose_name='Nome do Banco de Dados')
    username = models.CharField(max_length=255, blank=True, verbose_name='Usuário')
    password = models.CharField(max_length=255, blank=True, verbose_name='Senha')
    is_active = models.BooleanField(default=True, verbose_name='Ativo')
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Configuração CorporeRM'
        verbose_name_plural = 'Configurações CorporeRM'

    def __str__(self):
        return f"Conexão TOTVS CorporeRM ({self.host})"
    
    @classmethod
    def get_config(cls):
        """Retorna a configuração ativa (cria uma padrão se não existir)."""
        config, created = cls.objects.get_or_create(id=1)
        return config
