from django.shortcuts import render

def dashboard(request):
    return render(request, 'payments/dashboards.html')
# Create your views here.
