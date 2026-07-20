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

import random
import string
from django.core.mail import send_mail
from django.conf import settings
from django.contrib.auth import update_session_auth_hash
import re

def password_reset_request(request):
    if request.method == 'POST':
        username = request.POST.get('username')
        user = User.objects.filter(username=username).first()
        if user and user.email:
            request.session['reset_user_id'] = user.pk
            return redirect('accounts:password_reset_confirm')
        else:
            messages.error(request, "Usuário não encontrado ou não possui e-mail cadastrado.")
            
    return render(request, 'accounts/password_reset_request.html')

def mask_email(email):
    if not email or '@' not in email:
        return email
    local, domain = email.split('@', 1)
    if len(local) > 2:
        masked_local = local[:2] + '*' * (len(local) - 2)
    else:
        masked_local = local[0] + '*'
    
    domain_parts = domain.split('.')
    if len(domain_parts[0]) > 1:
        masked_domain = domain_parts[0][0] + '*' * (len(domain_parts[0]) - 1) + '.' + '.'.join(domain_parts[1:])
    else:
        masked_domain = domain
    
    return f"{masked_local}@{masked_domain}"

def password_reset_confirm(request):
    user_id = request.session.get('reset_user_id')
    if not user_id:
        return redirect('accounts:password_reset')
        
    user = get_object_or_404(User, pk=user_id)
    masked = mask_email(user.email)
    
    if request.method == 'POST':
        typed_email = request.POST.get('email')
        if typed_email.strip().lower() == user.email.strip().lower():
            # Generate random password
            temp_password = ''.join(random.choices(string.ascii_letters + string.digits + "!@#$%&*", k=8))
            
            user.set_password(temp_password)
            user.must_change_password = True
            user.save()
            
            # Send Email
            subject = "Recuperação de Senha - Portal RH"
            message = f"Olá {user.first_name or user.username},\n\nSua senha provisória foi gerada com sucesso.\n\nSenha Provisória: {temp_password}\n\nNo seu próximo login, o sistema exigirá que você cadastre uma nova senha.\n\nAtenciosamente,\nEquipe RH"
            send_mail(subject, message, settings.DEFAULT_FROM_EMAIL if hasattr(settings, 'DEFAULT_FROM_EMAIL') else 'noreply@portalrh.com', [user.email])
            
            # Clear session
            del request.session['reset_user_id']
            
            messages.success(request, "Senha redefinida com sucesso! A senha provisória foi enviada para o seu e-mail.")
            return redirect('login')
        else:
            messages.error(request, "O e-mail digitado não confere com o e-mail cadastrado.")
            
    return render(request, 'accounts/password_reset_confirm.html', {'masked_email': masked})

@login_required
def password_change_forced(request):
    if not request.user.must_change_password:
        return redirect(settings.LOGIN_REDIRECT_URL)
        
    if request.method == 'POST':
        new_password = request.POST.get('new_password')
        confirm_password = request.POST.get('confirm_password')
        
        if new_password != confirm_password:
            messages.error(request, "As senhas não coincidem.")
        elif len(new_password) < 8 or not re.search(r"[a-zA-Z]", new_password) or not re.search(r"[0-9]", new_password):
            messages.error(request, "A senha deve ter no mínimo 8 caracteres, contendo pelo menos uma letra e um número.")
        else:
            request.user.set_password(new_password)
            request.user.must_change_password = False
            request.user.save()
            
            update_session_auth_hash(request, request.user) # Mantém o usuário logado
            
            messages.success(request, "Senha atualizada com sucesso!")
            return redirect(settings.LOGIN_REDIRECT_URL)
            
    return render(request, 'accounts/password_change_forced.html')
