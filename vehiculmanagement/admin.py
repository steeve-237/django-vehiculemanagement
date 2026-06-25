"""
Administration Django
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _

from .models import (
    User, Brand, Category, VehicleModel, Vehicle,
    Rental, Sale, ServiceRequest, Notification, Review,
    RentalHistory, ActivityLog
)


@admin.register(User)
class UserAdmin(UserAdmin):
    """Administration des utilisateurs"""
    
    list_display = [
        'username', 'phone', 'email', 'first_name', 'last_name',
        'user_type', 'is_verified', 'is_active', 'is_staff'
    ]
    list_filter = [
        'user_type', 'is_verified', 'is_active', 'is_staff',
        'is_superuser', 'date_joined'
    ]
    search_fields = ['username', 'email', 'first_name', 'last_name', 'phone']
    ordering = ['-date_joined']
    
    fieldsets = (
        (None, {'fields': ('username', 'password')}),
        (_('Informations personnelles'), {
            'fields': (
                'first_name', 'last_name', 'email', 'phone',
                'address', 'city', 'country'
            )
        }),
        (_('Documents'), {
            'fields': ('profile_picture', 'driver_license', 'identity_card')
        }),
        (_('Type et vérification'), {
            'fields': ('user_type', 'is_verified', 'verification_code')
        }),
        (_('Statistiques'), {
            'fields': ('total_rentals', 'total_purchases', 'total_spent', 'rating')
        }),
        (_('Préférences'), {
            'fields': ('language', 'email_notifications', 'sms_notifications')
        }),
        (_('Permissions'), {
            'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions')
        }),
        (_('Dates'), {
            'fields': ('last_login', 'date_joined', 'last_activity', 'created_at', 'updated_at')
        }),
    )
    readonly_fields = ('last_login', 'date_joined', 'last_activity', 'created_at', 'updated_at')
    
    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'email', 'password1', 'password2', 'user_type'),
        }),
    )


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    """Administration des marques"""
    
    list_display = ['name', 'country', 'created_at']
    list_filter = ['country', 'created_at']
    search_fields = ['name', 'country', 'description']
    ordering = ['name']
    prepopulated_fields = {}  # Pas de slug pour Brand


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Administration des catégories"""
    
    list_display = ['name', 'slug', 'parent', 'is_active', 'order']
    list_filter = ['is_active', 'parent', 'created_at']
    search_fields = ['name', 'slug', 'description']
    ordering = ['order', 'name']
    prepopulated_fields = {'slug': ('name',)}


@admin.register(VehicleModel)
class VehicleModelAdmin(admin.ModelAdmin):
    """Administration des modèles de véhicules"""
    
    list_display = ['name', 'brand', 'category', 'year', 'fuel_type']
    list_filter = ['brand', 'category', 'year', 'fuel_type', 'created_at']
    search_fields = ['name', 'brand__name', 'engine_size']
    ordering = ['brand', '-year', 'name']


@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    """Administration des véhicules"""
    
    list_display = [
        'license_plate', 'full_name', 'status', 'fuel_type',
        'rental_price_per_day', 'is_active', 'is_featured'
    ]
    list_filter = [
        'status', 'fuel_type', 'transmission', 'is_active',
        'is_featured', 'created_at', 'model__brand'
    ]
    search_fields = [
        'license_plate', 'model__name', 'model__brand__name',
        'color', 'location', 'description'
    ]
    ordering = ['-created_at']
    
    def full_name(self, obj):
        return obj.full_name
    full_name.short_description = 'Véhicule'


@admin.register(Rental)
class RentalAdmin(admin.ModelAdmin):
    """Administration des locations"""
    
    list_display = [
        'id', 'user', 'vehicle', 'status', 'start_date',
        'end_date', 'total_price', 'is_paid'
    ]
    list_filter = [
        'status', 'is_paid', 'deposit_paid', 'start_date',
        'created_at', 'user__user_type'
    ]
    search_fields = [
        'user__username', 'user__email', 'vehicle__license_plate',
        'pickup_location', 'return_location', 'payment_reference'
    ]
    ordering = ['-created_at']
    filter_horizontal = []
    readonly_fields = ['subtotal', 'tax', 'total_price', 'days']


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    """Administration des ventes"""
    
    list_display = [
        'id', 'user', 'vehicle', 'status', 'sale_price',
        'total_price', 'is_paid', 'sale_date'
    ]
    list_filter = [
        'status', 'is_paid', 'contract_signed', 'sale_date',
        'created_at'
    ]
    search_fields = [
        'user__username', 'user__email', 'vehicle__license_plate',
        'payment_reference', 'notes'
    ]
    ordering = ['-created_at']
    readonly_fields = ['total_price', 'sale_date']


@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    """Administration des demandes de service"""
    
    list_display = [
        'id', 'user', 'vehicle', 'service_type', 'status',
        'priority', 'scheduled_date'
    ]
    list_filter = [
        'service_type', 'status', 'priority', 'scheduled_date',
        'created_at'
    ]
    search_fields = [
        'user__username', 'user__email', 'vehicle__license_plate',
        'description', 'technician_notes'
    ]
    ordering = ['-created_at']


@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Administration des notifications"""
    
    list_display = ['id', 'user', 'type', 'title', 'is_read', 'is_sent', 'created_at']
    list_filter = ['type', 'is_read', 'is_sent', 'created_at']
    search_fields = ['title', 'message', 'user__username']
    ordering = ['-created_at']


@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Administration des avis"""
    
    list_display = ['id', 'user', 'vehicle', 'rating', 'is_approved', 'created_at']
    list_filter = ['rating', 'is_approved', 'created_at']
    search_fields = ['comment', 'reply', 'user__username']
    ordering = ['-created_at']


@admin.register(RentalHistory)
class RentalHistoryAdmin(admin.ModelAdmin):
    """Administration de l'historique des locations"""
    
    list_display = ['id', 'rental', 'status', 'changed_by', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['rental__user__username', 'rental__vehicle__license_plate', 'notes']
    ordering = ['-created_at']


@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    """Administration du journal d'activité"""
    
    list_display = ['id', 'user', 'action', 'model_name', 'object_repr', 'created_at']
    list_filter = ['action', 'model_name', 'created_at']
    search_fields = ['user__username', 'object_repr', 'ip_address']
    ordering = ['-created_at']