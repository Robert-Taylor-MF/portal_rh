from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from .models import Task, Notification
from accounts.models import Role
from django.contrib.auth import get_user_model

User = get_user_model()

@login_required
def task_list(request):
    if request.user.role in [Role.MASTER, Role.TI]:
        # Master/TI ve todas
        tasks = Task.objects.all().order_by('-created_at')
    elif request.user.role in [Role.MANAGER, Role.CHIEF]:
        # Gerente/Chefe ve as que ele delegou, e as atribuidas a ele
        tasks = Task.objects.filter(assigner=request.user) | Task.objects.filter(assignee=request.user)
        tasks = tasks.distinct().order_by('-created_at')
    else:
        # Empregado ve apenas as atribuidas a ele
        tasks = Task.objects.filter(assignee=request.user).order_by('-created_at')
        
    return render(request, 'tasks/task_list.html', {'tasks': tasks})

@login_required
def task_create(request):
    if request.user.role not in [Role.MASTER, Role.TI, Role.MANAGER, Role.CHIEF]:
        messages.error(request, 'Você não tem permissão para delegar tarefas.')
        return redirect('tasks:task_list')

    # Filtra usuários para atribuir: se Gerente/Chefe, só da mesma área.
    if request.user.role in [Role.MANAGER, Role.CHIEF]:
        if request.user.area:
            assignees = User.objects.filter(area=request.user.area, is_active=True).exclude(id=request.user.id)
        else:
            assignees = User.objects.filter(is_active=True).exclude(id=request.user.id)
    else:
        assignees = User.objects.filter(is_active=True).exclude(id=request.user.id)

    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        assignee_id = request.POST.get('assignee')
        due_date = request.POST.get('due_date')

        assignee = get_object_or_404(User, id=assignee_id)

        task = Task.objects.create(
            title=title,
            description=description,
            assigner=request.user,
            assignee=assignee,
            due_date=due_date
        )

        # Criar notificação para o assignee
        Notification.objects.create(
            user=assignee,
            message=f"Nova tarefa delegada: {task.title}",
            link=f"/tasks/"
        )
        
        messages.success(request, 'Tarefa delegada com sucesso!')
        return redirect('tasks:task_list')

    return render(request, 'tasks/task_form.html', {'assignees': assignees})

@login_required
def task_update_status(request, pk):
    task = get_object_or_404(Task, pk=pk)
    
    # Apenas assignee (ou Master/TI) pode mudar status
    if request.user != task.assignee and request.user.role not in [Role.MASTER, Role.TI]:
        return redirect('tasks:task_list')

    if request.method == 'POST':
        new_status = request.POST.get('status')
        if new_status in dict(Task.Status.choices).keys():
            task.status = new_status
            task.save()
            
            # Notifica o assigner se concluída
            if new_status == Task.Status.COMPLETED:
                Notification.objects.create(
                    user=task.assigner,
                    message=f"{request.user.get_full_name()} concluiu a tarefa: {task.title}",
                    link=f"/tasks/"
                )
                
    return redirect('tasks:task_list')

@login_required
def mark_notification_read(request, pk):
    notif = get_object_or_404(Notification, pk=pk, user=request.user)
    notif.is_read = True
    notif.save()
    return JsonResponse({'status': 'ok'})

@login_required
def mark_all_notifications_read(request):
    Notification.objects.filter(user=request.user, is_read=False).update(is_read=True)
    return redirect(request.META.get('HTTP_REFERER', '/'))
