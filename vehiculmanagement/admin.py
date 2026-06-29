# vehiculmanagement/admin.py
"""
Administration Django
Configuration complète de l'interface d'administration
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from django.utils.translation import gettext_lazy as _
from django.utils.html import format_html

from .models import (
    User, Brand, Category, VehicleModel, Vehicle,
    Rental, Sale, ServiceRequest, Notification, Review,
    RentalHistory, ActivityLog,
    ClientRequest, RequestComment, RequestHistory  # ✅ Ajouté
)


# ============================================================================
# 1. ADMIN UTILISATEUR
# ============================================================================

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
    
    def get_queryset(self, request):
        return super().get_queryset(request).select_related()


# ============================================================================
# 2. ADMIN MARQUES
# ============================================================================

@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    """Administration des marques"""
    
    list_display = ['name', 'country', 'vehicle_count', 'created_at']
    list_filter = ['country', 'created_at']
    search_fields = ['name', 'country', 'description']
    ordering = ['name']
    
    def vehicle_count(self, obj):
        count = obj.models.aggregate(models.Count('vehicles'))['vehicles__count'] or 0
        return count
    vehicle_count.short_description = 'Véhicules'


# ============================================================================
# 3. ADMIN CATÉGORIES
# ============================================================================

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Administration des catégories"""
    
    list_display = ['name', 'slug', 'parent', 'is_active', 'order', 'children_count']
    list_filter = ['is_active', 'parent', 'created_at']
    search_fields = ['name', 'slug', 'description']
    ordering = ['order', 'name']
    prepopulated_fields = {'slug': ('name',)}
    
    def children_count(self, obj):
        return obj.children.count()
    children_count.short_description = 'Sous-catégories'


# ============================================================================
# 4. ADMIN MODÈLES DE VÉHICULES
# ============================================================================

@admin.register(VehicleModel)
class VehicleModelAdmin(admin.ModelAdmin):
    """Administration des modèles de véhicules"""
    
    list_display = ['name', 'brand', 'category', 'year', 'fuel_type', 'vehicles_count']
    list_filter = ['brand', 'category', 'year', 'fuel_type', 'created_at']
    search_fields = ['name', 'brand__name', 'engine_size']
    ordering = ['brand', '-year', 'name']
    
    def vehicles_count(self, obj):
        return obj.vehicles.count()
    vehicles_count.short_description = 'Véhicules'


# ============================================================================
# 5. ADMIN VÉHICULES
# ============================================================================

@admin.register(Vehicle)
class VehicleAdmin(admin.ModelAdmin):
    """Administration des véhicules"""
    
    list_display = [
        'license_plate', 'full_name', 'status', 'fuel_type',
        'rental_price_per_day', 'is_active', 'is_featured', 'status_badge'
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
    
    def status_badge(self, obj):
        colors = {
            'available': 'green',
            'rented': 'blue',
            'reserved': 'orange',
            'maintenance': 'red',
            'sold': 'gray',
            'unavailable': 'darkred',
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Statut'


# ============================================================================
# 6. ADMIN LOCATIONS
# ============================================================================

class RentalHistoryInline(admin.TabularInline):
    """Historique des locations en inline"""
    model = RentalHistory
    extra = 0
    fields = ['status', 'changed_by', 'notes', 'created_at']
    readonly_fields = ['created_at']


@admin.register(Rental)
class RentalAdmin(admin.ModelAdmin):
    """Administration des locations"""
    
    list_display = [
        'id', 'user', 'vehicle', 'status', 'start_date',
        'end_date', 'total_price', 'is_paid', 'status_badge'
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
    readonly_fields = ['subtotal', 'tax', 'total_price', 'days']
    inlines = [RentalHistoryInline]
    
    def status_badge(self, obj):
        colors = {
            'pending': 'orange',
            'confirmed': 'blue',
            'ongoing': 'green',
            'completed': 'darkgreen',
            'cancelled': 'red',
            'overdue': 'darkred',
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Statut'


# ============================================================================
# 7. ADMIN VENTES
# ============================================================================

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


# ============================================================================
# 8. ADMIN SERVICES
# ============================================================================

@admin.register(ServiceRequest)
class ServiceRequestAdmin(admin.ModelAdmin):
    """Administration des demandes de service"""
    
    list_display = [
        'id', 'user', 'vehicle', 'service_type', 'status',
        'priority', 'scheduled_date', 'priority_badge'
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
    
    def priority_badge(self, obj):
        colors = {
            'low': 'green',
            'normal': 'blue',
            'high': 'orange',
            'urgent': 'red',
        }
        color = colors.get(obj.priority, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.get_priority_display()
        )
    priority_badge.short_description = 'Priorité'


# ============================================================================
# 9. ADMIN NOTIFICATIONS
# ============================================================================

@admin.register(Notification)
class NotificationAdmin(admin.ModelAdmin):
    """Administration des notifications"""
    
    list_display = ['id', 'user', 'type', 'title', 'is_read', 'is_sent', 'created_at']
    list_filter = ['type', 'is_read', 'is_sent', 'created_at']
    search_fields = ['title', 'message', 'user__username']
    ordering = ['-created_at']


# ============================================================================
# 10. ADMIN AVIS
# ============================================================================

@admin.register(Review)
class ReviewAdmin(admin.ModelAdmin):
    """Administration des avis"""
    
    list_display = ['id', 'user', 'vehicle', 'rating', 'is_approved', 'created_at']
    list_filter = ['rating', 'is_approved', 'created_at']
    search_fields = ['comment', 'reply', 'user__username']
    ordering = ['-created_at']


# ============================================================================
# 11. ADMIN HISTORIQUE LOCATIONS
# ============================================================================

@admin.register(RentalHistory)
class RentalHistoryAdmin(admin.ModelAdmin):
    """Administration de l'historique des locations"""
    
    list_display = ['id', 'rental', 'status', 'changed_by', 'created_at']
    list_filter = ['status', 'created_at']
    search_fields = ['rental__user__username', 'rental__vehicle__license_plate', 'notes']
    ordering = ['-created_at']


# ============================================================================
# 12. ADMIN ACTIVITÉS
# ============================================================================

@admin.register(ActivityLog)
class ActivityLogAdmin(admin.ModelAdmin):
    """Administration du journal d'activité"""
    
    list_display = ['id', 'user_display', 'action', 'model_name', 'object_repr', 'created_at']
    list_filter = ['action', 'model_name', 'created_at']
    search_fields = ['user__username', 'object_repr', 'ip_address']
    ordering = ['-created_at']
    
    def user_display(self, obj):
        return obj.user.full_name if obj.user else 'Système'
    user_display.short_description = 'Utilisateur'
    
    def has_add_permission(self, request):
        return False  # Les logs ne peuvent pas être ajoutés manuellement


# ============================================================================
# 13. ADMIN DEMANDES CLIENTS
# ============================================================================

class RequestCommentInline(admin.TabularInline):
    """Commentaires des demandes en inline"""
    model = RequestComment
    extra = 0
    fields = ['user', 'content', 'is_internal', 'created_at']
    readonly_fields = ['created_at']


class RequestHistoryInline(admin.TabularInline):
    """Historique des demandes en inline"""
    model = RequestHistory
    extra = 0
    fields = ['user', 'status_from', 'status_to', 'comment', 'created_at']
    readonly_fields = ['created_at']


@admin.register(ClientRequest)
class ClientRequestAdmin(admin.ModelAdmin):
    """Administration des demandes clients"""
    
    list_display = [
        'id', 'full_name', 'vehicle', 'request_type', 'status',
        'created_at', 'status_badge'
    ]
    list_filter = [
        'request_type', 'status', 'created_at', 'agent'
    ]
    search_fields = [
        'full_name', 'phone', 'email', 'identity_number',
        'address', 'vehicle__license_plate'
    ]
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'updated_at']
    inlines = [RequestCommentInline, RequestHistoryInline]
    
    def status_badge(self, obj):
        colors = {
            'pending': 'orange',
            'in_review': 'blue',
            'meeting_required': 'purple',
            'approved': 'green',
            'rejected': 'red',
            'completed': 'darkgreen',
        }
        color = colors.get(obj.status, 'gray')
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color, obj.get_status_display()
        )
    status_badge.short_description = 'Statut'


@admin.register(RequestComment)
class RequestCommentAdmin(admin.ModelAdmin):
    """Administration des commentaires de demandes"""
    
    list_display = ['id', 'request', 'user', 'content_preview', 'is_internal', 'created_at']
    list_filter = ['is_internal', 'created_at']
    search_fields = ['content', 'user__username', 'request__full_name']
    ordering = ['-created_at']
    
    def content_preview(self, obj):
        return obj.content[:50] + '...' if len(obj.content) > 50 else obj.content
    content_preview.short_description = 'Contenu'


@admin.register(RequestHistory)
class RequestHistoryAdmin(admin.ModelAdmin):
    """Administration de l'historique des demandes"""
    
    list_display = ['id', 'request', 'user', 'status_from', 'status_to', 'created_at']
    list_filter = ['status_from', 'status_to', 'created_at']
    search_fields = ['request__full_name', 'user__username', 'comment']
    ordering = ['-created_at']


# ============================================================================
# 14. CONFIGURATION DU SITE ADMIN
# ============================================================================

admin.site.site_header = 'VehicleManagement Administration'
admin.site.site_title = 'VehicleManagement Admin'
admin.site.index_title = 'Administration du système de gestion de véhicules'