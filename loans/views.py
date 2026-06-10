"""
Vues Django pour la gestion des prêts.

Ce module définit les vues pour les opérations CRUD sur les prêts:
- Liste avec recherche, filtrage et statistiques
- Création de demandes de prêt
- Validation, activation et modification (staff)
- Suppression (staff)
- Affichage détaillé avec tableau d'amortissement
"""

from decimal import Decimal
from datetime import date, timedelta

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


def _generer_echeancier(loan):
    """
    Génère les échéances (Installment) pour un prêt activé.
    Supprime les anciennes échéances et recrée depuis zéro.
    Utilise Decimal pour la précision financière.
    """
    # Supprimer les éventuelles anciennes échéances
    loan.installments.all().delete()

    montant = Decimal(str(loan.montant_accorde))
    taux_annuel = Decimal(str(loan.taux_interet)) / Decimal('100')
    taux_mensuel = taux_annuel / Decimal('12')
    duree = int(loan.duree_mois)
    date_debut = loan.date_debut

    # Calcul de la mensualité (intérêt simple : montant réparti + intérêts fixes)
    interet_total = montant * taux_mensuel * duree
    principal_mensuel = (montant / duree).quantize(Decimal('0.01'))
    interet_mensuel = (interet_total / duree).quantize(Decimal('0.01'))

    installments = []
    for i in range(1, duree + 1):
        # Date d'échéance : date_debut + i mois (approximation 30 jours)
        due_date = date_debut + timedelta(days=30 * i)

        # Dernier versement : absorber les arrondis
        if i == duree:
            principal_i = montant - principal_mensuel * (duree - 1)
        else:
            principal_i = principal_mensuel

        installments.append(Installment(
            loan=loan,
            numero=i,
            due_date=due_date,
            principal=principal_i,
            interests=interet_mensuel,
            accumulated_penalties=Decimal('0.00'),
            amount_paid=Decimal('0.00'),
            status='UNPAID',
        ))

    Installment.objects.bulk_create(installments)


@login_required
def loan_list(request):
    """
    Vue pour l'affichage de la liste des prêts avec recherche et filtrage.
    """
    query = request.GET.get('q', '')
    status = request.GET.get('status', '')
    client_id = request.GET.get('client', '')

    loans = Loan.objects.select_related('client').all()

    if query:
        loans = loans.filter(
            Q(client__nom__icontains=query) |
            Q(client__prenom__icontains=query) |
            Q(client__telephone__icontains=query) |
            Q(motif__icontains=query)
        )

    if status:
        loans = loans.filter(status=status)

    if client_id:
        loans = loans.filter(client_id=client_id)

    loans = loans.order_by('-date_demande')

    paginator = Paginator(loans, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)

    stats = {
        'total': Loan.objects.count(),
        'pending': Loan.objects.filter(status='PENDING').count(),
        'approved': Loan.objects.filter(status='APPROVED').count(),
        'active': Loan.objects.filter(status='ACTIVE').count(),
        'completed': Loan.objects.filter(status='COMPLETED').count(),
        'rejected': Loan.objects.filter(status='REJECTED').count(),
        'total_amount': Loan.objects.filter(
            status__in=['ACTIVE', 'COMPLETED']
        ).aggregate(Sum('montant_accorde'))['montant_accorde__sum'] or 0,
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
    """
    if client_id:
        client = get_object_or_404(Client, pk=client_id)
    else:
        client = None

    if request.method == 'POST':
        loan_data = {
            'client_id': request.POST.get('client'),
            'montant_demande': request.POST.get('montant_demande'),
            'duree_mois': request.POST.get('duree_mois'),
            'taux_interet': request.POST.get('taux_interet'),
            'motif': request.POST.get('motif'),
        }

        try:
            client_obj = Client.objects.get(pk=loan_data['client_id'])
            loan = Loan(
                client=client_obj,
                montant_demande=Decimal(loan_data['montant_demande']),
                duree_mois=int(loan_data['duree_mois']),
                taux_interet=Decimal(loan_data['taux_interet']),
                motif=loan_data['motif'],
                status='PENDING',
            )
            loan.full_clean()
            loan.save()
            messages.success(
                request,
                f'La demande de prêt pour {client_obj.get_full_name()} a été soumise avec succès.'
            )
            return redirect('loans:loan_detail', pk=loan.pk)
        except Client.DoesNotExist:
            messages.error(request, 'Client introuvable.')
        except (ValidationError, Exception) as e:
            messages.error(request, f'Erreur lors de la création du prêt : {str(e)}')

    context = {
        'clients': Client.objects.all().order_by('nom', 'prenom'),
        'client': client,
        'title': 'Nouvelle demande de prêt',
    }

    return render(request, 'loans/loan_form.html', context)


@login_required
def loan_detail(request, pk):
    """
    Vue pour l'affichage détaillé d'un prêt avec tableau d'amortissement.
    """
    loan = get_object_or_404(Loan.objects.select_related('client'), pk=pk)
    installments = loan.installments.all().order_by('numero')
    payments = loan.payments.all().order_by('-date_payment')

    # Mise à jour des pénalités de retard
    today = timezone.now().date()
    taux_penalite_jour = Decimal('0.001')  # 0.1% par jour par défaut
    for inst in installments:
        if inst.status in ('UNPAID', 'PARTIAL', 'OVERDUE') and inst.due_date < today:
            jours_retard = (today - inst.due_date).days
            base = inst.principal + inst.interests - inst.amount_paid
            if base > 0:
                inst.accumulated_penalties = (base * taux_penalite_jour * jours_retard).quantize(Decimal('0.01'))
                Installment.objects.filter(pk=inst.pk).update(
                    accumulated_penalties=inst.accumulated_penalties,
                    status='OVERDUE'
                )

    # Recalcul après mise à jour
    installments = loan.installments.all().order_by('numero')
    total_du = sum(i.total_due for i in installments)
    total_paye = sum(i.amount_paid for i in installments)
    total_penalites = sum(i.accumulated_penalties for i in installments)

    context = {
        'pret': loan,
        'client': loan.client,
        'installments': installments,
        'payments': payments,
        'total_du': total_du,
        'total_paye': total_paye,
        'total_penalites': total_penalites,
        'reste_a_payer': total_du - total_paye,
        'title': f'Prêt #{loan.id}',
    }

    return render(request, 'loans/loan_detail.html', context)


@staff_member_required
def loan_update(request, pk):
    """
    Vue pour la modification d'un prêt (réservé au staff).
    """
    loan = get_object_or_404(Loan, pk=pk)

    if request.method == 'POST':
        loan.montant_accorde = request.POST.get('montant_accorde')
        loan.taux_interet = request.POST.get('taux_interet')
        loan.notes = request.POST.get('notes', '')

        try:
            loan.full_clean()
            loan.save()
            messages.success(request, f'Le prêt #{loan.id} a été mis à jour avec succès.')
            return redirect('loans:loan_detail', pk=loan.pk)
        except ValidationError as e:
            messages.error(request, f'Erreur lors de la mise à jour : {str(e)}')

    context = {
        'pret': loan,
        'title': f'Modifier le prêt #{loan.id}',
    }

    return render(request, 'loans/loan_form.html', context)


@staff_member_required
def validate_loan(request, pk, action):
    """
    Vue pour la validation ou le rejet d'une demande de prêt.
    """
    loan = get_object_or_404(Loan, pk=pk)

    if loan.status == 'PENDING':
        if action == 'approve':
            loan.status = 'APPROVED'
            loan.montant_accorde = loan.montant_demande
            loan.date_validation = timezone.now()
            loan.save()
            messages.success(request, f'Le prêt #{loan.id} a été approuvé.')
        elif action == 'reject':
            loan.status = 'REJECTED'
            loan.save()
            messages.warning(request, f'Le prêt #{loan.id} a été refusé.')
        else:
            messages.error(request, 'Action inconnue.')
    else:
        messages.error(request, 'Ce prêt ne peut plus être modifié.')

    return redirect('loans:loan_detail', pk=loan.pk)


@staff_member_required
def activate_loan(request, pk):
    """
    Vue pour l'activation d'un prêt approuvé.
    Génère automatiquement le tableau d'amortissement.
    """
    loan = get_object_or_404(Loan, pk=pk)

    if loan.status == 'APPROVED':
        loan.status = 'ACTIVE'
        loan.date_debut = timezone.now().date()
        loan.date_fin = loan.date_debut + timedelta(days=loan.duree_mois * 30)
        loan.save()
        # Génération du tableau d'amortissement
        _generer_echeancier(loan)
        messages.success(
            request,
            f'Le prêt #{loan.id} est maintenant actif. '
            f'{loan.duree_mois} échéance(s) générée(s).'
        )
    else:
        messages.error(request, 'Seuls les prêts approuvés peuvent être activés.')

    return redirect('loans:loan_detail', pk=loan.pk)


@staff_member_required
def loan_delete(request, pk):
    """
    Vue pour la suppression d'un prêt (réservé au staff).
    """
    loan = get_object_or_404(Loan, pk=pk)

    if request.method == 'POST':
        loan_id = loan.id
        client_name = loan.client.get_full_name()
        loan.delete()
        messages.success(request, f'Le prêt #{loan_id} de {client_name} a été supprimé.')
        return redirect('loans:loan_list')

    context = {
        'pret': loan,
        'title': f'Supprimer le prêt #{loan.id}',
    }

    return render(request, 'loans/loan_confirm_delete.html', context)


@login_required
def client_loans(request, client_id):
    """
    Vue pour afficher tous les prêts d'un client spécifique.
    """
    client = get_object_or_404(Client, pk=client_id)
    loans = client.loans.all().order_by('-date_demande')

    context = {
        'client': client,
        'loans': loans,
        'title': f'Prêts de {client.get_full_name()}',
    }

    return render(request, 'loans/client_loans.html', context)