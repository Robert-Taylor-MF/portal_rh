from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import get_user_model
from accounts.models import Role
from .models import SystemConfig, Area

User = get_user_model()

def setup_step_1(request):
    # Lógica mantida...
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        user = User(email=email, username=email, role=Role.MASTER)
        user.set_password(password)
        user.save()
        return redirect('core:setup_step_2')
    return render(request, 'core/setup_step_1.html')

def setup_step_2(request):
    # Lógica mantida...
    if request.method == 'POST':
        nome = request.POST.get('nome')
        matricula = request.POST.get('matricula')
        email = request.POST.get('email')
        password = request.POST.get('password')
        
        user = User(
            first_name=nome,
            email=email,
            username=matricula,
            matricula=matricula,
            role=Role.MANAGER
        )
        user.set_password(password)
        user.save()
        return redirect('core:setup_step_3')
    return render(request, 'core/setup_step_2.html')

def setup_step_3(request):
    # Lógica mantida...
    if request.method == 'POST':
        area_name = request.POST.get('area_name')
        area = Area(name=area_name, description="Criada no Setup")
        area.save()
        
        config, created = SystemConfig.objects.get_or_create(id=1)
        config.is_setup_complete = True
        config.save()
        return redirect('/accounts/login/')
    return render(request, 'core/setup_step_3.html')


# --- Gestão de Áreas (Master e TI apenas) ---
def is_admin_role(user):
    return user.is_authenticated and user.role in [Role.MASTER, Role.TI]

@user_passes_test(is_admin_role, login_url='/accounts/login/')
def area_list(request):
    areas = Area.objects.all().order_by('name')
    return render(request, 'core/areas/area_list.html', {'areas': areas})

@user_passes_test(is_admin_role, login_url='/accounts/login/')
def area_create(request, pk=None):
    area = get_object_or_404(Area, pk=pk) if pk else None
    
    if request.method == 'POST':
        name = request.POST.get('name')
        description = request.POST.get('description')
        
        if not area:
            area = Area()
            
        area.name = name
        area.description = description
        area.save()
        
        return redirect('core:area_list')
        
    return render(request, 'core/areas/area_form.html', {'area': area})
