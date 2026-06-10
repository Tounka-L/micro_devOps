from django.db import models
from django.conf import settings
from clients.models import Client

class Loan(models.Model):
    STATUT_CHOICES = [
        ('EN_ATTENTE', 'En attente de validation'),
        ('APPROUVE', 'Approuvé / Actif'),
        ('REFUSE', 'Refusé'),
        ('SOLDE', 'Soldé'),
        ('EN_RETARD', 'En retard / Souffrance'),
    ]

    client = models.ForeignKey(Client, on_delete=models.CASCADE, related_name='prets')
    montant_capital = models.DecimalField(max_digits=12, decimal_places=2)
    taux_interet = models.DecimalField(max_digits=5, decimal_places=2, help_text="Taux en % (ex: 5.00)")
    duree_mois = models.IntegerField(help_text="Durée du remboursement en mois")
    statut = models.CharField(max_length=15, choices=STATUT_CHOICES, default='EN_ATTENTE')
    
    date_demande = models.DateTimeField(auto_now_add=True)
    date_approbation = models.DateTimeField(blank=True, null=True)
    
    # settings.AUTH_USER_MODEL fait référence à notre CustomUser sécurisé
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"Prêt N°{self.id} - {self.client.nom} ({self.montant_capital})"


class Installment(models.Model):
    STATUT_INSTALLMENT_CHOICES = [
        ('NON_PAYE', 'Non payé'),
        ('PARTIELLEMENT_PAYE', 'Partiellement payé'),
        ('PAYE', 'Payé'),
    ]

    loan = models.ForeignKey(Loan, on_delete=models.CASCADE, related_name='echeances')
    numero_echeance = models.IntegerField()
    date_limite = models.DateField()
    
    capital_attendu = models.DecimalField(max_digits=12, decimal_places=2)
    interet_attendu = models.DecimalField(max_digits=12, decimal_places=2)
    montant_total_attendu = models.DecimalField(max_digits=12, decimal_places=2)
    
    montant_paye = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    montant_penalite = models.DecimalField(max_digits=12, decimal_places=2, default=0.00)
    statut = models.CharField(max_length=20, choices=STATUT_INSTALLMENT_CHOICES, default='NON_PAYE')

    def __str__(self):
        return f"Prêt {self.loan.id} - Échéance {self.numero_echeance} [{self.get_statut_display()}]"
    