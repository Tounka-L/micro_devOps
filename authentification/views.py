from django.shortcuts import render, redirect
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages

def login_view(request):
    # Si l'utilisateur est déjà connecté, on le redirige directement
    if request.user.is_authenticated:
        return redirect_dashboard_by_role(request.user)

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            # Récupération de l'utilisateur authentifié
            user = form.get_user()
            auth_login(request, user)
            messages.success(request, f"Bienvenue, {user.username} !")
            
            # Redirection intelligente selon le rôle
            return redirect_dashboard_by_role(user)
        else:
            messages.error(request, "Identifiants invalides. Veuillez réessayer.")
    else:
        form = AuthenticationForm()
        
    return render(request, 'authentication/login.html', {'form': form})

def logout_view(request):
    auth_logout(request)
    messages.info(request, "Vous avez été déconnecté.")
    return redirect('login')

# Fonction utilitaire pour rediriger selon le rôle
def redirect_dashboard_by_role(user):
    if user.role == 'ADMIN':
        return redirect('dashboard')  # La vue d'Aya (Dev 4)
    else:
        return redirect('liste_clients')  # La vue de Beidy (Dev 2)