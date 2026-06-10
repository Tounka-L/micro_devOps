from decimal import Decimal
import datetime

from dateutil.relativedelta import relativedelta
from django.db import models

from clients.models import Client


class Loan(models.Model):
    STATUS_CHOICES = [
        ('PENDING', 'En attente'),
        ('APPROVED', 'Approuvé'),
        ('REJECTED', 'Refusé'),
        ('ACTIVE', 'Actif'),
        ('COMPLETED', 'Terminé'),
        ('DEFAULTED', 'En défaut'),
    ]

    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='loans')
    montant_demande = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='Montant demandé (FCFA)',
        help_text='Montant du prêt demandé par le client',
    )
    montant_accorde = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name='Montant accordé (FCFA)',
        help_text='Montant réellement accordé après validation',
    )
    duree_mois = models.PositiveIntegerField(
        verbose_name='Durée (mois)',
        help_text='Durée du prêt en mois',
    )
    taux_interet = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name="Taux d'intérêt (%)",
        help_text="Taux d'intérêt annuel appliqué au prêt",
    )
    mensualite = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        blank=True,
        null=True,
        verbose_name='Mensualité (FCFA)',
        help_text='Montant à payer mensuellement',
    )
    motif = models.TextField(
        verbose_name='Motif du prêt',
        help_text='Raison pour laquelle le client demande ce prêt',
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING',
        verbose_name='Statut',
        help_text='État actuel du prêt',
    )
    date_demande = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Date de demande',
        help_text='Date à laquelle la demande a été soumise',
    )
    date_validation = models.DateTimeField(
        blank=True,
        null=True,
        verbose_name='Date de validation',
        help_text='Date à laquelle le prêt a été validé',
    )
    date_debut = models.DateField(
        blank=True,
        null=True,
        verbose_name='Date de début',
        help_text='Date de début du remboursement',
    )
    date_fin = models.DateField(
        blank=True,
        null=True,
        verbose_name='Date de fin',
        help_text='Date de fin prévue du remboursement',
    )
    notes = models.TextField(
        blank=True,
        verbose_name='Notes',
        help_text='Notes additionnelles sur le prêt',
    )

    class Meta:
        verbose_name = 'Prêt'
        verbose_name_plural = 'Prêts'
        ordering = ['-date_demande']

    def __str__(self):
        return f"Prêt N°{self.id} - {self.client.nom} ({self.montant_demande})"


class Installment(models.Model):
    STATUS_CHOICES = [
        ('UNPAID', 'Non payé'),
        ('PARTIAL', 'Partiellement payé'),
        ('PAID', 'Payé'),
        ('OVERDUE', 'En retard'),
    ]

    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='installments')
    numero = models.PositiveIntegerField(
        verbose_name='Numéro',
        help_text="Numéro de l'échéance (1, 2, 3, ...)",
    )
    due_date = models.DateField(
        verbose_name="Date d'échéance",
        help_text='Date limite de paiement',
    )
    principal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='Principal (FCFA)',
        help_text='Partie du capital à rembourser',
    )
    interests = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name='Intérêts (FCFA)',
        help_text='Montant des intérêts pour cette échéance',
    )
    accumulated_penalties = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='Pénalités accumulées (FCFA)',
        help_text='Pénalités de retard accumulées',
    )
    amount_paid = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name='Montant payé (FCFA)',
        help_text='Montant total payé pour cette échéance',
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='UNPAID',
        verbose_name='Statut',
        help_text='État de paiement de l\'échéance',
    )
    date_payment = models.DateField(
        blank=True,
        null=True,
        verbose_name='Date de paiement',
        help_text='Date à laquelle l\'échéance a été payée',
    )
    notes = models.TextField(
        blank=True,
        verbose_name='Notes',
        help_text='Notes additionnelles sur l\'échéance',
    )

    class Meta:
        verbose_name = 'Échéance'
        verbose_name_plural = 'Échéances'
        ordering = ['loan', 'numero']
        unique_together = [('loan', 'numero')]

    def __str__(self):
        return f"Prêt {self.loan.id} - Échéance {self.numero} [{self.get_status_display()}]"
