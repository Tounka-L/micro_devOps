
from django import forms
from .models import Client


class ClientForm(forms.ModelForm):
    """
    Formulaire ModelForm pour le modèle Client.
    
    Ce formulaire gère la création et la modification des clients avec:
    - Widgets personnalisés pour une meilleure UX
    - Validation des données (téléphone, revenus, fichiers)
    - Contrôle de la taille des fichiers uploadés (max 5MB)
    """
    
    class Meta:
        """Configuration du formulaire."""
        model = Client
        # Champs inclus dans le formulaire
        fields = ['nom', 'prenom', 'telephone', 'adresse', 'secteur_act', 
                  'revenus_estimes', 'carte_identite', 'photo_activite']
        
        # Widgets personnalisés pour le style Bootstrap et la validation HTML
        widgets = {
            'nom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Nom du client',
            }),
            'prenom': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Prénom du client',
            }),
            'telephone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Numéro de téléphone',
                'pattern': r'^\+?[0-9\s\-]+$',  # Regex pour validation HTML
            }),
            'adresse': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Adresse complète du client',
            }),
            'secteur_act': forms.Select(attrs={
                'class': 'form-control',
            }),
            'revenus_estimes': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Revenus estimés en FCFA',
                'step': '0.01',  # Permet les décimales
                'min': '0',  # Valeur minimale
            }),
            'carte_identite': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*,.pdf',  # Types de fichiers acceptés
            }),
            'photo_activite': forms.FileInput(attrs={
                'class': 'form-control',
                'accept': 'image/*',  # Images uniquement
            }),
        }
        
        # Labels personnalisés pour l'affichage
        labels = {
            'nom': 'Nom',
            'prenom': 'Prénom',
            'telephone': 'Téléphone',
            'adresse': 'Adresse',
            'secteur_act': 'Secteur d\'activité',
            'revenus_estimes': 'Revenus estimés (FCFA)',
            'carte_identite': 'Carte d\'identité',
            'photo_activite': 'Photo de l\'activité',
        }
        
        # Textes d'aide pour guider l'utilisateur
        help_texts = {
            'telephone': 'Format: +221 77 123 45 67 ou 771234567',
            'revenus_estimes': 'Entrez le montant des revenus estimés en FCFA',
            'carte_identite': 'Formats acceptés: JPG, PNG, PDF (max 5MB)',
            'photo_activite': 'Formats acceptés: JPG, PNG (max 5MB)',
        }

    def clean_telephone(self):
        """
        Validation personnalisée du numéro de téléphone.
        
        Nettoie le numéro en supprimant les espaces et tirets,
        puis vérifie qu'il ne contient que des chiffres.
        """
        telephone = self.cleaned_data.get('telephone')
        if telephone:
            # Nettoyer le numéro de téléphone (supprimer espaces et tirets)
            telephone = telephone.replace(' ', '').replace('-', '')
            if not telephone.isdigit():
                raise forms.ValidationError('Le numéro de téléphone ne doit contenir que des chiffres.')
        return telephone

    def clean_revenus_estimes(self):
        """
        Validation personnalisée des revenus estimés.
        
        S'assure que les revenus ne sont pas négatifs.
        """
        revenus = self.cleaned_data.get('revenus_estimes')
        if revenus is not None and revenus < 0:
            raise forms.ValidationError('Les revenus estimés ne peuvent pas être négatifs.')
        return revenus

    def clean_carte_identite(self):
        """
        Validation personnalisée du fichier de carte d'identité.
        
        Vérifie que la taille du fichier ne dépasse pas 5MB.
        """
        carte = self.cleaned_data.get('carte_identite')
        if carte:
            # Vérifier la taille du fichier (max 5MB = 5 * 1024 * 1024 octets)
            if carte.size > 5 * 1024 * 1024:
                raise forms.ValidationError('Le fichier ne doit pas dépasser 5MB.')
        return carte

    def clean_photo_activite(self):
        """
        Validation personnalisée de la photo d'activité.
        
        Vérifie que la taille du fichier ne dépasse pas 5MB.
        """
        photo = self.cleaned_data.get('photo_activite')
        if photo:
            # Vérifier la taille du fichier (max 5MB = 5 * 1024 * 1024 octets)
            if photo.size > 5 * 1024 * 1024:
                raise forms.ValidationError('Le fichier ne doit pas dépasser 5MB.')
        return photo