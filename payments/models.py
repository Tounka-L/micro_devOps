"""
Modèle Django pour la gestion des paiements.

Ce module définit le modèle Payment qui représente les paiements
effectués par les clients pour rembourser leurs prêts.
"""

from django.db import models
from django.core.exceptions import ValidationError
from django.utils import timezone
from loans.models import Loan


class Payment(models.Model):
    """
    Modèle représentant un paiement effectué par un client.
    
    Ce modèle enregistre chaque paiement avec:
    - Le montant payé
    - La méthode de paiement
    - La référence de transaction
    - Le statut du paiement
    """
    
    # Choix pour la méthode de paiement
    PAYMENT_METHOD_CHOICES = [
        ('CASH', 'Espèces'),
        ('BANK_TRANSFER', 'Virement bancaire'),
        ('MOBILE_MONEY', 'Mobile Money'),
        ('CHECK', 'Chèque'),
        ('OTHER', 'Autre'),
    ]
    
    # Choix pour le statut du paiement
    STATUS_CHOICES = [
        ('PENDING', 'En attente'),
        ('COMPLETED', 'Complété'),
        ('CANCELLED', 'Annulé'),
        ('REFUNDED', 'Remboursé'),
    ]
    
    # Relation avec le prêt
    loan = models.ForeignKey(
        Loan,
        on_delete=models.CASCADE,
        related_name='payments',
        verbose_name="Prêt",
        help_text="Prêt associé à ce paiement"
    )
    
    # Informations du paiement
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Montant (FCFA)",
        help_text="Montant du paiement"
    )
    date_payment = models.DateField(
        verbose_name="Date de paiement",
        help_text="Date à laquelle le paiement a été effectué"
    )
    payment_method = models.CharField(
        max_length=20,
        choices=PAYMENT_METHOD_CHOICES,
        default='CASH',
        verbose_name="Méthode de paiement",
        help_text="Mode de paiement utilisé"
    )
    reference = models.CharField(
        max_length=100,
        blank=True,
        verbose_name="Référence",
        help_text="Référence du paiement (numéro de transaction, etc.)"
    )
    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default='COMPLETED',
        verbose_name="Statut",
        help_text="État du paiement"
    )
    
    # Notes additionnelles
    notes = models.TextField(
        blank=True,
        verbose_name="Notes",
        help_text="Notes additionnelles sur le paiement"
    )
    
    # Suivi temporel
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création",
        help_text="Date d'enregistrement du paiement"
    )
    updated_at = models.DateTimeField(
        auto_now=True,
        verbose_name="Date de modification",
        help_text="Dernière modification du paiement"
    )
    
    class Meta:
        """Métadonnées du modèle."""
        verbose_name = "Paiement"
        verbose_name_plural = "Paiements"
        ordering = ['-date_payment', '-created_at']
        # Indexes pour optimiser les requêtes fréquentes
        indexes = [
            models.Index(fields=['loan']),
            models.Index(fields=['status']),
            models.Index(fields=['date_payment']),
        ]
    
    def __str__(self):
        """Représentation string du paiement."""
        return f"Paiement #{self.id} - {self.amount} FCFA ({self.loan.client.get_full_name()})"
    
    def clean(self):
        """
        Validation personnalisée au niveau du modèle.
        
        Vérifie:
        - Le montant est positif
        - La date de paiement est fournie
        """
        errors = {}
        
        if self.amount <= 0:
            errors['amount'] = 'Le montant doit être positif.'
        
        if not self.date_payment:
            errors['date_payment'] = 'La date de paiement est requise.'
        
        if errors:
            raise ValidationError(errors)
    
    def save(self, *args, **kwargs):
        """
        Surcharge de save pour validation automatique.
        
        Appelle full_clean() avant de sauvegarder pour s'assurer
        que toutes les validations sont respectées.
        """
        self.full_clean()
        super().save(*args, **kwargs)
    
    def get_payment_method_display(self):
        """Retourne le libellé de la méthode de paiement."""
        return dict(self.PAYMENT_METHOD_CHOICES).get(self.payment_method, self.payment_method)
    
    def get_status_display(self):
        """Retourne le libellé du statut."""
        return dict(self.STATUS_CHOICES).get(self.status, self.status)
