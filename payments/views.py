"""
Vues Django pour la gestion des paiements.

Ce module définit les vues pour les opérations sur les paiements:
- Liste avec recherche, filtrage et statistiques
- Enregistrement avec répartition automatique sur les échéances
- Création, modification, suppression (staff)
- Affichage détaillé
- Génération de reçus imprimables
"""

from decimal import Decimal

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib import messages
from django.db import transaction
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone

from .models import Payment
from loans.models import Installment, Loan


@login_required
def payment_list(request):
    """
    Vue pour l'affichage de la liste des paiements avec recherche et filtrage.
    
    Fonctionnalités:
    - Recherche par client, référence ou notes
    - Filtrage par statut, prêt et plage de dates
    - Pagination (15 paiements par page)
    - Statistiques en temps réel
    """
    # Récupérer les paramètres de recherche et filtrage
    query = request.GET.get('q', '')
    status = request.GET.get('status', '')
    loan_id = request.GET.get('loan', '')
    date_from = request.GET.get('date_from', '')
    date_to = request.GET.get('date_to', '')
    
    # Base queryset avec select_related pour optimiser les requêtes
    payments = Payment.objects.select_related('loan', 'loan__client').all()
    
    # Filtrage par recherche (client, référence, notes)
    if query:
        payments = payments.filter(
            Q(loan__client__nom__icontains=query) |
            Q(loan__client__prenom__icontains=query) |
            Q(loan__client__telephone__icontains=query) |
            Q(reference__icontains=query) |
            Q(notes__icontains=query)
        )
    
    # Filtrage par statut
    if status:
        payments = payments.filter(status=status)
    
    # Filtrage par prêt
    if loan_id:
        payments = payments.filter(loan_id=loan_id)
    
    # Filtrage par plage de dates
    if date_from:
        payments = payments.filter(date_payment__gte=date_from)
    if date_to:
        payments = payments.filter(date_payment__lte=date_to)
    
    # Tri par date de paiement décroissante
    payments = payments.order_by('-date_payment', '-created_at')
    
    # Pagination (15 paiements par page)
    paginator = Paginator(payments, 15)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Calcul des statistiques en temps réel
    stats = {
        'total': Payment.objects.count(),
        'completed': Payment.objects.filter(status='COMPLETED').count(),
        'pending': Payment.objects.filter(status='PENDING').count(),
        'total_amount': Payment.objects.aggregate(Sum('amount'))['amount__sum'] or 0,
    }
    
    context = {
        'page_obj': page_obj,
        'query': query,
        'status': status,
        'loan_id': loan_id,
        'date_from': date_from,
        'date_to': date_to,
        'status_choices': Payment.STATUS_CHOICES,
        'stats': stats,
    }
    
    return render(request, 'payments/payment_list.html', context)


@login_required
def payment_detail(request, pk):
    """
    Vue pour l'affichage détaillé d'un paiement.
    
    Affiche:
    - Informations complètes du paiement
    - Informations du prêt et du client associés
    """
    payment = get_object_or_404(
        Payment.objects.select_related('loan', 'loan__client'),
        pk=pk
    )
    
    context = {
        'payment': payment,
        'pret': payment.loan,
        'client': payment.loan.client,
        'title': f'Détails du paiement #{payment.id}',
    }
    
    return render(request, 'payments/payment_detail.html', context)


@login_required
@transaction.atomic
def record_payment(request, loan_id):
    """
    Vue pour l'enregistrement d'un paiement avec répartition automatique.
    
    Cette vue:
    - Enregistre le paiement global
    - Répartit automatiquement le montant sur les échéances (du plus ancien au plus récent)
    - Met à jour le statut des échéances
    - Met à jour le statut du prêt à COMPLETED si tout est payé
    
    Important: Utilise @transaction.atomic pour garantir l'intégrité financière.
    Si une erreur survient, toutes les modifications sont annulées.
    """
    loan = get_object_or_404(Loan.objects.select_related('client'), pk=loan_id)
    
    if request.method != 'POST':
        return redirect('loans:loan_detail', pk=loan.pk)
    
    # Récupération des données du formulaire
    amount_paid = Decimal(request.POST.get('amount', '0'))
    date_payment = request.POST.get('date_payment')
    payment_method = request.POST.get('payment_method', 'CASH')
    reference = request.POST.get('reference', '')
    notes = request.POST.get('notes', '')
    
    # Validation des données
    if amount_paid <= 0:
        messages.error(request, 'Le montant doit être positif.')
        return redirect('loans:loan_detail', pk=loan.pk)
    
    if not date_payment:
        messages.error(request, 'La date de paiement est requise.')
        return redirect('loans:loan_detail', pk=loan.pk)
    
    try:
        # Enregistrer le paiement global
        payment = Payment.objects.create(
            loan=loan,
            amount=amount_paid,
            date_payment=date_payment,
            payment_method=payment_method,
            reference=reference,
            notes=notes,
            status='COMPLETED'
        )
        
        # Trouver toutes les échéances non soldées, triées par date limite (plus ancien d'abord)
        active_installments = Installment.objects.filter(
            loan=loan,
            status__in=['UNPAID', 'PARTIAL', 'OVERDUE']
        ).order_by('due_date')
        
        remaining_money = amount_paid
        updated_installments = []
        
        # Répartition du paiement sur les échéances
        for inst in active_installments:
            if remaining_money <= 0:
                break
            
            # Calcul du montant restant dû pour cette échéance
            total_due_for_inst = (
                inst.principal + inst.interests + inst.accumulated_penalties - inst.amount_paid
            )
            
            if remaining_money >= total_due_for_inst:
                # Paiement complet de l'échéance
                inst.amount_paid += total_due_for_inst
                inst.status = 'PAID'
                inst.date_payment = timezone.now().date()
                remaining_money -= total_due_for_inst
            else:
                # Paiement partiel de l'échéance
                inst.amount_paid += remaining_money
                inst.status = 'PARTIAL'
                remaining_money = Decimal('0.00')
            
            updated_installments.append(inst)
        
        # Sauvegarder toutes les échéances mises à jour
        for inst in updated_installments:
            inst.save()
        
        # Vérifier si le prêt est complètement payé
        all_paid = all(
            inst.status == 'PAID' 
            for inst in loan.installments.all()
        )
        if all_paid and loan.status == 'ACTIVE':
            loan.status = 'COMPLETED'
            loan.save()
        
        messages.success(
            request,
            f'Paiement de {amount_paid} FCFA enregistré avec succès. '
            f'{len(updated_installments)} échéance(s) mise(s) à jour.'
        )
        
    except Exception as e:
        messages.error(request, f'Erreur lors de l\'enregistrement du paiement: {str(e)}')
    
    return redirect('loans:loan_detail', pk=loan.pk)


@staff_member_required
def payment_create(request, loan_id=None):
    """
    Vue pour la création manuelle d'un paiement (réservé au staff).
    
    Permet de créer un paiement sans répartition automatique sur les échéances.
    Utile pour les corrections manuelles ou les paiements spéciaux.
    """
    if loan_id:
        loan = get_object_or_404(Loan.objects.select_related('client'), pk=loan_id)
    else:
        loan = None
    
    if request.method == 'POST':
        try:
            payment = Payment(
                loan_id=request.POST.get('loan'),
                amount=Decimal(request.POST.get('amount', '0')),
                date_payment=request.POST.get('date_payment'),
                payment_method=request.POST.get('payment_method', 'CASH'),
                reference=request.POST.get('reference', ''),
                notes=request.POST.get('notes', ''),
                status=request.POST.get('status', 'COMPLETED')
            )
            payment.full_clean()
            payment.save()
            messages.success(request, f'Le paiement #{payment.id} a été créé avec succès.')
            return redirect('payments:payment_detail', pk=payment.pk)
        except ValidationError as e:
            messages.error(request, f'Erreur lors de la création: {str(e)}')
    
    context = {
        'loans': Loan.objects.select_related('client').filter(status='ACTIVE').order_by('-date_debut'),
        'pret': loan,
        'payment_method_choices': Payment.PAYMENT_METHOD_CHOICES,
        'status_choices': Payment.STATUS_CHOICES,
        'title': 'Nouveau paiement',
    }
    
    return render(request, 'payments/payment_form.html', context)


@staff_member_required
def payment_update(request, pk):
    """
    Vue pour la modification d'un paiement (réservé au staff).
    
    Permet de modifier les informations d'un paiement existant.
    Note: Cette vue ne modifie pas automatiquement les échéances.
    """
    payment = get_object_or_404(Payment.objects.select_related('loan'), pk=pk)
    
    if request.method == 'POST':
        try:
            payment.amount = Decimal(request.POST.get('amount', payment.amount))
            payment.date_payment = request.POST.get('date_payment', payment.date_payment)
            payment.payment_method = request.POST.get('payment_method', payment.payment_method)
            payment.reference = request.POST.get('reference', payment.reference)
            payment.notes = request.POST.get('notes', payment.notes)
            payment.status = request.POST.get('status', payment.status)
            
            payment.full_clean()
            payment.save()
            messages.success(request, f'Le paiement #{payment.id} a été mis à jour.')
            return redirect('payments:payment_detail', pk=payment.pk)
        except ValidationError as e:
            messages.error(request, f'Erreur lors de la mise à jour: {str(e)}')
    
    context = {
        'payment': payment,
        'payment_method_choices': Payment.PAYMENT_METHOD_CHOICES,
        'status_choices': Payment.STATUS_CHOICES,
        'title': f'Modifier le paiement #{payment.id}',
    }
    
    return render(request, 'payments/payment_form.html', context)


@staff_member_required
def payment_delete(request, pk):
    """
    Vue pour la suppression d'un paiement (réservé au staff).
    
    Gère:
    - Affichage de la confirmation (GET)
    - Traitement de la suppression (POST)
    """
    payment = get_object_or_404(Payment.objects.select_related('loan'), pk=pk)
    
    if request.method == 'POST':
        payment_id = payment.id
        loan_id = payment.loan.pk
        payment.delete()
        messages.success(request, f'Le paiement #{payment_id} a été supprimé.')
        return redirect('loans:loan_detail', pk=loan_id)
    
    context = {
        'payment': payment,
        'title': f'Supprimer le paiement #{payment.id}',
    }
    
    return render(request, 'payments/payment_confirm_delete.html', context)


@login_required
def loan_payments(request, loan_id):
    """
    Vue pour afficher tous les paiements d'un prêt spécifique.
    
    Affiche l'historique complet des paiements d'un prêt
    avec le montant total payé.
    """
    loan = get_object_or_404(Loan.objects.select_related('client'), pk=loan_id)
    payments = loan.payments.all().order_by('-date_payment', '-created_at')
    
    # Calcul du montant total payé pour ce prêt
    total_paid = payments.aggregate(Sum('amount'))['amount__sum'] or 0
    
    context = {
        'pret': loan,
        'client': loan.client,
        'payments': payments,
        'total_paid': total_paid,
        'title': f'Paiements du prêt #{loan.id}',
    }
    
    return render(request, 'payments/loan_payments.html', context)


@login_required
def payment_receipt(request, pk):
    """
    Vue pour l'affichage du reçu de paiement optimisé pour l'impression.
    
    Affiche:
    - Informations complètes du paiement
    - Informations du client et du prêt
    - Mise en forme pour impression physique ou PDF
    """
    payment = get_object_or_404(
        Payment.objects.select_related('loan', 'loan__client'),
        pk=pk
    )

    # Récupérer les échéances imputées par ce paiement (approximation)
    installments = payment.loan.installments.filter(
        date_payment=payment.date_payment
    ).order_by('numero')

    context = {
        'payment': payment,
        'pret': payment.loan,
        'client': payment.loan.client,
        'installments': installments,
        'title': f'Reçu de paiement #{payment.id}',
    }

    return render(request, 'payments/payment_receipt.html', context)
