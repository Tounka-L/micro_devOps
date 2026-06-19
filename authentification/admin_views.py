from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth import login as auth_login
from django.contrib import messages
from django.db.models import Sum

from clients.models import Client
from loans.models import Loan, Installment
from payments.models import Payment
from authentification.models import CustomUser

def is_admin(user):
    return user.is_authenticated and user.role == 'ADMIN'

def admin_login_view(request):
    """Page de connexion spécifique pour l'administration."""
    if request.user.is_authenticated and request.user.role == 'ADMIN':
        return redirect('admin_panel:panel')
        
    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            if user.role == 'ADMIN':
                auth_login(request, user)
                messages.success(request, f"Bienvenue dans l'administration, {user.username} !")
                return redirect('admin_panel:panel')
            else:
                messages.error(request, "Accès refusé. Vous n'avez pas les privilèges d'administrateur.")
        else:
            messages.error(request, "Identifiants invalides.")
    else:
        form = AuthenticationForm()
        
    return render(request, 'admin_layout/admin_login.html', {'form': form})

@login_required
@user_passes_test(is_admin)
def panel_view(request):
    """Vue d'ensemble du panel administrateur."""
    stats = {
        'total_clients': Client.objects.count(),
        'active_loans': Loan.objects.filter(status='ACTIVE').count(),
        'pending_loans': Loan.objects.filter(status='PENDING').count(),
        'completed_payments': Payment.objects.filter(status='COMPLETED').count(),
        'overdue_installments': Installment.objects.filter(status='OVERDUE').count(),
        'total_amount_loaned': Loan.objects.filter(status__in=['APPROVED', 'ACTIVE', 'COMPLETED']).aggregate(Sum('montant_accorde'))['montant_accorde__sum'] or 0,
    }

    # Activités récentes
    recent_loans = Loan.objects.select_related('client').order_by('-date_demande')[:5]
    recent_payments = Payment.objects.select_related('loan', 'loan__client').order_by('-created_at')[:5]

    activities = []
    for l in recent_loans:
        activities.append({
            'client': l.client,
            'action': f"Demande de prêt #{l.id} ({l.montant_demande} FCFA) - {l.get_status_display()}",
            'date': l.date_demande,
            'url': f"/loans/{l.id}/"
        })
    for p in recent_payments:
        activities.append({
            'client': p.loan.client,
            'action': f"Paiement #{p.id} ({p.amount} FCFA)",
            'date': p.created_at,
            'url': f"/payments/{p.id}/"
        })

    activities.sort(key=lambda x: x['date'], reverse=True)
    recent_activities = activities[:8]

    return render(request, 'admin_layout/panel.html', {
        'stats': stats,
        'recent_activities': recent_activities,
    })

@login_required
@user_passes_test(is_admin)
def clients_view(request):
    """Gestion des clients dans le panel admin."""
    query = request.GET.get('q', '')
    clients = Client.objects.all().order_by('-date_creation')
    if query:
        clients = clients.filter(nom__icontains=query) | clients.filter(telephone__icontains=query)
    
    return render(request, 'admin_layout/admin_clients.html', {
        'clients': clients,
        'query': query
    })

@login_required
@user_passes_test(is_admin)
def loans_view(request):
    """Gestion des prêts dans le panel admin."""
    query = request.GET.get('q', '')
    status = request.GET.get('status', '')
    loans = Loan.objects.select_related('client').order_by('-date_demande')
    
    if query:
        loans = loans.filter(client__nom__icontains=query) | loans.filter(client__telephone__icontains=query)
    if status:
        loans = loans.filter(status=status)
        
    return render(request, 'admin_layout/admin_loans.html', {
        'loans': loans,
        'query': query,
        'status_filter': status,
        'status_choices': Loan.STATUS_CHOICES
    })

@login_required
@user_passes_test(is_admin)
def payments_view(request):
    """Gestion des paiements dans le panel admin."""
    query = request.GET.get('q', '')

    payments = Payment.objects.select_related('loan', 'loan__client').order_by('-created_at')

    if query:
        payments = payments.filter(loan__client__nom__icontains=query) | payments.filter(loan__client__telephone__icontains=query)

    return render(request, 'admin_layout/admin_payments.html', {
        'payments': payments,
        'query': query
    })

@login_required
@user_passes_test(is_admin)
def users_view(request):
    """Gestion des utilisateurs/agents dans le panel admin."""
    users = CustomUser.objects.all().order_by('-date_joined')
    return render(request, 'admin_layout/admin_users.html', {
        'users': users
    })

@login_required
@user_passes_test(is_admin)
def reports_view(request):
    """Rapports dans le panel admin."""
    stats = {
        'total_amount_loaned': Loan.objects.filter(status__in=['APPROVED', 'ACTIVE', 'COMPLETED']).aggregate(Sum('montant_accorde'))['montant_accorde__sum'] or 0,
        'completed_payments': Payment.objects.filter(status='COMPLETED').count(),
        'pending_loans': Loan.objects.filter(status='PENDING').count(),
        'overdue_installments': Installment.objects.filter(status='OVERDUE').count(),
    }
    return render(request, 'admin_layout/admin_reports.html', {'stats': stats})

@login_required
@user_passes_test(is_admin)
def security_view(request):
    """Sécurité et logs dans le panel admin."""
    return render(request, 'admin_layout/admin_security.html', {})

@login_required
@user_passes_test(is_admin)
def overdues_view(request):
    overdue_loans = Loan.objects.select_related('client').filter(status='ACTIVE').order_by('-date_demande')

    return render(request, 'admin_layout/admin_overdues.html', {
        'overdue_loans': overdue_loans
    })