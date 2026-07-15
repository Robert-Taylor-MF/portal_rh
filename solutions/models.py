from django.db import models
from django.conf import settings

class Solution(models.Model):
    title = models.CharField(max_length=200, verbose_name="Título")
    system = models.CharField(max_length=100, verbose_name="Sistema Afetado")
    error_description = models.TextField(verbose_name="Descrição do Erro")
    resolution = models.TextField(verbose_name="Solução / Orientação")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='solutions', verbose_name="Autor")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Criado em")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Atualizado em")

    def __str__(self):
        return f"{self.system} - {self.title}"
