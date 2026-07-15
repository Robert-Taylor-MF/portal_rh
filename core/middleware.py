from django.shortcuts import redirect
from django.urls import resolve
import threading
from core.models import SystemConfig

_thread_locals = threading.local()

def get_current_user():
    return getattr(_thread_locals, 'user', None)

class CurrentUserMiddleware:
    """
    Guarda o usuário atual no thread local para ser acessado pelos Signals (Auditoria)
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        _thread_locals.user = request.user
        response = self.get_response(request)
        return response

from core.models import SystemConfig

class SetupWizardMiddleware:
    """
    Verifica se o sistema já passou pelo fluxo obrigatório de inicialização.
    """
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        # 1. Definimos URLs que NÃO devem ser bloqueadas (ex: static files, media e as próprias URLs do setup)
        allowed_urls = ['setup_step_1', 'setup_step_2', 'setup_step_3']
        
        try:
            current_url_name = resolve(request.path_info).url_name
        except:
            current_url_name = None

        if current_url_name in allowed_urls or request.path.startswith('/static/') or request.path.startswith('/media/'):
            return self.get_response(request)

        # 2. Verifica no banco se o setup foi finalizado
        # Usamos filter().first() que é otimizado e evita exceções DoesNotExist
        setup_config = SystemConfig.objects.filter(id=1).first()

        # 3. Se não houver configuração ou se is_setup_complete for False, redireciona para o Setup.
        if not setup_config or not setup_config.is_setup_complete:
            return redirect('core:setup_step_1')

        return self.get_response(request)
