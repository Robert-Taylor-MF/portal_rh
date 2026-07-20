from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q, Count
from core.models import Area
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from .models import Manual, ManualHistory
from knowledge_base.models import Visibility, DocumentStatus
from accounts.models import Role
from tasks.models import Notification
from decimal import Decimal
import math
from django.utils import timezone
from datetime import timedelta

@login_required
def manual_area_list(request):
    """Listagem de Áreas de Manuais (Cards)"""
    q = request.GET.get('q', '')
    
    areas = Area.objects.filter(is_active=True)
    if request.user.role == Role.EMPLOYEE:
        if request.user.area:
            areas = areas.filter(Q(name='Global') | Q(id=request.user.area.id))
        else:
            areas = areas.filter(name='Global')
            
    if q:
        areas = areas.filter(name__icontains=q)
        
    areas = areas.annotate(
        manual_count=Count('manuals', filter=Q(manuals__status=DocumentStatus.PUBLISHED, manuals__is_deleted=False))
    ).order_by('name')
    
    return render(request, 'documents/manual_area_list.html', {'areas': areas, 'q': q})

@login_required
def manual_list_by_area(request, area_id):
    """Listagem de Manuais de uma Área específica"""
    area = get_object_or_404(Area, id=area_id)
    
    # Validação de acesso
    if request.user.role == Role.EMPLOYEE:
        if area.name != 'Global' and (not request.user.area or request.user.area.id != area.id):
            return redirect('documents:manual_area_list')
            
    q = request.GET.get('q', '')
    query = Q(status=DocumentStatus.PUBLISHED, area=area, is_deleted=False)
    
    if q:
        query &= Q(title__icontains=q)
        
    manuals = Manual.objects.filter(query).order_by('-updated_at')
    
    return render(request, 'documents/manual_list.html', {
        'manuals': manuals, 
        'area': area,
        'q': q
    })

@login_required
def manual_upload(request, pk=None):
    """View unificada para Upload de Arquivo"""
    manual = get_object_or_404(Manual, pk=pk) if pk else None
    
    if request.method == 'POST':
        title = request.POST.get('title')
        visibility = request.POST.get('visibility')
        file = request.FILES.get('file')
        action = request.POST.get('action')
        
        if not manual:
            manual = Manual(author=request.user, area=request.user.area)
        elif manual.status == DocumentStatus.PUBLISHED:
            clone = Manual(
                author=request.user,
                area=manual.area,
                parent_manual=manual,
                version=manual.version + Decimal('0.1')
            )
            manual = clone
            
        manual.title = title
        manual.visibility = visibility
        if file:
            manual.file = file
            
        is_new = manual.pk is None
        manual.save()
        
        _handle_workflow_action(request, manual, action, is_new)
        
        return redirect('knowledge_base:workpanel')
        
    return render(request, 'documents/manual_upload.html', {'manual': manual})

@login_required
def manual_create_rich(request, pk=None):
    """View para criar manual com Editor Rico (Google Docs style)"""
    manual = get_object_or_404(Manual, pk=pk) if pk else None
    
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        visibility = request.POST.get('visibility')
        action = request.POST.get('action')
        
        if not manual:
            manual = Manual(author=request.user, area=request.user.area)
        elif manual.status == DocumentStatus.PUBLISHED:
            clone = Manual(
                author=request.user,
                area=manual.area,
                parent_manual=manual,
                version=manual.version + Decimal('0.1')
            )
            manual = clone
            
        manual.title = title
        manual.visibility = visibility
        manual.content = content
        
        is_new = manual.pk is None
        manual.save()
        
        _handle_workflow_action(request, manual, action, is_new)
        
        return redirect('knowledge_base:workpanel')
        
    return render(request, 'documents/manual_form.html', {'manual': manual})

def _handle_workflow_action(request, manual, action, is_new):
    if action == 'save_draft':
        manual.status = DocumentStatus.DRAFT
        ManualHistory.objects.create(
            manual=manual,
            actor=request.user,
            action_type=ManualHistory.Action.CREATED if is_new else ManualHistory.Action.EDITED
        )
    elif action == 'submit_approval':
        manual.version = manual.version + Decimal('0.1')
        if request.user.role == Role.EMPLOYEE:
            manual.status = DocumentStatus.PENDING_CHIEF
            chiefs = request.user.area.users.filter(role=Role.CHIEF) if request.user.area else []
            for c in chiefs:
                Notification.objects.create(user=c, message=f"Novo manual para aprovação: {manual.title}", link="/wiki/workpanel/")
        elif request.user.role in [Role.CHIEF, Role.MANAGER, Role.MASTER, Role.TI]:
            manual.status = DocumentStatus.PENDING_MANAGER
            from django.contrib.auth import get_user_model
            User = get_user_model()
            managers = User.objects.filter(role__in=[Role.MANAGER, Role.MASTER, Role.TI])
            for m in managers:
                Notification.objects.create(user=m, message=f"Novo manual para aprovação final: {manual.title}", link="/wiki/workpanel/")
                
        ManualHistory.objects.create(
            manual=manual,
            actor=request.user,
            action_type=ManualHistory.Action.SUBMITTED,
            comment="Enviado para aprovação."
        )
            
    manual.save()

@login_required
def manual_detail(request, pk):
    manual = get_object_or_404(Manual, pk=pk)
    return render(request, 'documents/manual_detail.html', {'manual': manual})

@login_required
def approve_manual(request, pk):
    manual = get_object_or_404(Manual, pk=pk)
    if request.method == 'POST':
        if request.user.role == Role.CHIEF and manual.status == DocumentStatus.PENDING_CHIEF:
            manual.status = DocumentStatus.PENDING_MANAGER
            manual.save()
            ManualHistory.objects.create(manual=manual, actor=request.user, action_type=ManualHistory.Action.APPROVED_CHIEF, comment="Aprovado pela Chefia de Setor.")
            Notification.objects.create(user=manual.author, message=f"Seu manual '{manual.title}' foi aprovado pela Chefia.", link=f"/documents/manual/{manual.pk}/")
        
        elif request.user.role == Role.CHIEF and manual.status == DocumentStatus.PENDING_DELETION_CHIEF:
            manual.status = DocumentStatus.PENDING_DELETION_MANAGER
            manual.save()
            ManualHistory.objects.create(manual=manual, actor=request.user, action_type=ManualHistory.Action.APPROVED_CHIEF, comment="Exclusão aprovada pela Chefia.")

        elif request.user.role in [Role.MANAGER, Role.MASTER, Role.TI] and manual.status == DocumentStatus.PENDING_MANAGER:
            if manual.parent_manual:
                parent = manual.parent_manual
                parent.title = manual.title
                parent.content = manual.content
                if manual.file:
                    parent.file = manual.file
                parent.visibility = manual.visibility
                parent.version = Decimal(math.ceil(parent.version))
                if parent.version == manual.parent_manual.version:
                    parent.version += Decimal('1.0')
                parent.save()
                
                ManualHistory.objects.create(manual=parent, actor=request.user, action_type=ManualHistory.Action.APPROVED_MANAGER, comment=f"Nova versão {parent.version} substituída com sucesso.")
                manual.delete()
            else:
                manual.status = DocumentStatus.PUBLISHED
                manual.rejection_reason = None
                manual.version = Decimal(math.ceil(manual.version))
                manual.save()
                ManualHistory.objects.create(manual=manual, actor=request.user, action_type=ManualHistory.Action.APPROVED_MANAGER, comment=f"Versão {manual.version} Publicada!")
                Notification.objects.create(user=manual.author, message=f"Seu manual '{manual.title}' foi PUBLICADO!", link=f"/documents/manual/{manual.pk}/")
                
        elif request.user.role in [Role.MANAGER, Role.MASTER, Role.TI] and manual.status == DocumentStatus.PENDING_DELETION_MANAGER:
            manual.is_deleted = True
            manual.deleted_at = timezone.now()
            manual.save()
            ManualHistory.objects.create(manual=manual, actor=request.user, action_type=ManualHistory.Action.DELETED, comment="Exclusão aprovada pela Gerência.")
            
    return redirect('knowledge_base:workpanel')

@login_required
def reject_manual(request, pk):
    manual = get_object_or_404(Manual, pk=pk)
    if request.method == 'POST':
        reason = request.POST.get('reason')
        if request.user.role in [Role.CHIEF, Role.MANAGER, Role.MASTER, Role.TI]:
            if manual.status in [DocumentStatus.PENDING_DELETION_CHIEF, DocumentStatus.PENDING_DELETION_MANAGER]:
                manual.status = DocumentStatus.PUBLISHED
                manual.save()
                ManualHistory.objects.create(manual=manual, actor=request.user, action_type=ManualHistory.Action.REJECTED, comment=f"Exclusão negada: {reason}")
            else:
                manual.status = DocumentStatus.REJECTED
                manual.rejection_reason = reason
                manual.save()
                ManualHistory.objects.create(manual=manual, actor=request.user, action_type=ManualHistory.Action.REJECTED, comment=reason)
    return redirect('knowledge_base:workpanel')

@login_required
def delete_draft_manual(request, pk):
    manual = get_object_or_404(Manual, pk=pk)
    if manual.author == request.user and manual.status in [DocumentStatus.DRAFT, DocumentStatus.REJECTED]:
        manual.is_deleted = True
        manual.deleted_at = timezone.now()
        manual.save()
        ManualHistory.objects.create(manual=manual, actor=request.user, action_type=ManualHistory.Action.DELETED, comment="Excluído pelo autor.")
    return redirect('knowledge_base:workpanel')

@login_required
def request_deletion_manual(request, pk):
    manual = get_object_or_404(Manual, pk=pk)
    if manual.author == request.user and manual.status == DocumentStatus.PUBLISHED:
        manual.status = DocumentStatus.PENDING_DELETION_CHIEF
        manual.save()
        ManualHistory.objects.create(manual=manual, actor=request.user, action_type=ManualHistory.Action.DELETION_REQUESTED, comment="Autor solicitou a exclusão.")
    return redirect('documents:manual_area_list')
