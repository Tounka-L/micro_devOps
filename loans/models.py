from django.db import models
from django.conf import settings
from clients.models import Client
from decimal import Decimal
import datetime
from dateutil.relativedelta import relativedelta  # Pense à faire : pip install python-dateutil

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
    cree_par = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)

    def __str__(self):
        return f"Prêt N°{self.id} - {self.client.nom} ({self.montant_capital})"

    def save(self, *args, **kwargs):
        # Détection du passage à l'état 'APPROUVE' pour générer l'échéancier
        if self.statut == 'APPROUVE' and not self.echeances.exists():
            self.date_approbation = datetime.datetime.now()
            # Sauvegarde d'abord l'objet Loan pour générer sa clé primaire (ID)
            super().save(*args, **kwargs)
            # Déclenche le calcul financier
            self.generer_tableau_amortissement()
        else:
            super().save(*args, **kwargs)

    def generer_tableau_amortissement(self):
        """
        Génère automatiquement les lignes d'échéances (Installment)
        en utilisant la formule d'amortissement à mensualités constantes.
        """
        C = self.montant_capital
        r = self.taux_interet / Decimal('100')
        n = self.duree_mois
        
        # Formule de la mensualité constante : M = (C * r) / (1 - (1 + r)^-n)
        if r > 0:
            mensualite = (C * r) / (1 - (1 + r) ** (-n))
        else:
            mensualite = C / n

        capital_restant = C
        date_echeance_courante = datetime.date.today()

        for i in range(1, n + 1):
            interet_du = capital_restant * r
            capital_amorti = mensualite - interet_du
            
            # Ajustement technique pour la dernière échéance (évite les reliquats de centimes)
            if i == n:
                capital_amorti = capital_restant
                mensualite = capital_amorti + interet_du

            # Calcul de la date limite (Mois + i)
            date_echeance_courante = date_echeance_courante + relativedelta(months=1)

            Installment.objects.create(
                loan=self,
                numero_echeance=i,
                date_limite=date_echeance_courante,
                capital_attendu=capital_amorti,
                interet_attendu=interet_du,
                montant_total_attendu=mensualite,
                statut='NON_PAYE'
            )
            # Déduction du capital amorti pour le mois suivant
            capital_restant -= capital_amorti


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