from django.shortcuts import render, redirect
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Sum, Count
from django.utils import timezone


def home_view(request):
    """Vue de la page d'accueil (Landing Page)."""
    if request.user.is_authenticated:
        return redirect('dashboard')
    return render(request, 'home.html')


def login_view(request):
    """Vue de connexion : redirige si déjà connecté, sinon gère le formulaire."""
    if request.user.is_authenticated:
        return redirect_dashboard_by_role(request.user)

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            messages.success(request, f"Bienvenue, {user.get_full_name() or user.username} !")
            return redirect_dashboard_by_role(user)
        else:
            messages.error(request, "Identifiants invalides. Veuillez réessayer.")
    else:
        form = AuthenticationForm()

    return render(request, 'authentication/login.html', {'form': form})

def register_view(request):
    """Vue d'inscription."""
    if request.user.is_authenticated:
        return redirect('dashboard')
        
    if request.method == 'POST':
        from authentification.forms import CustomUserCreationForm
        form = CustomUserCreationForm(request.POST)
        if form.is_valid():
            user = form.save()
            auth_login(request, user)
            messages.success(request, "Inscription réussie ! Bienvenue.")
            return redirect('dashboard')
        else:
            messages.error(request, "Veuillez corriger les erreurs ci-dessous.")
    else:
        from authentification.forms import CustomUserCreationForm
        form = CustomUserCreationForm()
        
    return render(request, 'authentication/register.html', {'form': form})


def logout_view(request):
    """Vue de déconnexion."""
    auth_logout(request)
    messages.info(request, "Vous avez été déconnecté avec succès.")
    return redirect('login')


def redirect_dashboard_by_role(user):
    """Redirige selon le rôle de l'utilisateur."""
    return redirect('dashboard')


@login_required
def dashboard_view(request):
    """
    Vue du tableau de bord principal.
    Affiche les statistiques globales : clients, prêts, paiements.
    Accessible à tous les utilisateurs connectés.
    """
    from clients.models import Client
    from loans.models import Loan, Installment
    from payments.models import Payment

    today = timezone.now().date()
    current_month = today.replace(day=1)

    # ── Statistiques Clients ──
    total_clients = Client.objects.count()
    clients_ce_mois = Client.objects.filter(date_creation__date__gte=current_month).count()

    # ── Statistiques Prêts ──
    total_prets = Loan.objects.count()
    prets_en_attente = Loan.objects.filter(status='PENDING').count()
    prets_actifs = Loan.objects.filter(status='ACTIVE').count()
    prets_termines = Loan.objects.filter(status='COMPLETED').count()
    prets_refuses = Loan.objects.filter(status='REJECTED').count()

    montant_decaisse = Loan.objects.filter(
        status__in=['ACTIVE', 'COMPLETED']
    ).aggregate(total=Sum('montant_accorde'))['total'] or 0

    # ── Statistiques Paiements ──
    paiements_ce_mois = Payment.objects.filter(
        date_payment__gte=current_month, status='COMPLETED'
    ).aggregate(total=Sum('amount'))['total'] or 0

    total_recouvre = Payment.objects.filter(
        status='COMPLETED'
    ).aggregate(total=Sum('amount'))['total'] or 0

    # ── Échéances en retard ──
    echeances_retard = Installment.objects.filter(
        due_date__lt=today,
        status__in=['UNPAID', 'PARTIAL', 'OVERDUE']
    ).count()

    # ── Derniers prêts ──
    derniers_prets = Loan.objects.select_related('client').order_by('-date_demande')[:8]

    # ── Derniers paiements ──
    derniers_paiements = Payment.objects.select_related(
        'loan', 'loan__client'
    ).order_by('-date_payment', '-created_at')[:6]

    context = {
        'total_clients': total_clients,
        'clients_ce_mois': clients_ce_mois,
        'total_prets': total_prets,
        'prets_en_attente': prets_en_attente,
        'prets_actifs': prets_actifs,
        'prets_termines': prets_termines,
        'prets_refuses': prets_refuses,
        'montant_decaisse': montant_decaisse,
        'paiements_ce_mois': paiements_ce_mois,
        'total_recouvre': total_recouvre,
        'echeances_retard': echeances_retard,
        'derniers_prets': derniers_prets,
        'derniers_paiements': derniers_paiements,
        'today': today,
    }

    return render(request, 'dashboard/dashboard.html', context)