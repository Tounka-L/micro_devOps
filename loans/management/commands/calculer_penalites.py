from django.core.management.base import BaseCommand
from django.utils import timezone
from loans.models import Installment
from decimal import Decimal

class Command(BaseCommand):
    help = "Applique 100 FCFA de pénalité par jour de retard aux échéances non réglées."

    def handle(self, *args, **options):
        aujourdhui = timezone.now().date()
        echeances_en_retard = Installment.objects.filter(
            date_limite__lt=aujourdhui,
            statut__in=['NON_PAYE', 'PARTIELLEMENT_PAYE']
        )

        PENALITE_PAR_JOUR = Decimal('100.00')
        compteur = 0

        for echeance in echeances_en_retard:
            echeance.montant_penalite += PENALITE_PAR_JOUR
            echeance.save()

            pret = echeance.loan
            if pret.statut != 'EN_RETARD':
                pret.statut = 'EN_RETARD'
                pret.save()
            
            compteur += 1

        self.stdout.write(self.style.SUCCESS(f"Succès : {compteur} échéances pénalisées."))