from django.shortcuts import render, redirect
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages
from django.db.models import Sum
from clients.models import Client
from loans.models import Loan, Installment
from payments.models import Payment

def home_view(request):
    if request.user.is_authenticated:
        return redirect_dashboard_by_role(request.user)
    return render(request, 'authentification/home.html')

def login_view(request):
    if request.user.is_authenticated:
        return redirect_dashboard_by_role(request.user)

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            messages.success(request, f"Bienvenue, {user.username} !")
            return redirect_dashboard_by_role(user)
        else:
            messages.error(request, "Identifiants invalides.")
    else:
        form = AuthenticationForm()
        
    return render(request, 'authentification/login.html', {'form': form})

def logout_view(request):
    auth_logout(request)
    messages.info(request, "Vous avez été déconnecté.")
    return redirect('authentification:login')

@login_required
def dashboard_view(request):
    # Statistiques réelles depuis la base de données
    stats = {
        'total_clients': Client.objects.count(),
        'active_loans': Loan.objects.filter(status='ACTIVE').count(),
        'completed_payments': Payment.objects.filter(status='COMPLETED').count(),
        'overdue_installments': Installment.objects.filter(status='OVERDUE').count(),
        'total_amount_loaned': Loan.objects.filter(status__in=['APPROVED', 'ACTIVE', 'COMPLETED']).aggregate(Sum('montant_accorde'))['montant_accorde__sum'] or 0,
    }
    
    # Activités récentes: les 10 derniers prêts demandés
    recent_loans = Loan.objects.select_related('client').order_by('-date_demande')[:10]
    
    # Les 10 derniers paiements
    recent_payments = Payment.objects.select_related('loan', 'loan__client').order_by('-created_at')[:10]
    
    # Combiner et trier les activités récentes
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
    recent_activities = activities[:10]
    
    return render(request, 'authentification/dashboard.html', {
        'title': 'Tableau de bord',
        'stats': stats,
        'recent_activities': recent_activities,
    })

def redirect_dashboard_by_role(user):
    if user.role == 'ADMIN':
        return redirect('authentification:dashboard')
    return redirect('clients:client_list')