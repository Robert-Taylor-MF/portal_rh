from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.core.paginator import Paginator
from .models import Article, DocumentStatus, Visibility, ArticleHistory
from core.models import Area
from accounts.models import Role
from tasks.models import Notification
from decimal import Decimal
import math

@login_required
def wiki_dashboard(request):
    """Listagem principal da Wiki"""
    # Todos podem ver artigos PUBLICOS PUBLICADOS
    public_articles = Article.objects.filter(
        status=DocumentStatus.PUBLISHED, 
        visibility=Visibility.PUBLIC,
        is_deleted=False
    ).order_by('-updated_at')
    
    private_articles = Article.objects.none()
    
    # Master, TI e Manager podem ver TODOS os PRIVADOS PUBLICADOS de qualquer área
    if request.user.role in [Role.MASTER, Role.TI, Role.MANAGER]:
        private_articles = Article.objects.filter(
            status=DocumentStatus.PUBLISHED, 
            visibility=Visibility.PRIVATE,
            is_deleted=False
        ).order_by('-updated_at')
    # Se tiver area vinculada (Funcionários, Chefias), podem ver também os PRIVADOS PUBLICADOS da própria area
    elif request.user.area:
        private_articles = Article.objects.filter(
            status=DocumentStatus.PUBLISHED, 
            visibility=Visibility.PRIVATE, 
            area=request.user.area,
            is_deleted=False
        ).order_by('-updated_at')
        
    # Pega todos os autores que já escreveram algo publicado para o filtro
    from accounts.models import User
    authors = User.objects.filter(authored_articles__status=DocumentStatus.PUBLISHED).distinct().order_by('first_name', 'username')
    
    # Parâmetros de Filtro
    q = request.GET.get('q', '').strip()
    author_id = request.GET.get('author')
    date_from = request.GET.get('date_from')
    date_to = request.GET.get('date_to')
    active_tab = request.GET.get('tab', 'public')
    
    def apply_filters(qs):
        if q:
            qs = qs.filter(Q(title__icontains=q) | Q(content__icontains=q))
        if author_id:
            qs = qs.filter(author_id=author_id)
        if date_from:
            qs = qs.filter(updated_at__date__gte=date_from)
        if date_to:
            qs = qs.filter(updated_at__date__lte=date_to)
        return qs

    public_articles = apply_filters(public_articles)
    private_articles = apply_filters(private_articles)
    
    # Paginação
    paginator_pub = Paginator(public_articles, 10)
    page_number_pub = request.GET.get('page_pub', 1)
    page_pub = paginator_pub.get_page(page_number_pub)
    
    paginator_priv = Paginator(private_articles, 10)
    page_number_priv = request.GET.get('page_priv', 1)
    page_priv = paginator_priv.get_page(page_number_priv)

    return render(request, 'knowledge_base/dashboard.html', {
        'page_pub': page_pub,
        'page_priv': page_priv,
        'authors': authors,
        'active_tab': active_tab,
        'q': q,
        'author_id': int(author_id) if author_id else '',
        'date_from': date_from,
        'date_to': date_to
    })

@login_required
def article_detail(request, pk):
    article = get_object_or_404(Article, pk=pk)
    # Lógica de controle de acesso (simplificada no MVP)
    return render(request, 'knowledge_base/article_detail.html', {'article': article})

@login_required
def article_editor(request, pk=None):
    article = get_object_or_404(Article, pk=pk) if pk else None
    
    if request.method == 'POST':
        title = request.POST.get('title')
        content = request.POST.get('content')
        visibility = request.POST.get('visibility')
        action = request.POST.get('action') # save_draft ou submit_approval
        
        if not article:
            article = Article(author=request.user, area=request.user.area)
        elif article.status == DocumentStatus.PUBLISHED:
            # Rascunho sombra: criar um novo artigo apontando para o original
            clone = Article(
                author=request.user,
                area=article.area,
                parent_article=article,
                version=article.version + Decimal('0.1')
            )
            article = clone
            
        article.title = title
        article.content = content
        article.visibility = visibility
        
        # Histórico de edição
        is_new = article.pk is None
        
        article.save() # Salva antes para ter o ID
        
        # Registra evento de histórico
        if action == 'save_draft':
            article.status = DocumentStatus.DRAFT
            ArticleHistory.objects.create(
                article=article,
                actor=request.user,
                action_type=ArticleHistory.Action.CREATED if is_new else ArticleHistory.Action.EDITED
            )
        elif action == 'submit_approval':
            # Aumenta a versão em 0.1 cada vez que é enviado
            article.version = article.version + Decimal('0.1')
            
            if request.user.role == Role.EMPLOYEE:
                article.status = DocumentStatus.PENDING_CHIEF
                # Notificar a Chefia da Área
                chiefs = request.user.area.users.filter(role=Role.CHIEF) if request.user.area else []
                for c in chiefs:
                    Notification.objects.create(user=c, message=f"Novo artigo para aprovação: {article.title}", link="/wiki/workpanel/")
            elif request.user.role in [Role.CHIEF, Role.MANAGER, Role.MASTER, Role.TI]:
                article.status = DocumentStatus.PENDING_MANAGER
                # Notificar os Managers
                from django.contrib.auth import get_user_model
                User = get_user_model()
                managers = User.objects.filter(role__in=[Role.MANAGER, Role.MASTER, Role.TI])
                for m in managers:
                    Notification.objects.create(user=m, message=f"Novo artigo para aprovação final: {article.title}", link="/wiki/workpanel/")
                    
            ArticleHistory.objects.create(
                article=article,
                actor=request.user,
                action_type=ArticleHistory.Action.SUBMITTED,
                comment="Enviado para aprovação."
            )
                
        # Validação: Se era PUBLICADO PRIVADO e virou PÚBLICO
        if not is_new and article.status == DocumentStatus.PUBLISHED and visibility == Visibility.PUBLIC:
            # Rebaixa o status para forçar aprovação gerencial novamente
            article.status = DocumentStatus.PENDING_MANAGER
            
        article.save()
        return redirect('knowledge_base:dashboard')
        
    return render(request, 'knowledge_base/article_editor.html', {'article': article})

@login_required
def workpanel(request):
    """Painel de Aprovações Pendentes e Meus Documentos"""
    from documents.models import Manual
    from itertools import chain
    
    my_drafts_art = Article.objects.filter(author=request.user, is_deleted=False, status__in=[
        DocumentStatus.DRAFT, 
        DocumentStatus.REJECTED,
    ])
    my_drafts_man = Manual.objects.filter(author=request.user, is_deleted=False, status__in=[
        DocumentStatus.DRAFT, 
        DocumentStatus.REJECTED,
    ])
    my_drafts = sorted(chain(my_drafts_art, my_drafts_man), key=lambda x: x.updated_at, reverse=True)
    
    my_pending_art = Article.objects.filter(author=request.user, is_deleted=False, status__in=[
        DocumentStatus.PENDING_CHIEF,
        DocumentStatus.PENDING_MANAGER,
        DocumentStatus.PENDING_DELETION_CHIEF,
        DocumentStatus.PENDING_DELETION_MANAGER
    ])
    my_pending_man = Manual.objects.filter(author=request.user, is_deleted=False, status__in=[
        DocumentStatus.PENDING_CHIEF,
        DocumentStatus.PENDING_MANAGER,
        DocumentStatus.PENDING_DELETION_CHIEF,
        DocumentStatus.PENDING_DELETION_MANAGER
    ])
    my_pending = sorted(chain(my_pending_art, my_pending_man), key=lambda x: x.updated_at, reverse=True)
    
    pending_approvals_art = Article.objects.none()
    pending_approvals_man = Manual.objects.none()
    
    if request.user.role == Role.CHIEF:
        # Chefia aprova documentos da SUA área
        pending_approvals_art = Article.objects.filter(
            status__in=[DocumentStatus.PENDING_CHIEF, DocumentStatus.PENDING_DELETION_CHIEF], 
            area=request.user.area,
            is_deleted=False
        )
        pending_approvals_man = Manual.objects.filter(
            status__in=[DocumentStatus.PENDING_CHIEF, DocumentStatus.PENDING_DELETION_CHIEF], 
            area=request.user.area,
            is_deleted=False
        )
    elif request.user.role in [Role.MANAGER, Role.MASTER, Role.TI]:
        # Gerência (ou superiores) aprova tudo que chega no nível Manager
        pending_approvals_art = Article.objects.filter(
            status__in=[DocumentStatus.PENDING_MANAGER, DocumentStatus.PENDING_DELETION_MANAGER],
            is_deleted=False
        )
        pending_approvals_man = Manual.objects.filter(
            status__in=[DocumentStatus.PENDING_MANAGER, DocumentStatus.PENDING_DELETION_MANAGER],
            is_deleted=False
        )
        
    pending_approvals = sorted(chain(pending_approvals_art, pending_approvals_man), key=lambda x: x.updated_at, reverse=True)
        
    active_tab = request.GET.get('tab', 'rascunhos')
    
    context = {
        'my_drafts': my_drafts,
        'my_pending': my_pending,
        'pending_approvals': pending_approvals,
        'active_tab': active_tab
    }
    return render(request, 'knowledge_base/workpanel.html', context)

@login_required
def approve_article(request, pk):
    article = get_object_or_404(Article, pk=pk)
    
    if request.method == 'POST':
        # Chefia aprovando -> Vai para Manager
        if request.user.role == Role.CHIEF and article.status == DocumentStatus.PENDING_CHIEF:
            article.status = DocumentStatus.PENDING_MANAGER
            article.save()
            ArticleHistory.objects.create(article=article, actor=request.user, action_type=ArticleHistory.Action.APPROVED_CHIEF, comment="Aprovado pela Chefia de Setor.")
            Notification.objects.create(user=article.author, message=f"Seu artigo '{article.title}' foi aprovado pela Chefia e foi para a Gerência.", link=f"/wiki/article/{article.pk}/")
            # Notificar Gerentes
            from django.contrib.auth import get_user_model
            User = get_user_model()
            managers = User.objects.filter(role__in=[Role.MANAGER, Role.MASTER, Role.TI])
            for m in managers:
                Notification.objects.create(user=m, message=f"Novo artigo aprovado pela Chefia, aguardando você: {article.title}", link="/wiki/workpanel/")
                
        # Chefia aprovando EXCLUSÃO -> Vai para Manager
        elif request.user.role == Role.CHIEF and article.status == DocumentStatus.PENDING_DELETION_CHIEF:
            article.status = DocumentStatus.PENDING_DELETION_MANAGER
            article.save()
            ArticleHistory.objects.create(article=article, actor=request.user, action_type=ArticleHistory.Action.APPROVED_CHIEF, comment="Exclusão aprovada pela Chefia. Aguardando Gerência.")
            # Notificar Gerentes
            from django.contrib.auth import get_user_model
            User = get_user_model()
            managers = User.objects.filter(role__in=[Role.MANAGER, Role.MASTER, Role.TI])
            for m in managers:
                Notification.objects.create(user=m, message=f"Exclusão aprovada pela Chefia, aguardando você: {article.title}", link="/wiki/workpanel/")
                
        # Manager aprovando -> Publicado
        elif request.user.role in [Role.MANAGER, Role.MASTER, Role.TI] and article.status == DocumentStatus.PENDING_MANAGER:
            if article.parent_article:
                parent = article.parent_article
                parent.title = article.title
                parent.content = article.content
                parent.visibility = article.visibility
                parent.version = Decimal(math.ceil(parent.version))
                if parent.version == article.parent_article.version: # Evitar que 2.0 pule pra 2.0, vai pra 3.0
                    parent.version += Decimal('1.0')
                parent.save()
                
                ArticleHistory.objects.create(article=parent, actor=request.user, action_type=ArticleHistory.Action.APPROVED_MANAGER, comment=f"Nova versão {parent.version} substituída com sucesso.")
                Notification.objects.create(user=article.author, message=f"A nova versão do seu artigo '{parent.title}' foi PUBLICADA!", link=f"/wiki/article/{parent.pk}/")
                article.delete() # Exclui a proposta
            else:
                article.status = DocumentStatus.PUBLISHED
                article.rejection_reason = None
                article.version = Decimal(math.ceil(article.version)) # Ex: 1.2 vira 2.0
                article.save()
                ArticleHistory.objects.create(article=article, actor=request.user, action_type=ArticleHistory.Action.APPROVED_MANAGER, comment=f"Versão {article.version} Publicada!")
                Notification.objects.create(user=article.author, message=f"Seu artigo '{article.title}' foi PUBLICADO!", link=f"/wiki/article/{article.pk}/")
                
        # Manager aprovando EXCLUSÃO -> Lixeira
        elif request.user.role in [Role.MANAGER, Role.MASTER, Role.TI] and article.status == DocumentStatus.PENDING_DELETION_MANAGER:
            from django.utils import timezone
            article.is_deleted = True
            article.deleted_at = timezone.now()
            article.save()
            ArticleHistory.objects.create(article=article, actor=request.user, action_type=ArticleHistory.Action.DELETED, comment="Exclusão aprovada pela Gerência. Movido para a lixeira.")
            Notification.objects.create(user=article.author, message=f"A exclusão do seu artigo '{article.title}' foi concluída.", link="/wiki/trash/")
            
    return redirect('knowledge_base:workpanel')

@login_required
def reject_article(request, pk):
    article = get_object_or_404(Article, pk=pk)
    
    if request.method == 'POST':
        reason = request.POST.get('reason')
        # Chefia ou Gerência rejeitando -> Volta pra rascunho/rejeitado ou para Publicado se for negação de exclusão
        if request.user.role in [Role.CHIEF, Role.MANAGER, Role.MASTER, Role.TI]:
            if article.status in [DocumentStatus.PENDING_DELETION_CHIEF, DocumentStatus.PENDING_DELETION_MANAGER]:
                article.status = DocumentStatus.PUBLISHED
                article.save()
                ArticleHistory.objects.create(article=article, actor=request.user, action_type=ArticleHistory.Action.REJECTED, comment=f"Exclusão negada: {reason}")
                Notification.objects.create(user=article.author, message=f"A exclusão do artigo '{article.title}' foi NEGADA. Motivo: {reason}", link=f"/wiki/article/{article.pk}/")
            else:
                article.status = DocumentStatus.REJECTED
                article.rejection_reason = reason
                article.save()
                ArticleHistory.objects.create(article=article, actor=request.user, action_type=ArticleHistory.Action.REJECTED, comment=reason)
                Notification.objects.create(user=article.author, message=f"Seu artigo '{article.title}' foi REJEITADO. Motivo: {reason}", link="/wiki/workpanel/")
            
    return redirect('knowledge_base:workpanel')

from django.utils import timezone
from datetime import timedelta

@login_required
def delete_draft(request, pk):
    """Exclui diretamente um rascunho (Soft delete)"""
    article = get_object_or_404(Article, pk=pk)
    if article.author == request.user and article.status in [DocumentStatus.DRAFT, DocumentStatus.REJECTED]:
        article.is_deleted = True
        article.deleted_at = timezone.now()
        article.save()
        ArticleHistory.objects.create(article=article, actor=request.user, action_type=ArticleHistory.Action.DELETED, comment="Excluído pelo autor.")
    return redirect('knowledge_base:workpanel')

@login_required
def request_deletion(request, pk):
    """Autor solicita exclusão de artigo publicado"""
    article = get_object_or_404(Article, pk=pk)
    if article.author == request.user and article.status == DocumentStatus.PUBLISHED:
        article.status = DocumentStatus.PENDING_DELETION_CHIEF
        article.save()
        ArticleHistory.objects.create(article=article, actor=request.user, action_type=ArticleHistory.Action.DELETION_REQUESTED, comment="Autor solicitou a exclusão.")
        
        # Notificar a Chefia da Área
        chiefs = request.user.area.users.filter(role=Role.CHIEF) if request.user.area else []
        for c in chiefs:
            Notification.objects.create(user=c, message=f"Solicitação de exclusão para o artigo: {article.title}", link="/wiki/workpanel/")
            
    return redirect('knowledge_base:dashboard')

@login_required
def trash_list(request):
    """Lista a lixeira, removendo definitivamente itens com mais de 10 dias"""
    limit_date = timezone.now() - timedelta(days=10)
    # Limpeza definitiva
    Article.objects.filter(is_deleted=True, deleted_at__lt=limit_date).delete()
    
    # Busca itens ainda na lixeira
    if request.user.role in [Role.MANAGER, Role.MASTER, Role.TI]:
        trash = Article.objects.filter(is_deleted=True).order_by('-deleted_at')
    elif request.user.role == Role.CHIEF:
        trash = Article.objects.filter(is_deleted=True, area=request.user.area).order_by('-deleted_at')
    else:
        trash = Article.objects.filter(is_deleted=True, author=request.user).order_by('-deleted_at')
        
    return render(request, 'knowledge_base/trash_list.html', {'trash': trash})

@login_required
def restore_article(request, pk):
    """Restaura item da lixeira como Rascunho (DRAFT)"""
    article = get_object_or_404(Article, pk=pk, is_deleted=True)
    
    # Pode restaurar: Autor, Chefia da área, ou Managers
    can_restore = False
    if article.author == request.user:
        can_restore = True
    elif request.user.role == Role.CHIEF and article.area == request.user.area:
        can_restore = True
    elif request.user.role in [Role.MANAGER, Role.MASTER, Role.TI]:
        can_restore = True
        
    if can_restore:
        article.is_deleted = False
        article.deleted_at = None
        article.status = DocumentStatus.DRAFT  # Volta como rascunho para ser aprovado
        article.save()
        ArticleHistory.objects.create(article=article, actor=request.user, action_type=ArticleHistory.Action.RESTORED, comment="Restaurado da lixeira (como Rascunho).")
        
    return redirect('knowledge_base:trash_list')
