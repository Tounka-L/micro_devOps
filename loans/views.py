"""
Vues Django pour la gestion des prêts.

Ce module définit les vues pour les opérations CRUD sur les prêts:
- Liste avec recherche, filtrage et statistiques
- Création de demandes de prêt
- Validation, activation et modification (staff)
- Suppression (staff)
- Affichage détaillé
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.core.exceptions import ValidationError
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from django.utils import timezone
from .models import Loan, Installment
from clients.models import Client


@login_required
def loan_list(request):
    """
    Vue pour l'affichage de la liste des prêts avec recherche et filtrage.
    
    Fonctionnalités:
    - Recherche par client (nom, prénom, téléphone) ou motif
    - Filtrage par statut et client
    - Pagination (10 prêts par page)
    - Statistiques en temps réel (total, par statut, montant total)
    """
    # Récupérer les paramètres de recherche et filtrage
    query = request.GET.get('q', '')
    status = request.GET.get('status', '')
    client_id = request.GET.get('client', '')
    
    # Base queryset avec select_related pour optimiser les requêtes
    loans = Loan.objects.select_related('client').all()
    
    # Filtrage par recherche (client ou motif)
    if query:
        loans = loans.filter(
            Q(client__nom__icontains=query) |
            Q(client__prenom__icontains=query) |
            Q(client__telephone__icontains=query) |
            Q(motif__icontains=query)
        )
    
    # Filtrage par statut
    if status:
        loans = loans.filter(status=status)
    
    # Filtrage par client
    if client_id:
        loans = loans.filter(client_id=client_id)
    
    # Tri par date de demande (plus récent en premier)
    loans = loans.order_by('-date_demande')
    
    # Pagination (10 prêts par page)
    paginator = Paginator(loans, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Calcul des statistiques en temps réel
    stats = {
        'total': Loan.objects.count(),
        'pending': Loan.objects.filter(status='PENDING').count(),
        'approved': Loan.objects.filter(status='APPROVED').count(),
        'active': Loan.objects.filter(status='ACTIVE').count(),
        'completed': Loan.objects.filter(status='COMPLETED').count(),
        'total_amount': Loan.objects.aggregate(Sum('montant_accorde'))['montant_accorde__sum'] or 0,
    }
    
    context = {
        'page_obj': page_obj,
        'query': query,
        'status': status,
        'client_id': client_id,
        'status_choices': Loan.STATUS_CHOICES,
        'stats': stats,
    }
    
    return render(request, 'loans/loan_list.html', context)


@login_required
def loan_create(request, client_id=None):
    """
    Vue pour la création d'une nouvelle demande de prêt.
    
    Gère:
    - Pré-remplissage du client si client_id fourni
    - Création du prêt avec statut PENDING
    - Validation des données
    """
    # Pré-remplir le client si fourni dans l'URL
    if client_id:
        client = get_object_or_404(Client, pk=client_id)
    else:
        client = None
    
    if request.method == 'POST':
        # Récupération des données du formulaire
        loan_data = {
            'client_id': request.POST.get('client'),
            'montant_demande': request.POST.get('montant_demande'),
            'duree_mois': request.POST.get('duree_mois'),
            'taux_interet': request.POST.get('taux_interet'),
            'motif': request.POST.get('motif'),
        }
        
        try:
            # Récupération du client et création du prêt
            client = Client.objects.get(pk=loan_data['client_id'])
            loan = Loan(
                client=client,
                montant_demande=loan_data['montant_demande'],
                duree_mois=loan_data['duree_mois'],
                taux_interet=loan_data['taux_interet'],
                motif=loan_data['motif'],
                status='PENDING'  # Les nouvelles demandes sont en attente
            )
            loan.full_clean()  # Validation du modèle
            loan.save()
            messages.success(request, f'La demande de prêt pour {client.get_full_name()} a été soumise avec succès.')
            return redirect('loans:loan_detail', pk=loan.pk)
        except (Client.DoesNotExist, ValidationError) as e:
            messages.error(request, f'Erreur lors de la création du prêt: {str(e)}')
    else:
        # Préparation des données initiales pour le formulaire
        initial_data = {}
        if client:
            initial_data['client'] = client.pk
    
    context = {
        'clients': Client.objects.all().order_by('nom', 'prenom'),
        'client': client,
        'title': 'Nouvelle demande de prêt',
    }
    
    return render(request, 'loans/loan_form.html', context)


@login_required
def loan_detail(request, pk):
    """
    Vue pour l'affichage détaillé d'un prêt.
    
    Affiche:
    - Informations complètes du prêt
    - Informations du client associé
    """
    loan = get_object_or_404(Loan.objects.select_related('client'), pk=pk)
    
    context = {
        'loan': loan,
        'client': loan.client,
        'title': f'Détails du prêt #{loan.id}',
    }
    
    return render(request, 'loans/loan_detail.html', context)


@staff_member_required
def loan_update(request, pk):
    """
    Vue pour la modification d'un prêt (réservé au staff).
    
    Permet de modifier:
    - Le montant accordé
    - Le taux d'intérêt
    - Les notes
    """
    loan = get_object_or_404(Loan, pk=pk)
    
    if request.method == 'POST':
        # Mise à jour des champs modifiables
        loan.montant_accorde = request.POST.get('montant_accorde')
        loan.taux_interet = request.POST.get('taux_interet')
        loan.notes = request.POST.get('notes', '')
        
        try:
            loan.full_clean()
            loan.save()
            messages.success(request, f'Le prêt #{loan.id} a été mis à jour avec succès.')
            return redirect('loans:loan_detail', pk=loan.pk)
        except ValidationError as e:
            messages.error(request, f'Erreur lors de la mise à jour: {str(e)}')
    
    context = {
        'loan': loan,
        'title': f'Modifier le prêt #{loan.id}',
    }
    
    return render(request, 'loans/loan_form.html', context)


@staff_member_required
def validate_loan(request, pk, action):
    """
    Vue pour la validation ou le rejet d'une demande de prêt (réservé au staff).
    
    Actions possibles:
    - approve: Approuve le prêt (statut APPROVED)
    - reject: Refuse le prêt (statut REJECTED)
    
    Note: Seuls les prêts en attente (PENDING) peuvent être validés/refusés.
    """
    loan = get_object_or_404(Loan, pk=pk)
    
    if loan.status == 'PENDING':
        if action == 'approve':
            # Approuver le prêt
            loan.status = 'APPROVED'
            loan.montant_accorde = loan.montant_demande  # Par défaut, accorde le montant demandé
            loan.date_validation = timezone.now()
            messages.success(request, f'Le prêt #{loan.id} a été approuvé.')
        elif action == 'reject':
            # Refuser le prêt
            loan.status = 'REJECTED'
            messages.warning(request, f'Le prêt #{loan.id} a été refusé.')
        loan.save()
    else:
        messages.error(request, 'Ce prêt ne peut plus être modifié.')
    
    return redirect('loans:loan_detail', pk=loan.pk)


def add_months(sourcedate, months):
    import calendar
    import datetime
    month = sourcedate.month - 1 + months
    year = sourcedate.year + month // 12
    month = month % 12 + 1
    day = min(sourcedate.day, calendar.monthrange(year, month)[1])
    return datetime.date(year, month, day)


@staff_member_required
def activate_loan(request, pk):
    """
    Vue pour l'activation d'un prêt approuvé (réservé au staff).
    
    Active un prêt approuvé pour commencer le remboursement.
    Le statut passe de APPROVED à ACTIVE et génère les échéances de remboursement.
    """
    loan = get_object_or_404(Loan, pk=pk)
    
    if loan.status == 'APPROVED':
        import datetime
        from decimal import Decimal
        
        loan.status = 'ACTIVE'
        loan.date_debut = timezone.now().date()
        loan.date_fin = add_months(loan.date_debut, loan.duree_mois)
        
        # Calcul des montants totaux
        montant_total = Decimal(loan.montant_accorde or loan.montant_demande)
        interet_total = (montant_total * Decimal(loan.taux_interet) / Decimal('100')).quantize(Decimal('0.01'))
        
        principal_mensuel = (montant_total / Decimal(loan.duree_mois)).quantize(Decimal('0.01'))
        interet_mensuel = (interet_total / Decimal(loan.duree_mois)).quantize(Decimal('0.01'))
        
        loan.mensualite = principal_mensuel + interet_mensuel
        loan.save()
        
        # Génération des échéances (Installments)
        principal_cumule = Decimal('0.00')
        interet_cumule = Decimal('0.00')
        
        installments = []
        for i in range(1, loan.duree_mois + 1):
            due_date = add_months(loan.date_debut, i)
            if i == loan.duree_mois:
                # Ajustement de la dernière échéance pour les arrondis
                p = montant_total - principal_cumule
                int_val = interet_total - interet_cumule
            else:
                p = principal_mensuel
                int_val = interet_mensuel
                principal_cumule += p
                interet_cumule += int_val
            
            installment = Installment(
                loan=loan,
                numero=i,
                due_date=due_date,
                principal=p,
                interests=int_val,
                accumulated_penalties=Decimal('0.00'),
                amount_paid=Decimal('0.00'),
                status='UNPAID'
            )
            installments.append(installment)
            
        Installment.objects.bulk_create(installments)
        messages.success(request, f'Le prêt #{loan.id} est maintenant actif et {loan.duree_mois} échéances ont été générées.')
    else:
        messages.error(request, 'Seuls les prêts approuvés peuvent être activés.')
    
    return redirect('loans:loan_detail', pk=loan.pk)


@staff_member_required
def loan_delete(request, pk):
    """
    Vue pour la suppression d'un prêt (réservé au staff).
    
    Gère:
    - Affichage de la confirmation (GET)
    - Traitement de la suppression (POST)
    """
    loan = get_object_or_404(Loan, pk=pk)
    
    if request.method == 'POST':
        loan_id = loan.id
        client_name = loan.client.get_full_name()
        loan.delete()
        messages.success(request, f'Le prêt #{loan_id} de {client_name} a été supprimé.')
        return redirect('loans:loan_list')
    
    context = {
        'loan': loan,
        'title': f'Supprimer le prêt #{loan.id}',
    }
    
    return render(request, 'loans/loan_confirm_delete.html', context)


@login_required
def client_loans(request, client_id):
    """
    Vue pour afficher tous les prêts d'un client spécifique.
    
    Affiche l'historique complet des prêts d'un client,
    triés par date de demande décroissante.
    """
    client = get_object_or_404(Client, pk=client_id)
    loans = client.loans.all().order_by('-date_demande')
    
    context = {
        'client': client,
        'loans': loans,
        'title': f'Prêts de {client.get_full_name()}',
    }
    
    return render(request, 'loans/client_loans.html', context)


@login_required
def loan_simulation(request):
    """
    Vue pour simuler un plan de remboursement de prêt.
    Permet de renseigner un montant, un taux d'intérêt et une durée.
    Calcule dynamiquement les mensualités et l'échéancier prévisionnel.
    """
    from decimal import Decimal
    import datetime
    from dateutil.relativedelta import relativedelta

    context = {
        'title': 'Simulation de prêt',
        'simulated': False,
    }
    
    if request.method == 'POST':
        try:
            montant_str = request.POST.get('montant', '0')
            taux_str = request.POST.get('taux', '0')
            duree_str = request.POST.get('duree', '0')
            type_pret = request.POST.get('type_pret', 'Personnel')
            
            # Nettoyer et valider
            montant = Decimal(montant_str)
            taux = Decimal(taux_str)
            duree = int(duree_str)
            
            if montant <= 0 or taux < 0 or duree <= 0:
                raise ValueError("Les valeurs de montant, taux et durée doivent être positives.")
                
            # Calculs
            interet_total = (montant * taux / Decimal('100')).quantize(Decimal('0.01'))
            total_rembourser = montant + interet_total
            
            principal_mensuel = (montant / Decimal(duree)).quantize(Decimal('0.01'))
            interet_mensuel = (interet_total / Decimal(duree)).quantize(Decimal('0.01'))
            mensualite = principal_mensuel + interet_mensuel
            
            installments = []
            principal_cumule = Decimal('0.00')
            interet_cumule = Decimal('0.00')
            date_debut = datetime.date.today()
            
            for i in range(1, duree + 1):
                due_date = date_debut + relativedelta(months=i)
                if i == duree:
                    p = montant - principal_cumule
                    int_val = interet_total - interet_cumule
                else:
                    p = principal_mensuel
                    int_val = interet_mensuel
                    principal_cumule += p
                    interet_cumule += int_val
                
                installments.append({
                    'numero': i,
                    'due_date': due_date,
                    'principal': p,
                    'interests': int_val,
                    'total': p + int_val,
                })
                
            context.update({
                'simulated': True,
                'montant': montant,
                'taux': taux,
                'duree': duree,
                'type_pret': type_pret,
                'interet_total': interet_total,
                'total_rembourser': total_rembourser,
                'mensualite': mensualite,
                'installments': installments,
            })
        except Exception as e:
            messages.error(request, f"Erreur lors de la simulation : {str(e)}")
            
    return render(request, 'loans/simuler_pret.html', context)