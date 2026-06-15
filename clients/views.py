"""
Vues Django pour la gestion des clients.

Ce module définit les vues pour les opérations CRUD sur les clients:
- Liste avec recherche et pagination
- Création, modification, suppression
- Affichage détaillé avec historique des prêts
"""

from django.shortcuts import render, get_object_or_404, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from .models import Client
from .forms import ClientForm
from loans.models import Loan
from payments.models import Payment
from loans.models import Installment

@login_required
def client_list(request):
    """
    Vue pour l'affichage de la liste des clients avec recherche et pagination.
    
    Fonctionnalités:
    - Recherche par nom, prénom ou téléphone
    - Filtrage par secteur d'activité
    - Pagination (10 clients par page)
    - Tri par date de création décroissante
    """
    # Récupérer les paramètres de recherche et filtrage
    query = request.GET.get('q', '')
    secteur = request.GET.get('secteur', '')
    
    # Base queryset
    clients = Client.objects.all()
    
    # Filtrage par recherche (nom, prénom, téléphone)
    if query:
        clients = clients.filter(
            Q(nom__icontains=query) | 
            Q(prenom__icontains=query) | 
            Q(telephone__icontains=query)
        )
    
    # Filtrage par secteur d'activité
    if secteur:
        clients = clients.filter(secteur_act=secteur)
    
    # Tri par date de création (plus récent en premier)
    clients = clients.order_by('-date_creation')
    
    # Pagination (10 clients par page)
    paginator = Paginator(clients, 10)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    
    # Contexte pour le template
    total_revenues = Client.objects.aggregate(Sum('revenus_estimes'))['revenus_estimes__sum'] or 0
    context = {
        'page_obj': page_obj,
        'query': query,
        'secteur': secteur,
        'secteur_choices': Client.SECTEUR_CHOICES,
        'total_revenues': total_revenues,
    }
    
    return render(request, 'clients/client_list.html', context)


@login_required
def client_create(request):
    """
    Vue pour l'inscription d'un nouveau client.
    
    Gère:
    - Affichage du formulaire vide (GET)
    - Traitement du formulaire avec validation (POST)
    - Gestion des fichiers uploadés (carte d'identité, photo)
    """
    if request.method == 'POST':
        # Traitement du formulaire avec fichiers
        form = ClientForm(request.POST, request.FILES)
        if form.is_valid():
            client = form.save()
            messages.success(request, f'Le client {client.get_full_name()} a été créé avec succès.')
            return redirect('clients:client_list')
        else:
            messages.error(request, 'Veuillez corriger les erreurs dans le formulaire.')
    else:
        # Affichage du formulaire vide
        form = ClientForm()
    
    return render(request, 'clients/client_form.html', {
        'form': form,
        'action': 'Créer',
        'title': 'Nouveau client'
    })


@login_required
def client_update(request, pk):
    """
    Vue pour la modification d'un client existant.
    
    Gère:
    - Affichage du formulaire pré-rempli (GET)
    - Traitement des modifications avec validation (POST)
    - Mise à jour des fichiers si fournis
    """
    client = get_object_or_404(Client, pk=pk)
    
    if request.method == 'POST':
        # Traitement du formulaire avec instance existante
        form = ClientForm(request.POST, request.FILES, instance=client)
        if form.is_valid():
            form.save()
            messages.success(request, f'Les informations de {client.get_full_name()} ont été mises à jour.')
            return redirect('clients:client_detail', pk=client.pk)
        else:
            messages.error(request, 'Veuillez corriger les erreurs dans le formulaire.')
    else:
        # Affichage du formulaire pré-rempli
        form = ClientForm(instance=client)
    
    return render(request, 'clients/client_form.html', {
        'form': form,
        'action': 'Modifier',
        'title': f'Modifier {client.get_full_name()}',
        'client': client
    })


@login_required
def client_detail(request, pk):
    """
    Vue pour l'affichage détaillé du profil client.
    
    Affiche:
    - Informations complètes du client
    - Numéro de téléphone formaté
    - Historique des prêts (si la relation existe)
    """
    client = get_object_or_404(Client, pk=pk)
    
    # Récupération de l'historique des prêts liés au client
    # Utilisation de try/except car la relation peut ne pas exister encore
    loans = client.loans.all().order_by('-date_demande')
    
    context = {
        'client': client,
        'loans': loans,
        'telephone_formatte': client.get_telephone_formatte(),
    }
    
    return render(request, 'clients/client_detail.html', context)


@login_required
def client_delete(request, pk):
    """
    Vue pour la suppression d'un client.
    
    Gère:
    - Affichage de la confirmation (GET)
    - Traitement de la suppression (POST)
    - Message de confirmation après suppression
    """
    client = get_object_or_404(Client, pk=pk)
    
    if request.method == 'POST':
        nom_complet = client.get_full_name()
        client.delete()
        messages.success(request, f'Le client {nom_complet} a été supprimé avec succès.')
        return redirect('clients:client_list')
    
    return render(request, 'clients/client_confirm_delete.html', {
        'client': client,
        'title': f'Supprimer {client.get_full_name()}'
    })
