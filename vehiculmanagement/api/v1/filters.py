# vehiculmanagement/api/v1/filters.py
"""
Filtres pour l'API v1
"""

from django_filters import rest_framework as filters
from django.db.models import Q
from django.utils import timezone

from vehiculmanagement.constants import RequestStatus, RequestType
from ...models import (
    ClientRequest, User, Brand, Category, VehicleModel, Vehicle, 
    Rental, Sale, ServiceRequest, Notification, Review
)


# ============================================================================
# 1. FILTRES UTILISATEURS
# ============================================================================

class UserFilter(filters.FilterSet):
    """Filtres pour les utilisateurs"""
    
    username = filters.CharFilter(lookup_expr='icontains')
    email = filters.CharFilter(lookup_expr='icontains')
    first_name = filters.CharFilter(lookup_expr='icontains')
    last_name = filters.CharFilter(lookup_expr='icontains')
    phone = filters.CharFilter(lookup_expr='icontains')
    user_type = filters.ChoiceFilter(choices=User.USER_TYPES)
    is_verified = filters.BooleanFilter()
    is_active = filters.BooleanFilter()
    is_staff = filters.BooleanFilter()
    created_after = filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = User
        fields = {
            'username': ['exact', 'icontains'],
            'email': ['exact', 'icontains'],
            'first_name': ['exact', 'icontains'],
            'last_name': ['exact', 'icontains'],
            'user_type': ['exact'],
            'is_verified': ['exact'],
            'is_active': ['exact'],
            'total_rentals': ['gte', 'lte'],
            'total_spent': ['gte', 'lte'],
            'rating': ['gte', 'lte'],
            'created_at': ['gte', 'lte'],
        }
    
    def filter_search(self, queryset, name, value):
        """Recherche multiple"""
        return queryset.filter(
            Q(username__icontains=value) |
            Q(email__icontains=value) |
            Q(first_name__icontains=value) |
            Q(last_name__icontains=value) |
            Q(phone__icontains=value)
        )


# ============================================================================
# 2. FILTRES MARQUES
# ============================================================================

class BrandFilter(filters.FilterSet):
    """Filtres pour les marques"""
    
    name = filters.CharFilter(lookup_expr='icontains')
    country = filters.CharFilter(lookup_expr='icontains')
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = Brand
        fields = {
            'name': ['exact', 'icontains'],
            'country': ['exact', 'icontains'],
            'created_at': ['gte', 'lte'],
        }
    
    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value) |
            Q(country__icontains=value) |
            Q(description__icontains=value)
        )


# ============================================================================
# 3. FILTRES CATÉGORIES
# ============================================================================

class CategoryFilter(filters.FilterSet):
    """Filtres pour les catégories"""
    
    name = filters.CharFilter(lookup_expr='icontains')
    slug = filters.CharFilter(lookup_expr='icontains')
    is_active = filters.BooleanFilter()
    parent = filters.NumberFilter(field_name='parent_id')
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = Category
        fields = {
            'name': ['exact', 'icontains'],
            'slug': ['exact', 'icontains'],
            'is_active': ['exact'],
            'parent': ['exact', 'isnull'],
            'order': ['exact', 'gte', 'lte'],
            'created_at': ['gte', 'lte'],
        }
    
    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value) |
            Q(slug__icontains=value) |
            Q(description__icontains=value)
        )


# ============================================================================
# 4. FILTRES MODÈLES DE VÉHICULES
# ============================================================================

class VehicleModelFilter(filters.FilterSet):
    """Filtres pour les modèles de véhicules"""
    
    brand = filters.NumberFilter(field_name='brand_id')
    brand_name = filters.CharFilter(field_name='brand__name', lookup_expr='icontains')
    category = filters.NumberFilter(field_name='category_id')
    name = filters.CharFilter(lookup_expr='icontains')
    year_min = filters.NumberFilter(field_name='year', lookup_expr='gte')
    year_max = filters.NumberFilter(field_name='year', lookup_expr='lte')
    fuel_type = filters.CharFilter(lookup_expr='icontains')
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = VehicleModel
        fields = {
            'brand': ['exact'],
            'category': ['exact', 'isnull'],
            'name': ['exact', 'icontains'],
            'year': ['exact', 'gte', 'lte'],
            'fuel_type': ['exact', 'icontains'],
            'engine_size': ['exact', 'icontains'],
            'horsepower': ['gte', 'lte'],
            'created_at': ['gte', 'lte'],
        }
    
    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(name__icontains=value) |
            Q(brand__name__icontains=value) |
            Q(engine_size__icontains=value) |
            Q(fuel_type__icontains=value)
        )


# ============================================================================
# 5. FILTRES VÉHICULES
# ============================================================================

class VehicleFilter(filters.FilterSet):
    """Filtres pour les véhicules"""
    
    # Marque et modèle
    brand = filters.NumberFilter(field_name='model__brand_id')
    brand_name = filters.CharFilter(field_name='model__brand__name', lookup_expr='icontains')
    model = filters.NumberFilter(field_name='model_id')
    model_name = filters.CharFilter(field_name='model__name', lookup_expr='icontains')
    category = filters.NumberFilter(field_name='model__category_id')
    
    # Caractéristiques
    color = filters.CharFilter(lookup_expr='icontains')
    fuel_type = filters.ChoiceFilter(choices=Vehicle.FUEL_CHOICES)
    transmission = filters.ChoiceFilter(choices=Vehicle.TRANSMISSION_CHOICES)
    seats_min = filters.NumberFilter(field_name='seats', lookup_expr='gte')
    seats_max = filters.NumberFilter(field_name='seats', lookup_expr='lte')
    mileage_min = filters.NumberFilter(field_name='mileage', lookup_expr='gte')
    mileage_max = filters.NumberFilter(field_name='mileage', lookup_expr='lte')
    
    # Prix
    rental_price_min = filters.NumberFilter(field_name='rental_price_per_day', lookup_expr='gte')
    rental_price_max = filters.NumberFilter(field_name='rental_price_per_day', lookup_expr='lte')
    sale_price_min = filters.NumberFilter(field_name='sale_price', lookup_expr='gte')
    sale_price_max = filters.NumberFilter(field_name='sale_price', lookup_expr='lte')
    
    # Statut
    status = filters.ChoiceFilter(choices=Vehicle.STATUS_CHOICES)
    is_available_for_rent = filters.BooleanFilter()
    is_available_for_sale = filters.BooleanFilter()
    is_active = filters.BooleanFilter()
    is_featured = filters.BooleanFilter()
    
    # Location
    location = filters.CharFilter(lookup_expr='icontains')
    
    # Disponibilité
    available_from = filters.DateTimeFilter(method='filter_available_from')
    available_to = filters.DateTimeFilter(method='filter_available_to')
    
    # Recherche
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = Vehicle
        fields = {
            'model': ['exact'],
            'color': ['exact', 'icontains'],
            'fuel_type': ['exact'],
            'transmission': ['exact'],
            'seats': ['exact', 'gte', 'lte'],
            'mileage': ['gte', 'lte'],
            'rental_price_per_day': ['gte', 'lte'],
            'sale_price': ['gte', 'lte', 'isnull'],
            'status': ['exact'],
            'is_available_for_rent': ['exact'],
            'is_available_for_sale': ['exact'],
            'is_active': ['exact'],
            'is_featured': ['exact'],
            'location': ['exact', 'icontains'],
            'created_at': ['gte', 'lte'],
            'rating': ['gte', 'lte'],
        }
    
    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(license_plate__icontains=value) |
            Q(model__name__icontains=value) |
            Q(model__brand__name__icontains=value) |
            Q(color__icontains=value) |
            Q(location__icontains=value) |
            Q(description__icontains=value)
        )
    
    def filter_available_from(self, queryset, name, value):
        """Filtre les véhicules disponibles à partir d'une date"""
        from ...models import Rental
        rented_vehicles = Rental.objects.filter(
            status__in=['confirmed', 'ongoing'],
            start_date__lt=value,
            end_date__gt=value
        ).values_list('vehicle_id', flat=True)
        return queryset.exclude(id__in=rented_vehicles)
    
    def filter_available_to(self, queryset, name, value):
        """Filtre les véhicules disponibles jusqu'à une date"""
        from ...models import Rental
        rented_vehicles = Rental.objects.filter(
            status__in=['confirmed', 'ongoing'],
            start_date__lt=value,
            end_date__gt=value
        ).values_list('vehicle_id', flat=True)
        return queryset.exclude(id__in=rented_vehicles)


# ============================================================================
# 6. FILTRES LOCATIONS
# ============================================================================

class RentalFilter(filters.FilterSet):
    """Filtres pour les locations"""
    
    user = filters.NumberFilter(field_name='user_id')
    user_name = filters.CharFilter(method='filter_user_name')
    vehicle = filters.NumberFilter(field_name='vehicle_id')
    vehicle_name = filters.CharFilter(method='filter_vehicle_name')
    agent = filters.NumberFilter(field_name='agent_id')
    
    status = filters.ChoiceFilter(choices=Rental.STATUS_CHOICES)
    is_paid = filters.BooleanFilter()
    deposit_paid = filters.BooleanFilter()
    deposit_refunded = filters.BooleanFilter()
    
    start_date_from = filters.DateTimeFilter(field_name='start_date', lookup_expr='gte')
    start_date_to = filters.DateTimeFilter(field_name='start_date', lookup_expr='lte')
    end_date_from = filters.DateTimeFilter(field_name='end_date', lookup_expr='gte')
    end_date_to = filters.DateTimeFilter(field_name='end_date', lookup_expr='lte')
    
    price_min = filters.NumberFilter(field_name='total_price', lookup_expr='gte')
    price_max = filters.NumberFilter(field_name='total_price', lookup_expr='lte')
    days_min = filters.NumberFilter(field_name='days', lookup_expr='gte')
    days_max = filters.NumberFilter(field_name='days', lookup_expr='lte')
    
    is_overdue = filters.BooleanFilter(method='filter_is_overdue')
    
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = Rental
        fields = {
            'user': ['exact'],
            'vehicle': ['exact'],
            'agent': ['exact', 'isnull'],
            'status': ['exact'],
            'is_paid': ['exact'],
            'deposit_paid': ['exact'],
            'deposit_refunded': ['exact'],
            'start_date': ['gte', 'lte'],
            'end_date': ['gte', 'lte'],
            'total_price': ['gte', 'lte'],
            'days': ['gte', 'lte'],
            'created_at': ['gte', 'lte'],
        }
    
    def filter_user_name(self, queryset, name, value):
        return queryset.filter(
            Q(user__first_name__icontains=value) |
            Q(user__last_name__icontains=value) |
            Q(user__username__icontains=value)
        )
    
    def filter_vehicle_name(self, queryset, name, value):
        return queryset.filter(
            Q(vehicle__model__name__icontains=value) |
            Q(vehicle__model__brand__name__icontains=value) |
            Q(vehicle__license_plate__icontains=value)
        )
    
    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(user__first_name__icontains=value) |
            Q(user__last_name__icontains=value) |
            Q(user__username__icontains=value) |
            Q(vehicle__license_plate__icontains=value) |
            Q(vehicle__model__name__icontains=value) |
            Q(vehicle__model__brand__name__icontains=value) |
            Q(pickup_location__icontains=value) |
            Q(return_location__icontains=value) |
            Q(payment_reference__icontains=value)
        )
    
    def filter_is_overdue(self, queryset, name, value):
        if value:
            return queryset.filter(
                status='ongoing',
                end_date__lt=timezone.now()
            )
        return queryset


# ============================================================================
# 7. FILTRES VENTES
# ============================================================================

class SaleFilter(filters.FilterSet):
    """Filtres pour les ventes"""
    
    user = filters.NumberFilter(field_name='user_id')
    user_name = filters.CharFilter(method='filter_user_name')
    vehicle = filters.NumberFilter(field_name='vehicle_id')
    vehicle_name = filters.CharFilter(method='filter_vehicle_name')
    agent = filters.NumberFilter(field_name='agent_id')
    
    status = filters.ChoiceFilter(choices=Sale.STATUS_CHOICES)
    is_paid = filters.BooleanFilter()
    contract_signed = filters.BooleanFilter()
    
    price_min = filters.NumberFilter(field_name='total_price', lookup_expr='gte')
    price_max = filters.NumberFilter(field_name='total_price', lookup_expr='lte')
    
    sale_date_from = filters.DateTimeFilter(field_name='sale_date', lookup_expr='gte')
    sale_date_to = filters.DateTimeFilter(field_name='sale_date', lookup_expr='lte')
    delivery_date_from = filters.DateTimeFilter(field_name='delivery_date', lookup_expr='gte')
    delivery_date_to = filters.DateTimeFilter(field_name='delivery_date', lookup_expr='lte')
    
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = Sale
        fields = {
            'user': ['exact'],
            'vehicle': ['exact'],
            'agent': ['exact', 'isnull'],
            'status': ['exact'],
            'is_paid': ['exact'],
            'contract_signed': ['exact'],
            'sale_price': ['gte', 'lte'],
            'total_price': ['gte', 'lte'],
            'sale_date': ['gte', 'lte'],
            'delivery_date': ['gte', 'lte', 'isnull'],
            'created_at': ['gte', 'lte'],
        }
    
    def filter_user_name(self, queryset, name, value):
        return queryset.filter(
            Q(user__first_name__icontains=value) |
            Q(user__last_name__icontains=value) |
            Q(user__username__icontains=value)
        )
    
    def filter_vehicle_name(self, queryset, name, value):
        return queryset.filter(
            Q(vehicle__model__name__icontains=value) |
            Q(vehicle__model__brand__name__icontains=value) |
            Q(vehicle__license_plate__icontains=value)
        )
    
    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(user__first_name__icontains=value) |
            Q(user__last_name__icontains=value) |
            Q(user__username__icontains=value) |
            Q(vehicle__license_plate__icontains=value) |
            Q(vehicle__model__name__icontains=value) |
            Q(vehicle__model__brand__name__icontains=value) |
            Q(payment_reference__icontains=value) |
            Q(notes__icontains=value)
        )


# ============================================================================
# 8. FILTRES DEMANDES DE SERVICE
# ============================================================================

class ServiceRequestFilter(filters.FilterSet):
    """Filtres pour les demandes de service"""
    
    user = filters.NumberFilter(field_name='user_id')
    user_name = filters.CharFilter(method='filter_user_name')
    vehicle = filters.NumberFilter(field_name='vehicle_id')
    vehicle_name = filters.CharFilter(method='filter_vehicle_name')
    rental = filters.NumberFilter(field_name='rental_id')
    
    service_type = filters.ChoiceFilter(choices=ServiceRequest.SERVICE_TYPES)
    status = filters.ChoiceFilter(choices=ServiceRequest.STATUS_CHOICES)
    priority = filters.ChoiceFilter(choices=ServiceRequest.PRIORITY_CHOICES)
    
    scheduled_date_from = filters.DateTimeFilter(field_name='scheduled_date', lookup_expr='gte')
    scheduled_date_to = filters.DateTimeFilter(field_name='scheduled_date', lookup_expr='lte')
    
    cost_min = filters.NumberFilter(field_name='actual_cost', lookup_expr='gte')
    cost_max = filters.NumberFilter(field_name='actual_cost', lookup_expr='lte')
    
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = ServiceRequest
        fields = {
            'user': ['exact'],
            'vehicle': ['exact'],
            'rental': ['exact', 'isnull'],
            'service_type': ['exact'],
            'status': ['exact'],
            'priority': ['exact'],
            'scheduled_date': ['gte', 'lte', 'isnull'],
            'completed_date': ['gte', 'lte', 'isnull'],
            'estimated_cost': ['gte', 'lte', 'isnull'],
            'actual_cost': ['gte', 'lte', 'isnull'],
            'created_at': ['gte', 'lte'],
        }
    
    def filter_user_name(self, queryset, name, value):
        return queryset.filter(
            Q(user__first_name__icontains=value) |
            Q(user__last_name__icontains=value) |
            Q(user__username__icontains=value)
        )
    
    def filter_vehicle_name(self, queryset, name, value):
        return queryset.filter(
            Q(vehicle__model__name__icontains=value) |
            Q(vehicle__model__brand__name__icontains=value) |
            Q(vehicle__license_plate__icontains=value)
        )
    
    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(description__icontains=value) |
            Q(technician_notes__icontains=value) |
            Q(user__first_name__icontains=value) |
            Q(user__last_name__icontains=value) |
            Q(user__username__icontains=value) |
            Q(vehicle__license_plate__icontains=value)
        )


# ============================================================================
# 9. FILTRES AVIS
# ============================================================================

class ReviewFilter(filters.FilterSet):
    """Filtres pour les avis"""
    
    user = filters.NumberFilter(field_name='user_id')
    user_name = filters.CharFilter(method='filter_user_name')
    vehicle = filters.NumberFilter(field_name='vehicle_id')
    vehicle_name = filters.CharFilter(method='filter_vehicle_name')
    rental = filters.NumberFilter(field_name='rental_id')
    
    rating = filters.NumberFilter()
    rating_min = filters.NumberFilter(field_name='rating', lookup_expr='gte')
    rating_max = filters.NumberFilter(field_name='rating', lookup_expr='lte')
    is_approved = filters.BooleanFilter()
    
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = Review
        fields = {
            'user': ['exact'],
            'vehicle': ['exact'],
            'rental': ['exact', 'isnull'],
            'rating': ['exact', 'gte', 'lte'],
            'is_approved': ['exact'],
            'created_at': ['gte', 'lte'],
        }
    
    def filter_user_name(self, queryset, name, value):
        return queryset.filter(
            Q(user__first_name__icontains=value) |
            Q(user__last_name__icontains=value) |
            Q(user__username__icontains=value)
        )
    
    def filter_vehicle_name(self, queryset, name, value):
        return queryset.filter(
            Q(vehicle__model__name__icontains=value) |
            Q(vehicle__model__brand__name__icontains=value) |
            Q(vehicle__license_plate__icontains=value)
        )
    
    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(comment__icontains=value) |
            Q(reply__icontains=value) |
            Q(user__first_name__icontains=value) |
            Q(user__last_name__icontains=value) |
            Q(user__username__icontains=value)
        )


# ============================================================================
# 10. FILTRES NOTIFICATIONS
# ============================================================================

class NotificationFilter(filters.FilterSet):
    """Filtres pour les notifications"""
    
    user = filters.NumberFilter(field_name='user_id')
    type = filters.ChoiceFilter(choices=Notification.TYPES)
    is_read = filters.BooleanFilter()
    is_sent = filters.BooleanFilter()
    
    created_after = filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = Notification
        fields = {
            'user': ['exact'],
            'type': ['exact'],
            'is_read': ['exact'],
            'is_sent': ['exact'],
            'sent_at': ['gte', 'lte', 'isnull'],
            'read_at': ['gte', 'lte', 'isnull'],
            'created_at': ['gte', 'lte'],
        }
    
    def filter_search(self, queryset, name, value):
        return queryset.filter(
            Q(title__icontains=value) |
            Q(message__icontains=value) |
            Q(user__first_name__icontains=value) |
            Q(user__last_name__icontains=value) |
            Q(user__username__icontains=value)
        )


# ============================================================================
# 11. FILTRES DEMANDES CLIENTS
# ============================================================================

class ClientRequestFilter(filters.FilterSet):
    """Filtres pour les demandes clients"""
    
    # Filtres de base
    request_type = filters.ChoiceFilter(choices=RequestType.choices)
    status = filters.ChoiceFilter(choices=RequestStatus.choices)
    
    # Filtres par utilisateur
    user = filters.NumberFilter(field_name='user_id')
    user_name = filters.CharFilter(method='filter_user_name')
    
    # Filtres par véhicule
    vehicle = filters.NumberFilter(field_name='vehicle_id')
    vehicle_name = filters.CharFilter(method='filter_vehicle_name')
    
    # Filtres par agent
    agent = filters.NumberFilter(field_name='agent_id')
    agent_name = filters.CharFilter(method='filter_agent_name')
    
    # Filtres de date
    created_after = filters.DateTimeFilter(field_name='created_at', lookup_expr='gte')
    created_before = filters.DateTimeFilter(field_name='created_at', lookup_expr='lte')
    
    # Recherche
    search = filters.CharFilter(method='filter_search')
    
    class Meta:
        model = ClientRequest
        fields = {
            'request_type': ['exact'],
            'status': ['exact'],
            'user': ['exact'],
            'vehicle': ['exact'],
            'agent': ['exact', 'isnull'],
            'created_at': ['gte', 'lte'],
            'full_name': ['icontains'],
            'phone': ['icontains'],
            'email': ['icontains'],
            'identity_number': ['icontains'],
        }
    
    def filter_user_name(self, queryset, name, value):
        """Filtre par nom d'utilisateur"""
        return queryset.filter(
            Q(user__first_name__icontains=value) |
            Q(user__last_name__icontains=value) |
            Q(user__username__icontains=value)
        )
    
    def filter_vehicle_name(self, queryset, name, value):
        """Filtre par nom de véhicule"""
        return queryset.filter(
            Q(vehicle__model__name__icontains=value) |
            Q(vehicle__model__brand__name__icontains=value) |
            Q(vehicle__license_plate__icontains=value)
        )
    
    def filter_agent_name(self, queryset, name, value):
        """Filtre par nom d'agent"""
        return queryset.filter(
            Q(agent__first_name__icontains=value) |
            Q(agent__last_name__icontains=value) |
            Q(agent__username__icontains=value)
        )
    
    def filter_search(self, queryset, name, value):
        """Recherche globale"""
        return queryset.filter(
            Q(full_name__icontains=value) |
            Q(phone__icontains=value) |
            Q(email__icontains=value) |
            Q(identity_number__icontains=value) |
            Q(address__icontains=value) |
            Q(vehicle__model__name__icontains=value) |
            Q(vehicle__model__brand__name__icontains=value) |
            Q(vehicle__license_plate__icontains=value)
        )