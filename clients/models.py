


from django.db import models
from django.core.exceptions import ValidationError
import re


class Client(models.Model):
    """
    Modèle représentant un client de l'application.
    Ce modèle stocke les informations personnelles du client,
    son secteur d'activité, ses revenus estimés et les pièces
    justificatives requises pour l'octroi de prêt.
    """
    
    # Choix pour le secteur d'activité
    SECTEUR_CHOICES = [
        ('AGRI', 'Agriculture / Élevage'),
        ('COMM', 'Commerce / Vente'),
        ('SERV', 'Services / Artisanat'),
        ('PROD', 'Production / Manufacture'),
        ('AUTR', 'Autre'),
    ]

    # Champs d'information personnelle
    nom = models.CharField(
        max_length=100,
        verbose_name="Nom",
        help_text="Nom de famille du client"
    )
    prenom = models.CharField(
        max_length=100,
        verbose_name="Prénom",
        help_text="Prénom du client"
    )
    telephone = models.CharField(
        max_length=20,
        unique=True,
        verbose_name="Téléphone",
        help_text="Numéro de téléphone unique du client"
    )
    adresse = models.TextField(
        verbose_name="Adresse",
        help_text="Adresse complète du client"
    )
    
    # Champs liés à l'activité professionnelle
    secteur_act = models.CharField(
        max_length=4,
        choices=SECTEUR_CHOICES,
        verbose_name="Secteur d'activité",
        help_text="Secteur d'activité principal du client"
    )
    revenus_estimes = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        verbose_name="Revenus estimés (FCFA)",
        help_text="Estimation des revenus mensuels ou annuels en FCFA"
    )
    
    # Téléversement des pièces justificatives
    carte_identite = models.FileField(
        upload_to='pieces_justificatives/id/',
        verbose_name="Carte d'identité",
        help_text="Copie de la carte d'identité (PDF ou image)",
        blank=True,
        null=True
    )
    photo_activite = models.ImageField(
        upload_to='pieces_justificatives/activite/',
        verbose_name="Photo de l'activité",
        help_text="Photo montrant l'activité du client",
        blank=True,
        null=True
    )
    
    # Champs de suivi temporel
    date_creation = models.DateTimeField(
        auto_now_add=True,
        verbose_name="Date de création",
        help_text="Date d'inscription du client dans le système"
    )
    date_modification = models.DateTimeField(
        auto_now=True,
        verbose_name="Date de modification",
        help_text="Dernière date de modification des informations"
    )

    class Meta:
        """Métadonnées du modèle."""
        verbose_name = "Client"
        verbose_name_plural = "Clients"
        # Tri par date de création décroissante, puis par nom et prénom
        ordering = ['-date_creation', 'nom', 'prenom']
        # Indexes pour optimiser les requêtes fréquentes
        indexes = [
            models.Index(fields=['telephone']),  # Recherche par téléphone
            models.Index(fields=['nom', 'prenom']),  # Recherche par nom
            models.Index(fields=['secteur_act']),  # Filtrage par secteur
            models.Index(fields=['date_creation']),  # Tri chronologique
        ]

    def __str__(self):
        """Représentation string du client."""
        return f"{self.prenom} {self.nom} ({self.telephone})"

    def clean(self):
        """
        Validation personnalisée au niveau du modèle.
        
        Effectue des validations croisées entre champs qui ne peuvent
        pas être faites au niveau des validators individuels.
        """
        errors = {}
        
        # Validation du numéro de téléphone
        if self.telephone:
            # Nettoyer le numéro (supprimer espaces, tirets, plus)
            telephone_nettoye = re.sub(r'[\s\-\+]', '', self.telephone)
            # Vérifier qu'il ne contient que des chiffres et a au moins 8 caractères
            if not telephone_nettoye.isdigit() or len(telephone_nettoye) < 8:
                errors['telephone'] = 'Le numéro de téléphone doit contenir au moins 8 chiffres.'
        
        # Validation des revenus (ne doivent pas être négatifs)
        if self.revenus_estimes is not None and self.revenus_estimes < 0:
            errors['revenus_estimes'] = 'Les revenus estimés ne peuvent pas être négatifs.'
        
        if errors:
            raise ValidationError(errors)

    def get_secteur_display(self):
        """
        Retourne le libellé du secteur d'activité.
        
        Convertit le code du secteur (ex: 'AGRI') en son libellé (ex: 'Agriculture / Élevage').
        """
        return dict(self.SECTEUR_CHOICES).get(self.secteur_act, self.secteur_act)

    def get_full_name(self):
        """Retourne le nom complet du client (prénom + nom)."""
        return f"{self.prenom} {self.nom}"

    def get_telephone_formatte(self):
        """
        Formate le numéro de téléphone pour l'affichage.
        
        Applique le format sénégalais standard: +221 XX XX XX XX XX
        ou le format local: XX XX XX XX XX
        """
        if not self.telephone:
            return ""
        # Nettoyer le numéro
        telephone = re.sub(r'[\s\-\+]', '', self.telephone)
        # Format international (+221)
        if len(telephone) == 12 and telephone.startswith('221'):
            return f"+221 {telephone[3:5]} {telephone[5:7]} {telephone[7:9]} {telephone[9:11]}"
        # Format local (9 chiffres)
        elif len(telephone) == 9:
            return f"{telephone[0:2]} {telephone[2:4]} {telephone[4:6]} {telephone[6:9]}"
        # Retourner tel quel si format non reconnu
        return self.telephone
=======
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

