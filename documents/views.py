from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from .models import Manual
from knowledge_base.models import Visibility, DocumentStatus
from accounts.models import Role

@login_required
def manual_list(request):
    """Listagem de Manuais Físicos (PDF/DOCX)"""
    
    # Mesma regra de visibilidade dos artigos
    query = Q(status=DocumentStatus.PUBLISHED, visibility=Visibility.PUBLIC)
    
    if request.user.area:
        query |= Q(status=DocumentStatus.PUBLISHED, visibility=Visibility.PRIVATE, area=request.user.area)
        
    if request.user.role in [Role.MASTER, Role.TI, Role.MANAGER]:
        query |= Q(status=DocumentStatus.PUBLISHED, visibility=Visibility.PRIVATE)
        
    manuals = Manual.objects.filter(query).order_by('-uploaded_at')
    
    return render(request, 'documents/manual_list.html', {'manuals': manuals})

@login_required
def manual_upload(request):
    if request.method == 'POST':
        title = request.POST.get('title')
        description = request.POST.get('description')
        visibility = request.POST.get('visibility')
        file = request.FILES.get('file')
        
        if file:
            manual = Manual(
                title=title,
                description=description,
                visibility=visibility,
                file=file,
                uploaded_by=request.user,
                area=request.user.area,
            )
            
            # Workflow: Funcionários -> Chefia -> Gerente
            if request.user.role == Role.EMPLOYEE:
                manual.status = DocumentStatus.PENDING_CHIEF
            else:
                manual.status = DocumentStatus.PENDING_MANAGER
                
            manual.save()
            return redirect('documents:manual_list')
            
    return render(request, 'documents/manual_upload.html')
