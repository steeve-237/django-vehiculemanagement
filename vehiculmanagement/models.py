"""
Modèles pour VehicleManagement
Version Équilibrée - Fonctionnalités essentielles
"""

from django.db import models
from django.contrib.auth.models import AbstractUser
from django.core.validators import MinValueValidator, MaxValueValidator, RegexValidator
from django.utils import timezone
from django.utils.translation import gettext_lazy as _
from decimal import Decimal

from vehiculmanagement.constants import RequestStatus, RequestType


# ============================================================================
# 1. MODÈLE UTILISATEUR
# ============================================================================

class User(AbstractUser):
    """Utilisateur personnalisé"""
    
    USER_TYPES = (
        ('admin', 'Administrateur'),
        ('agent', 'Agent'),
        ('client', 'Client'),
        ('mechanic', 'Mécanicien'),
    )
    
    # Informations personnelles
    phone = models.CharField(
        max_length=20, 
        blank=True,
        unique=True,
        validators=[RegexValidator(r'^\+?[0-9]{8,15}$', 'Numéro de téléphone invalide')],
        verbose_name="Téléphone"
    )
    address = models.TextField(blank=True, verbose_name="Adresse")
    city = models.CharField(max_length=100, blank=True, verbose_name="Ville")
    country = models.CharField(max_length=100, blank=True, verbose_name="Pays")
    
    # Documents
    profile_picture = models.ImageField(
        upload_to='profiles/%Y/%m/',
        null=True,
        blank=True,
        verbose_name="Photo de profil"
    )
    driver_license = models.ImageField(
        upload_to='documents/drivers/%Y/%m/',
        null=True,
        blank=True,
        verbose_name="Permis de conduire"
    )
    identity_card = models.ImageField(
        upload_to='documents/identity/%Y/%m/',
        null=True,
        blank=True,
        verbose_name="Carte d'identité"
    )
    
    # Type et vérification
    user_type = models.CharField(
        max_length=20,
        choices=USER_TYPES,
        default='client',
        verbose_name="Type d'utilisateur"
    )
    is_verified = models.BooleanField(default=False, verbose_name="Compte vérifié")
    verification_code = models.CharField(max_length=6, blank=True, verbose_name="Code de vérification")
    
    # Statistiques
    total_rentals = models.PositiveIntegerField(default=0, verbose_name="Nombre de locations")
    total_purchases = models.PositiveIntegerField(default=0, verbose_name="Nombre d'achats")
    total_spent = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Dépenses totales")
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0, verbose_name="Note moyenne")
    
    # Préférences
    language = models.CharField(max_length=10, default='fr', verbose_name="Langue")
    email_notifications = models.BooleanField(default=True, verbose_name="Notifications par email")
    sms_notifications = models.BooleanField(default=False, verbose_name="Notifications par SMS")
    
    # Dates
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    last_activity = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        verbose_name = "Utilisateur"
        verbose_name_plural = "Utilisateurs"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.get_full_name() or self.username}"
    
    @property
    def full_name(self):
        if self.first_name and self.last_name:
            return f"{self.first_name} {self.last_name}"
        return self.username


# ============================================================================
# 2. MODÈLE MARQUE
# ============================================================================

class Brand(models.Model):
    """Marque de véhicule"""
    
    name = models.CharField(max_length=100, unique=True, verbose_name="Marque")
    logo = models.ImageField(upload_to='brands/', null=True, blank=True, verbose_name="Logo")
    country = models.CharField(max_length=100, blank=True, verbose_name="Pays")
    description = models.TextField(blank=True, verbose_name="Description")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Marque"
        verbose_name_plural = "Marques"
        ordering = ['name']
    
    def __str__(self):
        return self.name


# ============================================================================
# 3. MODÈLE CATÉGORIE
# ============================================================================

class Category(models.Model):
    """Catégorie de véhicule"""
    
    name = models.CharField(max_length=100, unique=True, verbose_name="Nom")
    slug = models.SlugField(max_length=100, unique=True, verbose_name="Slug")
    description = models.TextField(blank=True, verbose_name="Description")
    icon = models.CharField(max_length=50, blank=True, verbose_name="Icône")
    image = models.ImageField(upload_to='categories/', null=True, blank=True, verbose_name="Image")
    
    parent = models.ForeignKey(
        'self',
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name='children',
        verbose_name="Catégorie parente"
    )
    
    is_active = models.BooleanField(default=True, verbose_name="Active")
    order = models.PositiveIntegerField(default=0, verbose_name="Ordre")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Catégorie"
        verbose_name_plural = "Catégories"
        ordering = ['order', 'name']
    
    def __str__(self):
        if self.parent:
            return f"{self.parent.name} > {self.name}"
        return self.name


# ============================================================================
# 4. MODÈLE MODÈLE DE VÉHICULE
# ============================================================================

class VehicleModel(models.Model):
    """Modèle de véhicule"""
    
    brand = models.ForeignKey(Brand, on_delete=models.CASCADE, related_name='models', verbose_name="Marque")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, related_name='models', verbose_name="Catégorie")
    name = models.CharField(max_length=100, verbose_name="Modèle")
    year = models.IntegerField(validators=[MinValueValidator(1900), MaxValueValidator(2026)], verbose_name="Année")
    
    engine_size = models.CharField(max_length=20, blank=True, verbose_name="Cylindrée")
    horsepower = models.IntegerField(null=True, blank=True, verbose_name="Puissance (CV)")
    fuel_type = models.CharField(max_length=20, blank=True, verbose_name="Type de carburant")
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Modèle"
        verbose_name_plural = "Modèles"
        ordering = ['brand', '-year']
        unique_together = ['brand', 'name', 'year']
    
    def __str__(self):
        return f"{self.brand.name} {self.name} ({self.year})"


# ============================================================================
# 5. MODÈLE VÉHICULE
# ============================================================================

class Vehicle(models.Model):
    """Véhicule complet"""
    
    # Statuts
    STATUS_CHOICES = (
        ('available', '✅ Disponible'),
        ('rented', '🔴 Loué'),
        ('reserved', '🟡 Réservé'),
        ('maintenance', '🔧 En maintenance'),
        ('sold', '💰 Vendu'),
        ('unavailable', '⛔ Indisponible'),
    )
    
    # Types de carburant
    FUEL_CHOICES = (
        ('essence', 'Essence'),
        ('diesel', 'Diesel'),
        ('electrique', 'Électrique'),
        ('hybride', 'Hybride'),
    )
    
    # Types de transmission
    TRANSMISSION_CHOICES = (
        ('manuelle', 'Manuelle'),
        ('automatique', 'Automatique'),
    )
    
    # Modèle et marque
    model = models.ForeignKey(VehicleModel, on_delete=models.CASCADE, related_name='vehicles', verbose_name="Modèle")
    
    # Caractéristiques
    license_plate = models.CharField(max_length=20, unique=True, verbose_name="Plaque d'immatriculation")
    color = models.CharField(max_length=50, verbose_name="Couleur")
    mileage = models.PositiveIntegerField(default=0, verbose_name="Kilométrage")
    fuel_type = models.CharField(max_length=20, choices=FUEL_CHOICES, default='essence', verbose_name="Carburant")
    transmission = models.CharField(max_length=20, choices=TRANSMISSION_CHOICES, default='manuelle', verbose_name="Transmission")
    seats = models.PositiveIntegerField(default=5, verbose_name="Places")
    doors = models.PositiveIntegerField(default=4, verbose_name="Portes")
    
    # Prix
    rental_price_per_day = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix location/jour")
    rental_price_per_week = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Prix location/semaine")
    rental_price_per_month = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Prix location/mois")
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True, verbose_name="Prix de vente")
    deposit_amount = models.DecimalField(max_digits=10, decimal_places=2, default=50000, verbose_name="Caution")
    
    # Localisation
    location = models.CharField(max_length=200, verbose_name="Localisation")
    
    # Description
    description = models.TextField(blank=True, verbose_name="Description")
    features = models.JSONField(default=list, blank=True, verbose_name="Équipements")
    
    # Statut
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available', verbose_name="Statut")
    is_available_for_rent = models.BooleanField(default=True, verbose_name="Disponible pour location")
    is_available_for_sale = models.BooleanField(default=False, verbose_name="Disponible pour vente")
    
    # Images
    main_image = models.ImageField(upload_to='vehicles/%Y/%m/', null=True, blank=True, verbose_name="Image principale")
    images = models.JSONField(default=list, blank=True, verbose_name="Galerie d'images")
    
    # Documents
    registration_document = models.FileField(upload_to='vehicles/docs/', null=True, blank=True, verbose_name="Carte grise")
    insurance_document = models.FileField(upload_to='vehicles/docs/', null=True, blank=True, verbose_name="Assurance")
    
    # Maintenance
    last_maintenance_date = models.DateField(null=True, blank=True, verbose_name="Dernière maintenance")
    next_maintenance_date = models.DateField(null=True, blank=True, verbose_name="Prochaine maintenance")
    
    # Statistiques
    total_rentals = models.PositiveIntegerField(default=0, verbose_name="Nombre de locations")
    total_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0, verbose_name="Revenus totaux")
    rating = models.DecimalField(max_digits=3, decimal_places=2, default=0, verbose_name="Note moyenne")
    
    # Visibilité
    is_active = models.BooleanField(default=True, verbose_name="Actif")
    is_featured = models.BooleanField(default=False, verbose_name="À la une")
    
    # Dates
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Véhicule"
        verbose_name_plural = "Véhicules"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.model.brand.name} {self.model.name} - {self.license_plate}"
    
    @property
    def full_name(self):
        return f"{self.model.brand.name} {self.model.name} ({self.model.year})"
    
    def save(self, *args, **kwargs):
        # Calcul automatique des prix par semaine et mois
        if not self.rental_price_per_week:
            self.rental_price_per_week = self.rental_price_per_day * 7 * Decimal('0.9')
        if not self.rental_price_per_month:
            self.rental_price_per_month = self.rental_price_per_day * 30 * Decimal('0.8')
        super().save(*args, **kwargs)
    
    def is_available(self, start_date=None, end_date=None):
        """Vérifie si le véhicule est disponible"""
        if self.status != 'available':
            return False
        if start_date and end_date:
            from .models import Rental
            overlapping = Rental.objects.filter(
                vehicle=self,
                status__in=['confirmed', 'ongoing'],
                start_date__lt=end_date,
                end_date__gt=start_date
            )
            return not overlapping.exists()
        return True


# ============================================================================
# 6. MODÈLE LOCATION
# ============================================================================

class Rental(models.Model):
    """Location de véhicule"""
    
    STATUS_CHOICES = (
        ('pending', '⏳ En attente'),
        ('confirmed', '✅ Confirmée'),
        ('ongoing', '🔄 En cours'),
        ('completed', '✅ Terminée'),
        ('cancelled', '❌ Annulée'),
        ('overdue', '⚠️ En retard'),
    )
    
    # Références
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='rentals', verbose_name="Client")
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='rentals', verbose_name="Véhicule")
    agent = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='processed_rentals', verbose_name="Agent")
    
    # Période
    start_date = models.DateTimeField(verbose_name="Date de début")
    end_date = models.DateTimeField(verbose_name="Date de fin")
    actual_return_date = models.DateTimeField(null=True, blank=True, verbose_name="Date de retour réelle")
    
    # Lieux
    pickup_location = models.CharField(max_length=200, verbose_name="Lieu de prise en charge")
    return_location = models.CharField(max_length=200, verbose_name="Lieu de retour")
    
    # Prix
    price_per_day = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix par jour")
    days = models.PositiveIntegerField(default=1, verbose_name="Nombre de jours")
    subtotal = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Sous-total")
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Taxes")
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Remise")
    late_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Frais de retard")
    total_price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Prix total")
    
    # Statut
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Statut")
    
    # Paiement
    payment_method = models.CharField(max_length=50, blank=True, verbose_name="Méthode de paiement")
    payment_reference = models.CharField(max_length=100, blank=True, verbose_name="Référence paiement")
    is_paid = models.BooleanField(default=False, verbose_name="Payé")
    deposit_paid = models.BooleanField(default=False, verbose_name="Caution payée")
    deposit_refunded = models.BooleanField(default=False, verbose_name="Caution remboursée")
    
    # Documents
    contract_signed = models.BooleanField(default=False, verbose_name="Contrat signé")
    contract_file = models.FileField(upload_to='rentals/contracts/', null=True, blank=True, verbose_name="Contrat")
    
    # Notes
    notes = models.TextField(blank=True, verbose_name="Notes")
    
    # Dates
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Location"
        verbose_name_plural = "Locations"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Location #{self.id} - {self.user.get_full_name()} - {self.vehicle.full_name}"
    
    def save(self, *args, **kwargs):
        if not self.price_per_day:
            self.price_per_day = self.vehicle.rental_price_per_day
        self.calculate_total()
        super().save(*args, **kwargs)
    
    def calculate_total(self):
        """Calcule le prix total de la location"""
        if self.start_date and self.end_date:
            delta = self.end_date - self.start_date
            self.days = max(delta.days, 1)
            self.subtotal = self.days * self.price_per_day
            self.tax = self.subtotal * Decimal('0.19')
            
            # Remises
            if self.days >= 30:
                self.discount = self.subtotal * Decimal('0.2')
            elif self.days >= 7:
                self.discount = self.subtotal * Decimal('0.1')
            else:
                self.discount = 0
            
            self.total_price = self.subtotal + self.tax - self.discount + self.late_fee


# ============================================================================
# 7. MODÈLE VENTE
# ============================================================================

class Sale(models.Model):
    """Vente de véhicule"""
    
    STATUS_CHOICES = (
        ('pending', '⏳ En attente'),
        ('negotiation', '🤝 Négociation'),
        ('confirmed', '✅ Confirmée'),
        ('completed', '✅ Terminée'),
        ('cancelled', '❌ Annulée'),
    )
    
    # Références
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='sales', verbose_name="Acheteur")
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='sales', verbose_name="Véhicule")
    agent = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, related_name='sales_processed', verbose_name="Agent")
    
    # Prix
    sale_price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Prix de vente")
    tax = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Taxes")
    discount = models.DecimalField(max_digits=10, decimal_places=2, default=0, verbose_name="Remise")
    total_price = models.DecimalField(max_digits=12, decimal_places=2, verbose_name="Prix total")
    
    # Statut
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Statut")
    
    # Paiement
    payment_method = models.CharField(max_length=50, blank=True, verbose_name="Méthode de paiement")
    payment_reference = models.CharField(max_length=100, blank=True, verbose_name="Référence paiement")
    is_paid = models.BooleanField(default=False, verbose_name="Payé")
    
    # Documents
    contract_signed = models.BooleanField(default=False, verbose_name="Contrat signé")
    contract_file = models.FileField(upload_to='sales/contracts/', null=True, blank=True, verbose_name="Contrat")
    
    # Transfert
    delivery_date = models.DateTimeField(null=True, blank=True, verbose_name="Date de livraison")
    
    # Notes
    notes = models.TextField(blank=True, verbose_name="Notes")
    
    # Dates
    sale_date = models.DateTimeField(default=timezone.now, verbose_name="Date de vente")
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Vente"
        verbose_name_plural = "Ventes"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Vente #{self.id} - {self.user.get_full_name()} - {self.vehicle.full_name}"
    
    def save(self, *args, **kwargs):
        if not self.total_price:
            self.total_price = self.sale_price + self.tax - self.discount
        super().save(*args, **kwargs)


# ============================================================================
# 8. MODÈLE SERVICE APRÈS-VENTE
# ============================================================================

class ServiceRequest(models.Model):
    """Demande de service après-vente"""
    
    SERVICE_TYPES = (
        ('maintenance', '🔧 Maintenance'),
        ('repair', '🔨 Réparation'),
        ('inspection', '🔍 Inspection'),
        ('diagnostic', '💻 Diagnostic'),
        ('oil_change', '🛢️ Vidange'),
        ('tire_change', '🔄 Changement de pneus'),
        ('brake_service', '🛑 Freins'),
        ('cleaning', '🧹 Nettoyage'),
        ('other', '📌 Autre'),
    )
    
    STATUS_CHOICES = (
        ('pending', '⏳ En attente'),
        ('scheduled', '📅 Planifié'),
        ('in_progress', '🔄 En cours'),
        ('completed', '✅ Terminé'),
        ('cancelled', '❌ Annulé'),
    )
    
    PRIORITY_CHOICES = (
        ('low', '🟢 Basse'),
        ('normal', '🟡 Normale'),
        ('high', '🟠 Haute'),
        ('urgent', '🔴 Urgente'),
    )
    
    # Références
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='service_requests', verbose_name="Client")
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='service_requests', verbose_name="Véhicule")
    rental = models.ForeignKey(Rental, on_delete=models.SET_NULL, null=True, blank=True, related_name='service_requests', verbose_name="Location")
    
    # Type et description
    service_type = models.CharField(max_length=20, choices=SERVICE_TYPES, verbose_name="Type de service")
    description = models.TextField(verbose_name="Description")
    priority = models.CharField(max_length=20, choices=PRIORITY_CHOICES, default='normal', verbose_name="Priorité")
    
    # Statut
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending', verbose_name="Statut")
    
    # Dates
    scheduled_date = models.DateTimeField(null=True, blank=True, verbose_name="Date planifiée")
    completed_date = models.DateTimeField(null=True, blank=True, verbose_name="Date de réalisation")
    
    # Coûts
    estimated_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Coût estimé")
    actual_cost = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, verbose_name="Coût réel")
    
    # Notes
    technician_notes = models.TextField(blank=True, verbose_name="Notes du technicien")
    user_notes = models.TextField(blank=True, verbose_name="Notes du client")
    
    # Dates
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        verbose_name = "Demande de service"
        verbose_name_plural = "Demandes de service"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Service #{self.id} - {self.get_service_type_display()} - {self.user.get_full_name()}"


# ============================================================================
# 9. MODÈLE NOTIFICATION
# ============================================================================

class Notification(models.Model):
    """Notification utilisateur"""
    
    TYPES = (
        ('account', '📝 Compte'),
        ('rental', '🚗 Location'),
        ('sale', '💰 Vente'),
        ('service', '🔧 Service'),
        ('payment', '💳 Paiement'),
        ('promotion', '🎉 Promotion'),
        ('system', '⚙️ Système'),
        ('reminder', '⏰ Rappel'),
    )
    
    # Référence
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications', verbose_name="Utilisateur")
    
    # Contenu
    type = models.CharField(max_length=20, choices=TYPES, verbose_name="Type")
    title = models.CharField(max_length=200, verbose_name="Titre")
    message = models.TextField(verbose_name="Message")
    link = models.URLField(blank=True, verbose_name="Lien")
    data = models.JSONField(default=dict, blank=True, verbose_name="Données supplémentaires")
    
    # Statut
    is_read = models.BooleanField(default=False, verbose_name="Lu")
    is_sent = models.BooleanField(default=False, verbose_name="Envoyé")
    
    # Dates
    sent_at = models.DateTimeField(null=True, blank=True, verbose_name="Date d'envoi")
    read_at = models.DateTimeField(null=True, blank=True, verbose_name="Date de lecture")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    
    class Meta:
        verbose_name = "Notification"
        verbose_name_plural = "Notifications"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"Notification #{self.id} - {self.user.get_full_name()} - {self.get_type_display()}"
    
    def mark_as_read(self):
        self.is_read = True
        self.read_at = timezone.now()
        self.save(update_fields=['is_read', 'read_at'])
    
    def mark_as_sent(self):
        self.is_sent = True
        self.sent_at = timezone.now()
        self.save(update_fields=['is_sent', 'sent_at'])


# ============================================================================
# 10. MODÈLE AVIS
# ============================================================================

class Review(models.Model):
    """Avis sur un véhicule"""
    
    # Références
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='reviews', verbose_name="Utilisateur")
    vehicle = models.ForeignKey(Vehicle, on_delete=models.CASCADE, related_name='reviews', verbose_name="Véhicule")
    rental = models.ForeignKey(Rental, on_delete=models.SET_NULL, null=True, blank=True, related_name='reviews', verbose_name="Location")
    
    # Contenu
    rating = models.IntegerField(validators=[MinValueValidator(1), MaxValueValidator(5)], verbose_name="Note")
    comment = models.TextField(blank=True, verbose_name="Commentaire")
    
    # Réponse
    reply = models.TextField(blank=True, verbose_name="Réponse")
    reply_date = models.DateTimeField(null=True, blank=True, verbose_name="Date de réponse")
    
    # Modération
    is_approved = models.BooleanField(default=True, verbose_name="Approuvé")
    
    # Dates
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Date de mise à jour")
    
    class Meta:
        verbose_name = "Avis"
        verbose_name_plural = "Avis"
        ordering = ['-created_at']
        unique_together = ['user', 'vehicle']
    
    def __str__(self):
        return f"Avis #{self.id} - {self.user.get_full_name()} - {self.rating}★"


# ============================================================================
# 11. MODÈLE HISTORIQUE
# ============================================================================

class RentalHistory(models.Model):
    """Historique des changements de statut des locations"""
    
    rental = models.ForeignKey(Rental, on_delete=models.CASCADE, related_name='history', verbose_name="Location")
    status = models.CharField(max_length=20, choices=Rental.STATUS_CHOICES, verbose_name="Statut")
    changed_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Modifié par")
    notes = models.TextField(blank=True, verbose_name="Notes")
    
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    
    class Meta:
        verbose_name = "Historique de location"
        verbose_name_plural = "Historiques de location"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.rental} - {self.get_status_display()} - {self.created_at}"


# ============================================================================
# 12. MODÈLE ACTIVITÉ (Log)
# ============================================================================
class ActivityLog(models.Model):
    """Journal des activités utilisateur"""
    
    ACTION_CHOICES = (
        ('login', '🔐 Connexion'),
        ('logout', '🚪 Déconnexion'),
        ('view', '👁️ Visualisation'),
        ('create', '➕ Création'),
        ('update', '✏️ Mise à jour'),
        ('delete', '🗑️ Suppression'),
        ('rental', '🚗 Location'),
        ('sale', '💰 Vente'),
        ('payment', '💳 Paiement'),
        ('request', '📋 Demande'),  # ✅ Ajouté
        ('approve', '✅ Approbation'),  # ✅ Ajouté
        ('reject', '❌ Rejet'),  # ✅ Ajouté
    )
    
    user = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL,  # ✅ CORRIGÉ: au lieu de CASCADE
        null=True,                  # ✅ CORRIGÉ: autoriser NULL
        blank=True,
        related_name='activities',
        verbose_name="Utilisateur"
    )
    action = models.CharField(max_length=20, choices=ACTION_CHOICES, verbose_name="Action")
    model_name = models.CharField(max_length=50, verbose_name="Modèle")
    object_id = models.PositiveIntegerField(verbose_name="ID de l'objet")
    object_repr = models.CharField(max_length=200, verbose_name="Représentation")
    data = models.JSONField(default=dict, blank=True, verbose_name="Données")
    ip_address = models.GenericIPAddressField(null=True, blank=True, verbose_name="Adresse IP")
    user_agent = models.TextField(blank=True, verbose_name="User Agent")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Date de mise à jour")  # ✅ Ajouté
    
    class Meta:
        verbose_name = "Journal d'activité"
        verbose_name_plural = "Journaux d'activité"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', 'created_at']),
            models.Index(fields=['model_name', 'object_id']),
            models.Index(fields=['action']),
        ]
    
    def __str__(self):
        return f"{self.user.get_full_name() if self.user else 'Système'} - {self.get_action_display()} - {self.object_repr}"    

# ============================================================================
# 13. MODÈLE DEMANDE CLIENT
# ============================================================================

class ClientRequest(models.Model):
    """
    Demande client (location, achat, vente)
    """
    
    # Références
    user = models.ForeignKey(
        User, 
        on_delete=models.CASCADE, 
        related_name='client_requests',
        verbose_name="Client"
    )
    vehicle = models.ForeignKey(
        Vehicle, 
        on_delete=models.CASCADE, 
        related_name='client_requests',
        verbose_name="Véhicule"
    )
    agent = models.ForeignKey(
        User, 
        on_delete=models.SET_NULL, 
        null=True, 
        blank=True, 
        related_name='handled_requests',
        verbose_name="Agent traitant"
    )
    
    # Type et statut
    request_type = models.CharField(
        max_length=20,
        choices=RequestType.choices,
        verbose_name="Type de demande"
    )
    status = models.CharField(
        max_length=20,
        choices=RequestStatus.choices,
        default=RequestStatus.PENDING,
        verbose_name="Statut"
    )
    
    # Informations client
    full_name = models.CharField(max_length=200, verbose_name="Nom complet")
    phone = models.CharField(max_length=20, verbose_name="Téléphone")
    email = models.EmailField(verbose_name="Email")
    identity_number = models.CharField(
        max_length=50, 
        verbose_name="Numéro de pièce d'identité"
    )
    address = models.TextField(verbose_name="Adresse")
    
    # Informations spécifiques au type de demande
    additional_info = models.JSONField(
        default=dict, 
        blank=True,
        verbose_name="Informations complémentaires"
    )
    
    # Documents
    documents = models.JSONField(
        default=list, 
        blank=True,
        verbose_name="Documents"
    )
    
    # Rejet
    rejection_reason = models.TextField(
        blank=True, 
        verbose_name="Raison du rejet"
    )
    
    # Entretien
    meeting_scheduled_at = models.DateTimeField(
        null=True, 
        blank=True,
        verbose_name="Date de l'entretien"
    )
    meeting_notes = models.TextField(
        blank=True,
        verbose_name="Notes d'entretien"
    )
    
    # Dates
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    updated_at = models.DateTimeField(auto_now=True, verbose_name="Date de mise à jour")
    
    class Meta:
        verbose_name = "Demande client"
        verbose_name_plural = "Demandes clients"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['user', 'status']),
            models.Index(fields=['vehicle', 'status']),
        ]
    
    def __str__(self):
        return f"{self.get_request_type_display()} - {self.full_name} - {self.get_status_display()}"
    
    def can_transition_to(self, new_status):
        """Vérifie si la transition de statut est autorisée"""
        transitions = {
            RequestStatus.PENDING: [RequestStatus.IN_REVIEW, RequestStatus.REJECTED],
            RequestStatus.IN_REVIEW: [
                RequestStatus.MEETING_REQUIRED,
                RequestStatus.APPROVED,
                RequestStatus.REJECTED
            ],
            RequestStatus.MEETING_REQUIRED: [
                RequestStatus.IN_REVIEW,
                RequestStatus.APPROVED,
                RequestStatus.REJECTED
            ],
            RequestStatus.APPROVED: [RequestStatus.COMPLETED, RequestStatus.REJECTED],
            RequestStatus.REJECTED: [],
            RequestStatus.COMPLETED: [],
        }
        return new_status in transitions.get(self.status, [])

# ============================================================================
# 14. MODÈLE COMMENTAIRE DE DEMANDE
# ============================================================================

class RequestComment(models.Model):
    """
    Commentaire sur une demande client
    """
    
    request = models.ForeignKey(
        ClientRequest,
        on_delete=models.CASCADE,
        related_name='comments',
        verbose_name="Demande"
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='request_comments',
        verbose_name="Auteur"
    )
    content = models.TextField(verbose_name="Contenu")
    is_internal = models.BooleanField(
        default=False,
        verbose_name="Commentaire interne"
    )
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    
    class Meta:
        verbose_name = "Commentaire de demande"
        verbose_name_plural = "Commentaires de demandes"
        ordering = ['created_at']
    
    def __str__(self):
        return f"Commentaire #{self.id} - {self.request}"

# ============================================================================
# 15. MODÈLE HISTORIQUE DE DEMANDE
# ============================================================================

class RequestHistory(models.Model):
    """
    Historique des changements de statut
    """
    
    request = models.ForeignKey(
        ClientRequest,
        on_delete=models.CASCADE,
        related_name='history',
        verbose_name="Demande"
    )
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name='request_history',
        verbose_name="Utilisateur"
    )
    status_from = models.CharField(
        max_length=20,
        choices=RequestStatus.choices,
        verbose_name="Ancien statut"
    )
    status_to = models.CharField(
        max_length=20,
        choices=RequestStatus.choices,
        verbose_name="Nouveau statut"
    )
    comment = models.TextField(blank=True, verbose_name="Commentaire")
    created_at = models.DateTimeField(auto_now_add=True, verbose_name="Date de création")
    
    class Meta:
        verbose_name = "Historique de demande"
        verbose_name_plural = "Historiques de demandes"
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.request} - {self.status_from} → {self.status_to}"