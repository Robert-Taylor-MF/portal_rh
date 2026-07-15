from django.core.management.base import BaseCommand
from django.utils import timezone
from tasks.models import Task, Notification

class Command(BaseCommand):
    help = 'Verifica tarefas atrasadas e gera notificações'

    def handle(self, *args, **kwargs):
        now = timezone.now()
        
        # Pega todas as tarefas pendentes ou em andamento cujo prazo já estourou
        overdue_tasks = Task.objects.filter(
            status__in=[Task.Status.PENDING, Task.Status.IN_PROGRESS],
            due_date__lt=now
        )
        
        count = 0
        for task in overdue_tasks:
            # Muda status
            task.status = Task.Status.OVERDUE
            task.save()
            
            # Notifica o Assignee
            Notification.objects.create(
                user=task.assignee,
                message=f"ATRASADA: A tarefa '{task.title}' expirou o prazo!",
                link="/tasks/"
            )
            
            # Notifica o Assigner (Chefe/Gerente)
            Notification.objects.create(
                user=task.assigner,
                message=f"Atraso na Equipe: '{task.assignee.first_name}' estourou o prazo de '{task.title}'!",
                link="/tasks/"
            )
            count += 1
            
        self.stdout.write(self.style.SUCCESS(f'Verificação concluída. {count} tarefas marcadas como atrasadas.'))
