"""
Script de seeding pour VehicleManagement
Remplit la base de données avec des données de test
"""

import os
import django
import random
import sys
from datetime import datetime, timedelta
from decimal import Decimal
from faker import Faker
from django.contrib.auth.hashers import make_password
from django.utils import timezone
from django.db import connection

# Configuration Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from vehiculmanagement.models import (
    User, Brand, Category, VehicleModel, Vehicle,
    Rental, Sale, ServiceRequest, Notification, Review,
    RentalHistory, ActivityLog
)

# Initialisation de Faker
fake = Faker('fr_FR')

# ============================================================================
# CONSTANTES
# ============================================================================

VEHICLE_BRANDS = [
    {'name': 'Toyota', 'country': 'Japon'},
    {'name': 'Honda', 'country': 'Japon'},
    {'name': 'Nissan', 'country': 'Japon'},
    {'name': 'Mercedes-Benz', 'country': 'Allemagne'},
    {'name': 'BMW', 'country': 'Allemagne'},
    {'name': 'Audi', 'country': 'Allemagne'},
    {'name': 'Volkswagen', 'country': 'Allemagne'},
    {'name': 'Peugeot', 'country': 'France'},
    {'name': 'Renault', 'country': 'France'},
    {'name': 'Citroën', 'country': 'France'},
    {'name': 'Ford', 'country': 'États-Unis'},
    {'name': 'Chevrolet', 'country': 'États-Unis'},
    {'name': 'Hyundai', 'country': 'Corée du Sud'},
    {'name': 'Kia', 'country': 'Corée du Sud'},
    {'name': 'Mazda', 'country': 'Japon'},
]

VEHICLE_MODELS = {
    'Toyota': ['Yaris', 'Corolla', 'Camry', 'RAV4', 'Land Cruiser', 'Hilux', 'Prius'],
    'Honda': ['Civic', 'Accord', 'CR-V', 'HR-V', 'Jazz', 'Pilot'],
    'Nissan': ['Micra', 'Qashqai', 'X-Trail', 'Juke', 'Navara', 'Patrol'],
    'Mercedes-Benz': ['Classe A', 'Classe C', 'Classe E', 'Classe S', 'GLA', 'GLC', 'GLE'],
    'BMW': ['Série 1', 'Série 3', 'Série 5', 'Série 7', 'X1', 'X3', 'X5'],
    'Audi': ['A3', 'A4', 'A6', 'A8', 'Q3', 'Q5', 'Q7'],
    'Volkswagen': ['Golf', 'Polo', 'Passat', 'Tiguan', 'Touareg', 'ID.3', 'ID.4'],
    'Peugeot': ['208', '308', '508', '2008', '3008', '5008', 'Partner'],
    'Renault': ['Clio', 'Mégane', 'Talisman', 'Captur', 'Kadjar', 'Espace', 'Master'],
    'Citroën': ['C3', 'C4', 'C5', 'C3 Aircross', 'C5 Aircross', 'Berlingo'],
    'Ford': ['Fiesta', 'Focus', 'Mondeo', 'Kuga', 'Explorer', 'Ranger'],
    'Chevrolet': ['Spark', 'Cruze', 'Malibu', 'Trax', 'Equinox', 'Tahoe'],
    'Hyundai': ['i10', 'i20', 'i30', 'Tucson', 'Santa Fe', 'Kona'],
    'Kia': ['Picanto', 'Rio', 'Ceed', 'Sportage', 'Sorento', 'Stonic'],
    'Mazda': ['2', '3', '6', 'CX-3', 'CX-5', 'CX-9'],
}

FUEL_TYPES = ['essence', 'diesel', 'electrique', 'hybride']
TRANSMISSION_TYPES = ['manuelle', 'automatique']
COLORS = ['Blanc', 'Noir', 'Gris', 'Argent', 'Rouge', 'Bleu', 'Vert', 'Orange', 'Marron', 'Beige']
CITIES = ['Douala', 'Yaoundé', 'Garoua', 'Bamenda', 'Bafoussam', 'Ngaoundéré', 'Maroua', 'Kribi', 'Limbe', 'Edea']

# ============================================================================
# FONCTIONS DE GÉNÉRATION
# ============================================================================

def generate_license_plate():
    """Génère une plaque d'immatriculation"""
    letters = ''.join(random.choices('ABCDEFGHIJKLMNOPQRSTUVWXYZ', k=2))
    numbers = ''.join(random.choices('0123456789', k=4))
    return f"{letters}-{numbers}-{random.choice(['CM', 'LT', 'CE', 'WN', 'NW'])}"

def generate_phone():
    """Génère un numéro de téléphone camerounais"""
    return f"6{random.choice(['5', '6', '7', '8', '9'])}{''.join(random.choices('0123456789', k=7))}"

def random_date_aware(start_days_ago, end_days_ago):
    """
    Génère une date aléatoire entre deux périodes (en jours) à partir de maintenant.
    Utilise des dates conscientes du fuseau horaire.
    """
    now = timezone.now()
    start_date = now - timedelta(days=start_days_ago)
    end_date = now - timedelta(days=end_days_ago)
    
    if start_date > end_date:
        start_date, end_date = end_date, start_date
    
    delta = end_date - start_date
    if delta.days <= 0:
        return start_date
    
    random_days = random.randint(0, delta.days)
    random_seconds = random.randint(0, 86400)  # Ajouter des secondes pour plus de variation
    return start_date + timedelta(days=random_days, seconds=random_seconds)

def random_date_future(start_days, end_days):
    """
    Génère une date aléatoire dans le futur.
    """
    now = timezone.now()
    start_date = now + timedelta(days=start_days)
    end_date = now + timedelta(days=end_days)
    
    if start_date > end_date:
        start_date, end_date = end_date, start_date
    
    delta = end_date - start_date
    if delta.days <= 0:
        return start_date
    
    random_days = random.randint(0, delta.days)
    random_seconds = random.randint(0, 86400)
    return start_date + timedelta(days=random_days, seconds=random_seconds)

def random_date_between(date1, date2):
    """
    Génère une date aléatoire entre deux dates conscientes du fuseau horaire.
    """
    if date1 > date2:
        date1, date2 = date2, date1
    
    delta = date2 - date1
    if delta.days <= 0:
        return date1
    
    random_days = random.randint(0, delta.days)
    random_seconds = random.randint(0, 86400)
    return date1 + timedelta(days=random_days, seconds=random_seconds)

# ============================================================================
# SEEDING
# ============================================================================

def seed_users(count=20):
    """Crée des utilisateurs"""
    print(f"Création de {count} utilisateurs...")
    
    users_data = {'admin': None, 'agents': [], 'clients': []}
    
    # Admin
    if User.objects.filter(username='admin').exists():
        admin = User.objects.get(username='admin')
        print("  ⚠️ L'administrateur existe déjà")
    else:
        admin = User.objects.create_superuser(
            username='admin',
            email='admin@vehiclemanagement.com',
            password='admin123',
            first_name='Admin',
            last_name='System',
            user_type='admin',
            is_verified=True,
            is_active=True,
            is_staff=True
        )
        print(f"  ✓ Admin créé: admin@vehiclemanagement.com")
    
    users_data['admin'] = admin
    
    # Agents
    for i in range(3):
        username = f"agent{i+1}"
        if User.objects.filter(username=username).exists():
            agent = User.objects.get(username=username)
        else:
            agent = User.objects.create_user(
                username=username,
                email=f"agent{i+1}@vehiclemanagement.com",
                password='agent123',
                first_name=fake.first_name(),
                last_name=fake.last_name(),
                phone=generate_phone(),
                address=fake.address(),
                city=random.choice(CITIES),
                country='Cameroun',
                user_type='agent',
                is_verified=True,
                is_active=True,
                is_staff=True
            )
        users_data['agents'].append(agent)
    
    print(f"  ✓ {len(users_data['agents'])} agents")
    
    # Clients
    for i in range(count):
        first_name = fake.first_name()
        last_name = fake.last_name()
        username = f"{first_name.lower()}.{last_name.lower()}{random.randint(1, 999)}"
        
        if User.objects.filter(username=username).exists():
            client = User.objects.get(username=username)
        else:
            client = User.objects.create_user(
                username=username,
                email=f"{username}@email.com",
                password='client123',
                first_name=first_name,
                last_name=last_name,
                phone=generate_phone(),
                address=fake.address(),
                city=random.choice(CITIES),
                country='Cameroun',
                user_type='client',
                is_verified=random.choice([True, True, False]),
                is_active=True,
                is_staff=False,
                total_spent=Decimal(random.randint(0, 500000)) / 100,
                rating=Decimal(random.randint(0, 50)) / 10
            )
        users_data['clients'].append(client)
    
    print(f"  ✓ {len(users_data['clients'])} clients créés")
    return users_data


def seed_brands():
    """Crée des marques"""
    print("Création des marques...")
    
    brands = []
    for brand_data in VEHICLE_BRANDS:
        brand, created = Brand.objects.get_or_create(
            name=brand_data['name'],
            defaults={
                'country': brand_data['country'],
                'description': fake.sentence(nb_words=10)
            }
        )
        brands.append(brand)
    
    print(f"  ✓ {len(brands)} marques créées")
    return brands


def seed_categories():
    """Crée des catégories"""
    print("Création des catégories...")
    
    categories_data = [
        {'name': 'Berline', 'slug': 'berline', 'description': 'Voitures confortables pour la ville et la route', 'icon': 'car'},
        {'name': 'SUV', 'slug': 'suv', 'description': 'Véhicules spacieux pour tous terrains', 'icon': 'truck'},
        {'name': 'Citadine', 'slug': 'citadine', 'description': 'Petites voitures maniables pour la ville', 'icon': 'city'},
        {'name': 'Break', 'slug': 'break', 'description': 'Voitures familiales avec grand coffre', 'icon': 'family'},
        {'name': 'Utilitaire', 'slug': 'utilitaire', 'description': 'Véhicules pour le transport de marchandises', 'icon': 'van'},
        {'name': 'Luxe', 'slug': 'luxe', 'description': 'Voitures haut de gamme', 'icon': 'luxury'},
        {'name': 'Sportive', 'slug': 'sportive', 'description': 'Voitures performantes', 'icon': 'sport'},
        {'name': '4x4', 'slug': '4x4', 'description': 'Véhicules tout-terrain', 'icon': 'offroad'},
    ]
    
    categories = []
    for cat_data in categories_data:
        category, created = Category.objects.get_or_create(
            slug=cat_data['slug'],
            defaults={
                'name': cat_data['name'],
                'description': cat_data['description'],
                'icon': cat_data['icon'],
                'is_active': True
            }
        )
        categories.append(category)
    
    print(f"  ✓ {len(categories)} catégories créées")
    return categories


def seed_vehicle_models(brands, categories):
    """Crée des modèles de véhicules"""
    print("Création des modèles de véhicules...")
    
    models = []
    for brand in brands:
        brand_models = VEHICLE_MODELS.get(brand.name, [f'Modèle {brand.name}'])
        for model_name in brand_models[:4]:
            year = random.randint(2015, 2025)
            model, created = VehicleModel.objects.get_or_create(
                brand=brand,
                name=model_name,
                year=year,
                defaults={
                    'category': random.choice(categories),
                    'engine_size': f"{random.choice(['1.0', '1.2', '1.4', '1.6', '1.8', '2.0', '2.5', '3.0'])}L",
                    'horsepower': random.randint(70, 300),
                    'fuel_type': random.choice(FUEL_TYPES[:3])
                }
            )
            models.append(model)
    
    print(f"  ✓ {len(models)} modèles créés")
    return models


def seed_vehicles(vehicle_models, count=50):
    """Crée des véhicules"""
    print(f"Création de {count} véhicules...")
    
    vehicles = []
    statuses = ['available', 'available', 'available', 'rented', 'reserved', 'maintenance']
    
    for i in range(count):
        model = random.choice(vehicle_models)
        license_plate = generate_license_plate()
        
        if Vehicle.objects.filter(license_plate=license_plate).exists():
            vehicle = Vehicle.objects.get(license_plate=license_plate)
        else:
            base_price = Decimal(random.randint(15000, 80000)) / 100
            if model.category and model.category.name == 'Luxe':
                base_price *= Decimal('2.5')
            elif model.category and model.category.name == 'SUV':
                base_price *= Decimal('1.5')
            
            sale_price = None
            if random.random() < 0.3:
                sale_price = base_price * Decimal(random.randint(50, 150))
            
            last_maintenance = random_date_aware(365, 30)
            
            vehicle = Vehicle.objects.create(
                model=model,
                license_plate=license_plate,
                color=random.choice(COLORS),
                mileage=random.randint(0, 100000),
                fuel_type=random.choice(FUEL_TYPES),
                transmission=random.choice(TRANSMISSION_TYPES),
                seats=random.choice([4, 5, 7, 9]),
                doors=random.choice([3, 4, 5]),
                rental_price_per_day=base_price,
                rental_price_per_week=base_price * Decimal('7') * Decimal('0.9'),
                rental_price_per_month=base_price * Decimal('30') * Decimal('0.8'),
                sale_price=sale_price,
                deposit_amount=base_price * Decimal('2'),
                location=random.choice(CITIES),
                description=fake.sentence(nb_words=15),
                features=random.sample([
                    'Climatisation', 'GPS', 'Bluetooth', 'Sièges chauffants',
                    'Toit ouvrant', 'Caméra de recul', 'Capteurs de stationnement',
                    'Régulateur de vitesse', 'ABS', 'Airbags', 'ESP', 'Aide au freinage'
                ], random.randint(3, 8)),
                status=random.choice(statuses),
                is_available_for_rent=True,
                is_available_for_sale=bool(sale_price),
                is_active=True,
                is_featured=random.random() < 0.2,
                rating=Decimal(random.randint(0, 50)) / 10,
                last_maintenance_date=last_maintenance.date() if last_maintenance else None,
                next_maintenance_date=(last_maintenance + timedelta(days=random.randint(30, 180))).date() if last_maintenance else None
            )
        
        vehicles.append(vehicle)
    
    print(f"  ✓ {len(vehicles)} véhicules créés")
    return vehicles


def seed_rentals(users, vehicles, count=30):
    """Crée des locations"""
    print(f"Création de {count} locations...")
    
    rentals = []
    statuses = ['pending', 'confirmed', 'ongoing', 'completed', 'completed', 'cancelled']
    
    created_count = 0
    for i in range(count):
        user = random.choice(users['clients'])
        vehicle = random.choice(vehicles)
        
        # Dates avec fuseau horaire
        start_date = random_date_aware(90, 30)  # Entre 30 et 90 jours dans le passé
        
        # Si la date est dans le passé, on la met dans le futur pour avoir des locations actives
        if random.random() < 0.3:
            start_date = random_date_future(1, 30)
        
        days = random.randint(1, 14)
        end_date = start_date + timedelta(days=days)
        
        # Vérifier la disponibilité
        if not vehicle.is_available(start_date, end_date):
            continue
        
        status = random.choice(statuses)
        
        rental = Rental.objects.create(
            user=user,
            vehicle=vehicle,
            agent=random.choice(users['agents']) if random.random() < 0.5 else None,
            start_date=start_date,
            end_date=end_date,
            pickup_location=random.choice(CITIES),
            return_location=random.choice(CITIES),
            price_per_day=vehicle.rental_price_per_day,
            status=status,
            payment_method=random.choice(['Carte', 'Espèces', 'Mobile Money', 'Virement']),
            is_paid=random.random() < 0.7,
            deposit_paid=random.random() < 0.8,
            deposit_refunded=random.random() < 0.5,
            contract_signed=random.random() < 0.9,
            notes=fake.sentence(nb_words=5) if random.random() < 0.3 else '',
            created_at=random_date_aware(90, 0)
        )
        
        # Calculer le prix total
        rental.calculate_total()
        rental.save()
        
        # Mettre à jour les statistiques
        user.total_rentals += 1
        user.total_spent += rental.total_price
        user.save()
        
        vehicle.total_rentals += 1
        vehicle.total_revenue += rental.total_price
        vehicle.save()
        
        # Mettre à jour le statut du véhicule
        if status == 'ongoing':
            vehicle.status = 'rented'
            vehicle.save()
        elif status in ['confirmed', 'pending']:
            vehicle.status = 'reserved'
            vehicle.save()
        elif status == 'completed':
            vehicle.status = 'available'
            vehicle.save()
        
        # Créer l'historique
        RentalHistory.objects.create(
            rental=rental,
            status=rental.status,
            changed_by=random.choice(users['agents']),
            notes=f"Location {rental.get_status_display()}"
        )
        
        rentals.append(rental)
        created_count += 1
    
    print(f"  ✓ {len(rentals)} locations créées")
    return rentals


def seed_sales(users, vehicles, count=10):
    """Crée des ventes"""
    print(f"Création de {count} ventes...")
    
    sales = []
    statuses = ['pending', 'confirmed', 'completed', 'cancelled']
    
    for i in range(count):
        user = random.choice(users['clients'])
        vehicles_for_sale = [v for v in vehicles if v.is_available_for_sale]
        
        if not vehicles_for_sale:
            continue
        
        vehicle = random.choice(vehicles_for_sale)
        sale_price = vehicle.sale_price or (vehicle.rental_price_per_day * Decimal(random.randint(500, 5000)))
        
        sale_date = random_date_aware(60, 0)
        delivery_date = random_date_future(1, 30) if random.random() < 0.5 else None
        
        sale = Sale.objects.create(
            user=user,
            vehicle=vehicle,
            agent=random.choice(users['agents']) if random.random() < 0.5 else None,
            sale_price=sale_price,
            tax=sale_price * Decimal('0.19'),
            discount=Decimal(random.randint(0, 20)) / 100 * sale_price if random.random() < 0.3 else 0,
            status=random.choice(statuses),
            payment_method=random.choice(['Carte', 'Espèces', 'Virement']),
            is_paid=random.random() < 0.7,
            contract_signed=random.random() < 0.9,
            notes=fake.sentence(nb_words=5) if random.random() < 0.3 else '',
            sale_date=sale_date,
            delivery_date=delivery_date,
            created_at=random_date_aware(90, 0)
        )
        
        # Calculer le prix total
        sale.total_price = sale.sale_price + sale.tax - sale.discount
        sale.save()
        
        # Mettre à jour les statistiques
        user.total_purchases += 1
        user.save()
        
        if sale.status == 'completed':
            vehicle.status = 'sold'
            vehicle.is_available_for_rent = False
            vehicle.is_available_for_sale = False
            vehicle.save()
        
        sales.append(sale)
    
    print(f"  ✓ {len(sales)} ventes créées")
    return sales


def seed_service_requests(users, vehicles, rentals, count=15):
    """Crée des demandes de service"""
    print(f"Création de {count} demandes de service...")
    
    services = []
    service_types = ['maintenance', 'repair', 'inspection', 'diagnostic', 
                    'oil_change', 'tire_change', 'brake_service', 'cleaning']
    statuses = ['pending', 'scheduled', 'in_progress', 'completed', 'cancelled']
    priorities = ['low', 'normal', 'high', 'urgent']
    
    for i in range(count):
        user = random.choice(users['clients'])
        vehicle = random.choice(vehicles)
        rental = random.choice(rentals) if rentals and random.random() < 0.3 else None
        
        created_at = random_date_aware(60, 0)
        scheduled_date = random_date_future(1, 30) if random.random() < 0.6 else None
        
        service = ServiceRequest.objects.create(
            user=user,
            vehicle=vehicle,
            rental=rental,
            service_type=random.choice(service_types),
            description=fake.sentence(nb_words=10),
            priority=random.choice(priorities),
            status=random.choice(statuses),
            scheduled_date=scheduled_date,
            estimated_cost=Decimal(random.randint(5000, 50000)) / 100 if random.random() < 0.5 else None,
            actual_cost=Decimal(random.randint(5000, 50000)) / 100 if random.random() < 0.4 else None,
            technician_notes=fake.sentence(nb_words=8) if random.random() < 0.5 else '',
            user_notes=fake.sentence(nb_words=5) if random.random() < 0.3 else '',
            created_at=created_at
        )
        
        if service.status == 'completed':
            service.completed_date = random_date_between(created_at, timezone.now())
            service.save()
        
        services.append(service)
    
    print(f"  ✓ {len(services)} demandes de service créées")
    return services


def seed_reviews(users, vehicles, rentals, count=25):
    """Crée des avis"""
    print(f"Création de {count} avis...")
    
    reviews = []
    
    for i in range(count):
        user = random.choice(users['clients'])
        vehicle = random.choice(vehicles)
        rental = random.choice(rentals) if rentals and random.random() < 0.4 else None
        
        if Review.objects.filter(user=user, vehicle=vehicle).exists():
            continue
        
        created_at = random_date_aware(60, 0)
        
        review = Review.objects.create(
            user=user,
            vehicle=vehicle,
            rental=rental,
            rating=random.randint(1, 5),
            comment=fake.sentence(nb_words=12) if random.random() < 0.8 else '',
            is_approved=random.random() < 0.8,
            created_at=created_at
        )
        
        if review.is_approved:
            from django.db import models
            avg_rating = vehicle.reviews.filter(is_approved=True).aggregate(
                avg=models.Avg('rating')
            )['avg'] or 0
            vehicle.rating = avg_rating
            vehicle.save()
        
        # Réponse admin
        if review.is_approved and random.random() < 0.3:
            review.reply = fake.sentence(nb_words=8)
            review.reply_date = random_date_between(created_at, timezone.now())
            review.save()
        
        reviews.append(review)
    
    print(f"  ✓ {len(reviews)} avis créés")
    return reviews


def seed_notifications(users, count=30):
    """Crée des notifications"""
    print(f"Création de {count} notifications...")
    
    notifications = []
    types = ['account', 'rental', 'sale', 'service', 'payment', 'promotion', 'system', 'reminder']
    
    for i in range(count):
        user = random.choice(users['clients'])
        
        created_at = random_date_aware(30, 0)
        sent_at = random_date_between(created_at, timezone.now()) if random.random() < 0.8 else None
        read_at = random_date_between(sent_at, timezone.now()) if sent_at and random.random() < 0.4 else None
        
        notification = Notification.objects.create(
            user=user,
            type=random.choice(types),
            title=fake.sentence(nb_words=4),
            message=fake.sentence(nb_words=15),
            link=fake.url() if random.random() < 0.3 else '',
            data={'key': 'value'} if random.random() < 0.2 else {},
            is_read=bool(read_at),
            is_sent=bool(sent_at),
            sent_at=sent_at,
            read_at=read_at,
            created_at=created_at
        )
        notifications.append(notification)
    
    print(f"  ✓ {len(notifications)} notifications créées")
    return notifications


def seed_activity_logs(users, count=50):
    """Crée des journaux d'activité"""
    print(f"Création de {count} journaux d'activité...")
    
    actions = ['login', 'logout', 'view', 'create', 'update', 'delete', 'rental', 'sale', 'payment']
    models_list = ['User', 'Vehicle', 'Rental', 'Sale', 'ServiceRequest', 'Review', 'Notification']
    
    activities = []
    all_users = [users['admin']] + users['agents'] + users['clients']
    
    for i in range(count):
        user = random.choice(all_users)
        
        activity = ActivityLog.objects.create(
            user=user,
            action=random.choice(actions),
            model_name=random.choice(models_list),
            object_id=random.randint(1, 100),
            object_repr=fake.sentence(nb_words=3),
            data={'info': fake.sentence(nb_words=5)} if random.random() < 0.3 else {},
            ip_address=fake.ipv4(),
            user_agent=fake.user_agent(),
            created_at=random_date_aware(30, 0)
        )
        activities.append(activity)
    
    print(f"  ✓ {len(activities)} journaux d'activité créés")
    return activities


# ============================================================================
# MAIN
# ============================================================================

def main():
    """Fonction principale de seeding"""
    print("\n" + "="*60)
    print("🌱 SEEDING DE LA BASE DE DONNÉES")
    print("="*60 + "\n")
    
    try:
        # Création des données
        print("🚀 Début du seeding...\n")
        
        # 1. Utilisateurs
        users = seed_users(count=20)
        
        # 2. Marques
        brands = seed_brands()
        
        # 3. Catégories
        categories = seed_categories()
        
        # 4. Modèles de véhicules
        vehicle_models = seed_vehicle_models(brands, categories)
        
        # 5. Véhicules
        vehicles = seed_vehicles(vehicle_models, count=50)
        
        # 6. Locations
        rentals = seed_rentals(users, vehicles, count=30)
        
        # 7. Ventes
        sales = seed_sales(users, vehicles, count=10)
        
        # 8. Demandes de service
        services = seed_service_requests(users, vehicles, rentals, count=15)
        
        # 9. Avis
        reviews = seed_reviews(users, vehicles, rentals, count=25)
        
        # 10. Notifications
        notifications = seed_notifications(users, count=30)
        
        # 11. Journaux d'activité
        activities = seed_activity_logs(users, count=50)
        
        # Résumé
        print("\n" + "="*60)
        print("✅ SEEDING TERMINÉ AVEC SUCCÈS !")
        print("="*60)
        print(f"\n📊 RÉSUMÉ DES DONNÉES CRÉÉES:")
        print(f"  👤 Utilisateurs: {User.objects.count()}")
        print(f"  🏭 Marques: {Brand.objects.count()}")
        print(f"  📁 Catégories: {Category.objects.count()}")
        print(f"  🚗 Modèles: {VehicleModel.objects.count()}")
        print(f"  🚙 Véhicules: {Vehicle.objects.count()}")
        print(f"  📋 Locations: {Rental.objects.count()}")
        print(f"  💰 Ventes: {Sale.objects.count()}")
        print(f"  🔧 Services: {ServiceRequest.objects.count()}")
        print(f"  ⭐ Avis: {Review.objects.count()}")
        print(f"  🔔 Notifications: {Notification.objects.count()}")
        print(f"  📝 Activités: {ActivityLog.objects.count()}")
        
        print("\n🔑 IDENTIFIANTS DE CONNEXION:")
        print("  Admin: admin@vehiclemanagement.com / admin123")
        print("  Agent: agent1@vehiclemanagement.com / agent123")
        print("  Client: (username) / client123")
        
        print("\n✨ Seeding terminé avec succès !")
        
    except Exception as e:
        print(f"\n❌ ERREUR lors du seeding: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()


# ============================================================
# ✅ SEEDING TERMINÉ AVEC SUCCÈS !
# ============================================================

# 📊 RÉSUMÉ DES DONNÉES CRÉÉES:
#   👤 Utilisateurs: 44
#   🏭 Marques: 15
#   📁 Catégories: 8
#   🚗 Modèles: 109
#   🚙 Véhicules: 100
#   📋 Locations: 23
#   💰 Ventes: 20
#   🔧 Services: 18
#   ⭐ Avis: 25
#   🔔 Notifications: 30
#   📝 Activités: 50

# 🔑 IDENTIFIANTS DE CONNEXION:
#   Admin: admin@vehiclemanagement.com / admin123
#   Agent: agent1@vehiclemanagement.com / agent123
#   Client: (username) / client123