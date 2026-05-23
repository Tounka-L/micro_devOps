"""
Modèles Django pour la gestion des prêts et échéances.

Ce module définit:
- Loan: Modèle représentant un prêt accordé à un client
- Installment: Modèle représentant une échéance de remboursement
"""

from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from clients.models import Client


class Loan(models.Model):
    """
    Modèle représentant un prêt accordé à un client.
    
    Ce modèle gère le cycle de vie complet d'un prêt:
    - Demande (PENDING)
    - Validation (APPROVED)
    - Activation (ACTIVE)
    - Remboursement (COMPLETED)
    - Défaut de paiement (DEFAULTED)
    """
    
    # Choix pour le statut du prêt
    STATUS_CHOICES = [
        ('PENDING', 'En attente'),
        ('APPROVED', 'Approuvé'),
        ('REJECTED', 'Refusé'),
        ('ACTIVE', 'Actif'),
        ('COMPLETED', 'Terminé'),
        ('DEFAULTED', 'En défaut'),
    ]
    
    # Relation avec le client
    client = models.ForeignKey(
        Client,
        on_delete=models.CASCADE,
        related_name='loans',
        verbose_name="Client",
        help_text="Client associé au prêt"
    )
    
    # Informations financières du prêt
    montant_demande = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Montant demandé (FCFA)",
        help_text="Montant du prêt demandé par le client"
    )
    montant_accorde = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Montant accordé (FCFA)",
        help_text="Montant réellement accordé après validation"
    )
    duree_mois = models.PositiveIntegerField(
        verbose_name="Durée (mois)",
        help_text="Durée du prêt en mois"
    )
    taux_interet = models.DecimalField(
        max_digits=5,
        decimal_places=2,
        verbose_name="Taux d'intérêt (%)",
        help_text="Taux d'intérêt annuel appliqué au prêt"
    )
    mensualite = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        null=True,
        blank=True,
        verbose_name="Mensualité (FCFA)",
        help_text="Montant à payer mensuellement"
    )
    
    # Informations contextuelles
    motif = models.TextField(
        verbose_name="Motif du prêt",
        help_text="Raison pour laquelle le client demande ce prêt"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='PENDING',
        verbose_name="Statut",
        help_text="État actuel du prêt"
    )
    
    # Dates importantes
    date_demande = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de demande",
        help_text="Date à laquelle la demande a été soumise"
    )
    date_validation = models.DateTimeField(
        null=True,
        blank=True,
        verbose_name="Date de validation",
        help_text="Date à laquelle le prêt a été validé"
    )
    date_debut = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de début",
        help_text="Date de début du remboursement"
    )
    date_fin = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de fin",
        help_text="Date de fin prévue du remboursement"
    )
    
    # Notes additionnelles
    notes = models.TextField(
        blank=True,
        verbose_name="Notes",
        help_text="Notes additionnelles sur le prêt"
    )
    
    class Meta:
        """Métadonnées du modèle."""
        verbose_name = "Prêt"
        verbose_name_plural = "Prêts"
        ordering = ['-date_demande']
        # Indexes pour optimiser les requêtes fréquentes
        indexes = [
            models.Index(fields=['client']),
            models.Index(fields=['status']),
            models.Index(fields=['date_demande']),
            models.Index(fields=['date_debut']),
        ]
    
    def __str__(self):
        """Représentation string du prêt."""
        return f"Prêt #{self.id} - {self.client.get_full_name()} ({self.montant_demande} FCFA)"
    
    def clean(self):
        """
        Validation personnalisée au niveau du modèle.
        
        Vérifie:
        - Le montant demandé est positif
        - La durée est positive
        - Le taux d'intérêt n'est pas négatif
        - Le montant accordé ne dépasse pas le montant demandé
        """
        errors = {}
        
        if self.montant_demande <= 0:
            errors['montant_demande'] = 'Le montant demandé doit être positif.'
        
        if self.duree_mois <= 0:
            errors['duree_mois'] = 'La durée doit être positive.'
        
        if self.taux_interet < 0:
            errors['taux_interet'] = 'Le taux d\'intérêt ne peut pas être négatif.'
        
        if self.montant_accorde and self.montant_accorde > self.montant_demande:
            errors['montant_accorde'] = 'Le montant accordé ne peut pas dépasser le montant demandé.'
        
        if errors:
            raise ValidationError(errors)
    
    def calculer_mensualite(self):
        """
        Calcule la mensualité du prêt avec intérêt simple.
        
        Formule utilisée:
        Mensualité = (Montant * (1 + taux_mensuel * durée)) / durée
        où taux_mensuel = taux_annuel / 12
        """
        if not self.montant_accorde or not self.taux_interet or not self.duree_mois:
            return None
        
        # Conversion en float pour les calculs
        montant = float(self.montant_accorde)
        taux_annuel = float(self.taux_interet) / 100
        taux_mensuel = taux_annuel / 12
        duree = int(self.duree_mois)
        
        # Calcul de la mensualité avec intérêt simple
        mensualite = (montant * (1 + taux_mensuel * duree)) / duree
        return round(mensualite, 2)
    
    def save(self, *args, **kwargs):
        """
        Surcharge de save pour calculer automatiquement la mensualité
        et définir les dates importantes.
        """
        # Calcul automatique de la mensualité si les données sont disponibles
        if self.montant_accorde and self.taux_interet and self.duree_mois:
            self.mensualite = self.calculer_mensualite()
        
        # Définir la date de validation lors de l'approbation
        if self.status == 'APPROVED' and not self.date_validation:
            self.date_validation = timezone.now()
        
        # Définir les dates de début et fin lors de l'activation
        if self.status == 'ACTIVE' and not self.date_debut:
            self.date_debut = timezone.now().date()
            if self.duree_mois:
                from datetime import timedelta
                # Estimation: 30 jours par mois
                self.date_fin = self.date_debut + timedelta(days=self.duree_mois * 30)
        
        super().save(*args, **kwargs)
    
    def get_status_display(self):
        """Retourne le libellé du statut."""
        return dict(self.STATUS_CHOICES).get(self.status, self.status)
    
    def get_total_interet(self):
        """
        Calcule le total des intérêts à payer.
        
        Total intérêts = (Mensualité * Durée) - Montant accordé
        """
        if not self.mensualite or not self.duree_mois:
            return 0
        total_paye = self.mensualite * self.duree_mois
        if self.montant_accorde:
            return total_paye - float(self.montant_accorde)
        return 0


class Installment(models.Model):
    """
    Modèle représentant une échéance de remboursement.
    
    Chaque prêt est divisé en plusieurs échéances mensuelles
    qui doivent être payées par le client.
    """
    
    # Choix pour le statut de l'échéance
    STATUS_CHOICES = [
        ('UNPAID', 'Non payé'),
        ('PARTIAL', 'Partiellement payé'),
        ('PAID', 'Payé'),
        ('OVERDUE', 'En retard'),
    ]
    
    # Relation avec le prêt
    loan = models.ForeignKey(
        Loan,
        on_delete=models.CASCADE,
        related_name='installments',
        verbose_name="Prêt",
        help_text="Prêt associé à cette échéance"
    )
    
    # Informations de l'échéance
    numero = models.PositiveIntegerField(
        verbose_name="Numéro",
        help_text="Numéro de l'échéance (1, 2, 3, ...)"
    )
    due_date = models.DateField(
        verbose_name="Date d'échéance",
        help_text="Date limite de paiement"
    )
    
    # Composantes du montant à payer
    principal = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Principal (FCFA)",
        help_text="Partie du capital à rembourser"
    )
    interests = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Intérêts (FCFA)",
        help_text="Montant des intérêts pour cette échéance"
    )
    accumulated_penalties = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name="Pénalités accumulées (FCFA)",
        help_text="Pénalités de retard accumulées"
    )
    
    # Suivi des paiements
    amount_paid = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=0,
        verbose_name="Montant payé (FCFA)",
        help_text="Montant total payé pour cette échéance"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='UNPAID',
        verbose_name="Statut",
        help_text="État de paiement de l'échéance"
    )
    date_payment = models.DateField(
        null=True,
        blank=True,
        verbose_name="Date de paiement",
        help_text="Date à laquelle l'échéance a été payée"
    )
    
    # Notes
    notes = models.TextField(
        blank=True,
        verbose_name="Notes",
        help_text="Notes additionnelles sur l'échéance"
    )
    
    class Meta:
        """Métadonnées du modèle."""
        verbose_name = "Échéance"
        verbose_name_plural = "Échéances"
        ordering = ['loan', 'numero']
        # Unicité: un numéro d'échéance est unique par prêt
        unique_together = ['loan', 'numero']
        # Indexes pour optimiser les requêtes
        indexes = [
            models.Index(fields=['loan']),
            models.Index(fields=['status']),
            models.Index(fields=['due_date']),
        ]
    
    def __str__(self):
        """Représentation string de l'échéance."""
        return f"Échéance #{self.numero} - Prêt #{self.loan.id} ({self.due_date})"
    
    @property
    def total_due(self):
        """
        Montant total dû pour cette échéance.
        
        Total dû = Principal + Intérêts + Pénalités
        """
        return self.principal + self.interests + self.accumulated_penalties
    
    @property
    def remaining_amount(self):
        """
        Montant restant à payer.
        
        Reste = Total dû - Montant déjà payé
        """
        return self.total_due - self.amount_paid
    
    def update_status(self):
        """
        Met à jour le statut en fonction du montant payé et de la date.
        
        Logique:
        - Si montant payé >= total dû: PAID
        - Si montant payé > 0: PARTIAL
        - Sinon: UNPAID
        - Si non payé et date dépassée: OVERDUE
        """
        if self.amount_paid >= self.total_due:
            self.status = 'PAID'
        elif self.amount_paid > 0:
            self.status = 'PARTIAL'
        else:
            self.status = 'UNPAID'
        
        # Vérifier si l'échéance est en retard
        if self.status != 'PAID' and self.due_date < timezone.now().date():
            self.status = 'OVERDUE'
    
    def save(self, *args, **kwargs):
        """
        Surcharge de save pour mettre à jour le statut automatiquement.
        """
        self.update_status()
        super().save(*args, **kwargs)
