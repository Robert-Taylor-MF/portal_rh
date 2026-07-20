from django.shortcuts import redirect
from django.urls import reverse

class ForcePasswordChangeMiddleware:
    """
    Middleware que intercepta todas as requisições de usuários autenticados
    que possuem a flag must_change_password=True. Eles são redirecionados
    obrigatoriamente para a tela de troca de senha.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated and getattr(request.user, 'must_change_password', False):
            # Lista de URLs permitidas para não causar loop infinito
            try:
                allowed_paths = [
                    reverse('accounts:password_change_forced'),
                    reverse('accounts:logout'),
                ]
            except Exception:
                allowed_paths = ['/accounts/force-password-change/', '/accounts/logout/']
            
            # Permite o acesso se estiver na tela de troca de senha, logout ou arquivos estáticos/mídia
            if not any(request.path.startswith(path) for path in allowed_paths) and not request.path.startswith('/static/') and not request.path.startswith('/admin/'):
                return redirect('accounts:password_change_forced')
                
        response = self.get_response(request)
        return response
