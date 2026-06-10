from django.shortcuts import render, redirect
from django.contrib.auth import login as auth_login, logout as auth_logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.contrib import messages

def login_view(request):
    if request.user.is_authenticated:
        return redirect_dashboard_by_role(request.user)

    if request.method == 'POST':
        form = AuthenticationForm(request, data=request.POST)
        if form.is_valid():
            user = form.get_user()
            auth_login(request, user)
            messages.success(request, f"Bienvenue, {user.username} !")
            return redirect_dashboard_by_role(user)
        else:
            messages.error(request, "Identifiants invalides.")
    else:
        form = AuthenticationForm()
        
    return render(request, 'authentification/login.html', {'form': form})

def logout_view(request):
    auth_logout(request)
    messages.info(request, "Vous avez été déconnecté.")
    return redirect('authentification:login')

@login_required
def dashboard_view(request):
    return render(request, 'authentification/dashboard.html', {
        'title': 'Tableau de bord',
    })

def redirect_dashboard_by_role(user):
    if user.role == 'ADMIN':
        return redirect('authentification:dashboard')
    return redirect('clients:client_list')