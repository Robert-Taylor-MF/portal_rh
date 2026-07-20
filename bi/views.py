from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
import pyodbc
from accounts.models import Role
from .models import CorporeRMConfig

@login_required
def dashboard(request):
    """View principal do Business Intelligence"""
    return render(request, 'bi/dashboard.html')

@login_required
def db_config(request):
    """Configuração do Banco de Dados TOTVS - Apenas TI/MASTER"""
    if request.user.role not in [Role.TI, Role.MASTER]:
        messages.error(request, 'Você não tem permissão para acessar esta área.')
        return redirect('bi:dashboard')
        
    config = CorporeRMConfig.get_config()
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        # Atualiza dados no objeto
        config.host = request.POST.get('host', config.host)
        config.port = request.POST.get('port', config.port)
        config.database_name = request.POST.get('database_name', config.database_name)
        config.username = request.POST.get('username', config.username)
        
        # Só atualiza a senha se for preenchida no form
        new_pass = request.POST.get('password')
        if new_pass:
            config.password = new_pass
            
        config.save()
        
        if action == 'test':
            try:
                conn_str = (
                    f"DRIVER={{ODBC Driver 17 for SQL Server}};"
                    f"SERVER={config.host},{config.port};"
                    f"DATABASE={config.database_name};"
                    f"UID={config.username};"
                    f"PWD={config.password}"
                )
                conn = pyodbc.connect(conn_str, timeout=5)
                conn.close()
                messages.success(request, 'Conexão estabelecida com sucesso!')
            except Exception as e:
                messages.error(request, f'Erro ao conectar: {str(e)}')
        else:
            messages.success(request, 'Configurações salvas com sucesso.')
            
        return redirect('bi:db_config')
        
    return render(request, 'bi/db_config.html', {'config': config})

@login_required
def api_turnover_data(request):
    """Endpoint que retorna os dados do Turnover em JSON para o gráfico"""
    config = CorporeRMConfig.get_config()
    
    if not config.is_active or not config.host:
        return JsonResponse({'error': 'Configuração do banco de dados não está ativa ou preenchida.'}, status=400)
        
    try:
        conn_str = (
            f"DRIVER={{ODBC Driver 17 for SQL Server}};"
            f"SERVER={config.host},{config.port};"
            f"DATABASE={config.database_name};"
            f"UID={config.username};"
            f"PWD={config.password}"
        )
        conn = pyodbc.connect(conn_str, timeout=5)
        cursor = conn.cursor()
        
        # Executa a stored procedure
        cursor.execute("SET NOCOUNT ON; EXEC SP_DEMISSOES_VOLUNT_INVOLUNT")
        rows = cursor.fetchall()
        
        data = []
        for row in rows:
            data.append({
                'ano': row[0],
                'mes': row[1],
                'voluntarias': row[2],
                'involuntarias': row[3],
                'total': row[4]
            })
            
        conn.close()
        return JsonResponse({'status': 'success', 'data': data})
        
    except Exception as e:
        # Se falhar, retorna mock data para fins de demonstração visual se a conexão real não existir
        mock_data = [
            {'ano': 2025, 'mes': 'janeiro', 'voluntarias': 41, 'involuntarias': 58, 'total': 99},
            {'ano': 2025, 'mes': 'fevereiro', 'voluntarias': 30, 'involuntarias': 98, 'total': 128},
            {'ano': 2025, 'mes': 'março', 'voluntarias': 50, 'involuntarias': 79, 'total': 129},
            {'ano': 2025, 'mes': 'abril', 'voluntarias': 51, 'involuntarias': 91, 'total': 142},
            {'ano': 2025, 'mes': 'maio', 'voluntarias': 53, 'involuntarias': 102, 'total': 155},
            {'ano': 2025, 'mes': 'junho', 'voluntarias': 36, 'involuntarias': 91, 'total': 127},
        ]
        return JsonResponse({'status': 'mock', 'data': mock_data, 'message': f'Usando dados simulados devido ao erro: {str(e)}'})
