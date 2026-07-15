from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth import get_user_model
from django.contrib import messages
from .models import Role
from core.models import Area

User = get_user_model()

def is_admin_role(user):
    return user.is_authenticated and user.role in [Role.MASTER, Role.TI]

@user_passes_test(is_admin_role, login_url='/accounts/login/')
def user_list(request):
    # Ocultar soft deleted
    users = User.objects.filter(is_active=True).order_by('first_name')
    return render(request, 'accounts/user_list.html', {'users': users})

@user_passes_test(is_admin_role, login_url='/accounts/login/')
def user_create(request):
    areas = Area.objects.all()
    roles = Role.choices
    
    if request.method == 'POST':
        first_name = request.POST.get('first_name')
        email = request.POST.get('email')
        matricula = request.POST.get('matricula')
        role = request.POST.get('role')
        area_id = request.POST.get('area')
        password = request.POST.get('password')
        
        try:
            user = User(
                username=matricula,
                matricula=matricula,
                first_name=first_name,
                email=email,
                role=role,
                area_id=area_id if area_id else None
            )
            user.set_password(password)
            user.save()
            return redirect('accounts:user_list')
        except ValueError as e:
            messages.error(request, str(e))
            
    return render(request, 'accounts/user_form.html', {'areas': areas, 'roles': roles})

@user_passes_test(is_admin_role, login_url='/accounts/login/')
def user_edit(request, pk):
    user_obj = get_object_or_404(User, pk=pk)
    areas = Area.objects.all()
    roles = Role.choices
    
    if request.method == 'POST':
        user_obj.first_name = request.POST.get('first_name')
        user_obj.email = request.POST.get('email')
        user_obj.role = request.POST.get('role')
        area_id = request.POST.get('area')
        user_obj.area_id = area_id if area_id else None
        
        password = request.POST.get('password')
        if password: # se digitou algo, atualiza
            user_obj.set_password(password)
            
        try:
            user_obj.save()
            return redirect('accounts:user_list')
        except ValueError as e:
            messages.error(request, str(e))
            
    return render(request, 'accounts/user_form.html', {'areas': areas, 'roles': roles, 'user_obj': user_obj})
