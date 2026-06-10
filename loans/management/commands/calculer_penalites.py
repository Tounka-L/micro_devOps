from django.core.management.base import BaseCommand
from django.utils import timezone
from loans.models import Installment
from decimal import Decimal

class Command(BaseCommand):
    help = "Applique 100 FCFA de pénalité par jour de retard aux échéances non réglées."

    def handle(self, *args, **options):
        aujourdhui = timezone.now().date()
        echeances_en_retard = Installment.objects.filter(
            due_date__lt=aujourdhui,
            status__in=['UNPAID', 'PARTIAL']
        )

        PENALITE_PAR_JOUR = Decimal('100.00')
        compteur = 0

        for echeance in echeances_en_retard:
            echeance.accumulated_penalties += PENALITE_PAR_JOUR
            echeance.status = 'OVERDUE'
            echeance.save()

            pret = echeance.loan
            if pret.status != 'DEFAULTED':
                pret.status = 'DEFAULTED'
                pret.save()
            
            compteur += 1

        self.stdout.write(self.style.SUCCESS(f"Succès : {compteur} échéances pénalisées."))