from django.contrib.auth.models import AbstractUser
from django.db import models

class CustomUser(AbstractUser):
    ROLE_CHOICES = [
        ('AGENT', 'Agent de Crédit'),
        ('ADMIN', 'Administrateur / Gestionnaire'),
    ]
    
    role = models.CharField(
        max_length=10, 
        choices=ROLE_CHOICES, 
        default='AGENT'
    )

    def __str__(self):
        return f"{self.username} ({self.get_role_display()})"