from django.db import models
from django.contrib.auth.models import AbstractUser
from core.models import Area

class Role(models.TextChoices):
    MASTER = 'MASTER', 'Master Inicial'
    TI = 'TI', 'Tecnologia da Informação'
    MANAGER = 'MANAGER', 'Gerente Geral (RH)'
    CHIEF = 'CHIEF', 'Chefia de Área'
    EMPLOYEE = 'EMPLOYEE', 'Funcionário'

class User(AbstractUser):
    """
    Custom User Model. O soft delete é garantido pelo campo nativo 'is_active'.
    """
    matricula = models.CharField(max_length=50, unique=True, null=True, blank=True, verbose_name="Matrícula")
    role = models.CharField(max_length=20, choices=Role.choices, default=Role.EMPLOYEE, verbose_name="Perfil de Acesso")
    area = models.ForeignKey(Area, on_delete=models.RESTRICT, null=True, blank=True, related_name='users', verbose_name="Área/Sessão")
    must_change_password = models.BooleanField(default=False, verbose_name="Deve trocar a senha")
    
    # Adicionando verificação para impedir exclusão física (Soft Delete)
    def delete(self, *args, **kwargs):
        self.is_active = False
        self.save()

    @property
    def is_staff(self):
        # Apenas MASTER e TI acessam o Django Admin nativo
        return self.role in [Role.MASTER, Role.TI]
        
    @property
    def unread_notifications(self):
        return self.notifications.filter(is_read=False).order_by('-created_at')

    def save(self, *args, **kwargs):
        from core.middleware import get_current_user
        current_user = get_current_user()
        
        # Regra de Elevação de Privilégios: Apenas MASTER pode criar/promover alguém para MASTER ou TI
        if self.role in [Role.MASTER, Role.TI]:
            # Se for uma alteração feita via interface web (onde temos request e current_user)
            if current_user and current_user.is_authenticated:
                if current_user.role != Role.MASTER:
                    raise ValueError("Falha de Segurança: Apenas usuários com perfil MASTER podem conceder acesso MASTER ou TI para outro usuário.")
                    
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.get_full_name()} ({self.get_role_display()})"
