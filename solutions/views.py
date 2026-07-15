from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from .models import Solution
from accounts.models import Role

@login_required
def solution_list(request):
    """Lista todas as soluções."""
    q = request.GET.get('q', '').strip()
    system = request.GET.get('system', '').strip()
    
    solutions = Solution.objects.all().order_by('-updated_at')
    
    if q:
        solutions = solutions.filter(Q(title__icontains=q) | Q(error_description__icontains=q) | Q(resolution__icontains=q))
    if system:
        solutions = solutions.filter(system__icontains=system)
        
    systems_available = Solution.objects.values_list('system', flat=True).distinct().order_by('system')
        
    return render(request, 'solutions/solution_list.html', {
        'solutions': solutions,
        'q': q,
        'selected_system': system,
        'systems': systems_available
    })

@login_required
def solution_detail(request, pk):
    """Exibe detalhes de uma solução."""
    solution = get_object_or_404(Solution, pk=pk)
    return render(request, 'solutions/solution_detail.html', {'solution': solution})

@login_required
def solution_editor(request, pk=None):
    """Cria ou edita uma solução (Apenas TI e MASTER)."""
    if request.user.role not in [Role.TI, Role.MASTER]:
        return redirect('solutions:solution_list')
        
    solution = get_object_or_404(Solution, pk=pk) if pk else None
    
    if request.method == 'POST':
        title = request.POST.get('title')
        system = request.POST.get('system')
        error_description = request.POST.get('error_description')
        resolution = request.POST.get('resolution')
        
        if not solution:
            solution = Solution(author=request.user)
            
        solution.title = title
        solution.system = system
        solution.error_description = error_description
        solution.resolution = resolution
        solution.save()
        
        return redirect('solutions:solution_detail', pk=solution.pk)
        
    return render(request, 'solutions/solution_form.html', {'solution': solution})

@login_required
def solution_delete(request, pk):
    """Exclui uma solução (Apenas TI e MASTER)."""
    if request.user.role not in [Role.TI, Role.MASTER]:
        return redirect('solutions:solution_list')
        
    solution = get_object_or_404(Solution, pk=pk)
    if request.method == 'POST':
        solution.delete()
        return redirect('solutions:solution_list')
    
    return redirect('solutions:solution_detail', pk=pk)
