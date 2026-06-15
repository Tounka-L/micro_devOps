from decimal import Decimal
from django.test import TestCase
from django.utils import timezone
from clients.models import Client
from loans.models import Loan, Installment
from payments.models import Payment

class LoanLifecycleTestCase(TestCase):
    def setUp(self):
        self.loan_client = Client.objects.create(
            nom="Diop",
            prenom="Fatou",
            telephone="779876543",
            adresse="Thies, Senegal",
            secteur_act="AGRI",
            revenus_estimes=Decimal("500000.00")
        )

    def test_loan_lifecycle(self):
        # 1. Request a loan
        loan = Loan.objects.create(
            client=self.loan_client,
            montant_demande=Decimal("300000.00"),
            duree_mois=6,
            taux_interet=Decimal("12.00"),
            motif="Achat d'engrais et semences",
            status='PENDING'
        )
        self.assertEqual(loan.status, 'PENDING')
        
        # 2. Approve the loan
        loan.status = 'APPROVED'
        loan.montant_accorde = loan.montant_demande
        loan.date_validation = timezone.now()
        loan.save()
        self.assertEqual(loan.status, 'APPROVED')
        
        # 3. Activate the loan using the test client
        from authentification.models import CustomUser
        
        # Create a staff user
        staff_user = CustomUser.objects.create_user(
            username="staff_member",
            password="password123",
            is_staff=True,
            role="ADMIN"
        )
        
        self.client.force_login(staff_user)
        response = self.client.get(f'/loans/{loan.pk}/activer/', follow=True)
        
        # Verify redirect
        self.assertEqual(response.status_code, 200)
        
        # Refresh loan from DB
        loan.refresh_from_db()
        self.assertEqual(loan.status, 'ACTIVE')
        self.assertEqual(loan.installments.count(), 6)
        
        # Check calculations
        total_p = sum(inst.principal for inst in loan.installments.all())
        total_i = sum(inst.interests for inst in loan.installments.all())
        self.assertEqual(total_p, Decimal("300000.00"))
        self.assertEqual(total_i, Decimal("36000.00")) # 12% of 300000

    def test_loan_simulation(self):
        # 1. Login
        from authentification.models import CustomUser
        staff_user = CustomUser.objects.create_user(
            username="staff_member_sim",
            password="password123",
            is_staff=True,
            role="ADMIN"
        )
        self.client.force_login(staff_user)

        # 2. POST request to simulation URL
        response = self.client.post('/loans/simulation/', {
            'montant': '500000.00',
            'taux': '12.00',
            'duree': '6',
            'type_pret': 'Personnel',
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Tableau d'amortissement prévisionnel")
        # Assert formatted amounts appear in the output
        self.assertContains(response, "500000 FCFA")
        self.assertContains(response, "60000 FCFA")
        self.assertContains(response, "560000 FCFA")

    def test_home_page(self):
        # 1. Access as anonymous
        response = self.client.get('/')
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Gérez vos microcrédits")
        self.assertContains(response, "Se Connecter à l'Espace")

        # 2. Access as authenticated
        from authentification.models import CustomUser
        staff_user = CustomUser.objects.create_user(
            username="staff_member_home",
            password="password123",
            is_staff=True,
            role="ADMIN"
        )
        self.client.force_login(staff_user)
        response = self.client.get('/', follow=True)
        # Should redirect to dashboard
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Dashboard")


