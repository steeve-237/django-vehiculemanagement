# vehiculmanagement/signals.py
"""
Signaux pour VehicleManagement
Gestion automatique des groupes, permissions, logs, notifications et métriques
Version adaptée pour supporter le seeding et les cas sans utilisateur
"""

import sys
from django.db.models.signals import (
    post_save, pre_save, post_delete, 
    pre_delete, m2m_changed, post_migrate
)
from django.dispatch import receiver
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from django.db import transaction
from decimal import Decimal

from .models import (
    User, Brand, Category, VehicleModel, Vehicle,
    Rental, Sale, ServiceRequest, Notification, Review,
    RentalHistory, ActivityLog
)

# ============================================================
# DÉTECTION DU MODE SEED
# ============================================================

def is_seeding():
    """Vérifie si nous sommes en mode seeding"""
    return 'seed' in sys.argv or 'loaddata' in sys.argv

def get_system_user():
    """Récupère ou crée l'utilisateur système pour les logs"""
    try:
        system_user, created = User.objects.get_or_create(
            username='system',
            defaults={
                'email': 'system@vehicule.com',
                'password': 'system123',
                'first_name': 'System',
                'last_name': 'User',
                'user_type': 'admin',
                'is_staff': True,
                'is_superuser': True,
                'is_verified': True,
                'phone': '+237 600 00 00 00'
            }
        )
        if created:
            from django.contrib.auth.hashers import make_password
            system_user.password = make_password('system123')
            system_user.save()
        return system_user
    except Exception:
        try:
            return User.objects.first() or User.objects.create(
                username='system',
                email='system@vehicule.com',
                password='system123'
            )
        except:
            return None


# ============================================================================
# 1. CRÉATION DES GROUPES ET PERMISSIONS
# ============================================================================

def create_user_groups():
    """Crée les groupes d'utilisateurs avec leurs permissions"""
    
    groups_config = {
        'super_admin': {
            'permissions': 'all',
            'description': 'Accès complet à toutes les fonctionnalités'
        },
        'admin': {
            'permissions': ['manage_users', 'manage_vehicles', 'manage_rentals', 
                           'manage_sales', 'manage_services', 'view_analytics'],
            'description': 'Gestion complète sauf paramètres système'
        },
        'manager': {
            'permissions': ['manage_rentals', 'manage_sales', 'manage_services', 'view_analytics'],
            'description': 'Supervision des opérations'
        },
        'agent': {
            'permissions': ['create_rentals', 'create_sales', 'manage_rentals', 
                           'manage_sales', 'view_vehicles'],
            'description': 'Gestion des locations et ventes'
        },
        'mechanic': {
            'permissions': ['manage_services', 'view_vehicles', 'view_rentals'],
            'description': 'Gestion des services et maintenance'
        },
        'client': {
            'permissions': ['view_vehicles', 'create_rentals', 'create_reviews', 'view_profile'],
            'description': 'Accès client standard'
        },
    }
    
    permission_map = {
        'view_vehicles': [
            ('view', 'vehicle'), ('view', 'vehiclemodel'), 
            ('view', 'brand'), ('view', 'category')
        ],
        'manage_vehicles': [
            ('add', 'vehicle'), ('change', 'vehicle'), ('delete', 'vehicle'), ('view', 'vehicle'),
            ('add', 'vehiclemodel'), ('change', 'vehiclemodel'), ('delete', 'vehiclemodel'), ('view', 'vehiclemodel'),
            ('add', 'brand'), ('change', 'brand'), ('delete', 'brand'), ('view', 'brand'),
            ('add', 'category'), ('change', 'category'), ('delete', 'category'), ('view', 'category'),
        ],
        'view_rentals': [('view', 'rental')],
        'create_rentals': [('add', 'rental'), ('view', 'rental')],
        'manage_rentals': [
            ('add', 'rental'), ('change', 'rental'), ('delete', 'rental'), ('view', 'rental'),
            ('view', 'rentalhistory')
        ],
        'view_sales': [('view', 'sale')],
        'create_sales': [('add', 'sale'), ('view', 'sale')],
        'manage_sales': [
            ('add', 'sale'), ('change', 'sale'), ('delete', 'sale'), ('view', 'sale')
        ],
        'manage_services': [
            ('add', 'servicerequest'), ('change', 'servicerequest'), 
            ('delete', 'servicerequest'), ('view', 'servicerequest')
        ],
        'manage_users': [
            ('view', 'user'), ('add', 'user'), ('change', 'user'), ('delete', 'user')
        ],
        'manage_reviews': [
            ('add', 'review'), ('change', 'review'), ('delete', 'review'), ('view', 'review')
        ],
        'create_reviews': [('add', 'review'), ('view', 'review')],
        'view_analytics': [('view', 'activitylog')],
        'view_profile': [('view', 'user')],
        'manage_notifications': [
            ('add', 'notification'), ('change', 'notification'), 
            ('delete', 'notification'), ('view', 'notification')
        ],
    }
    
    model_map = {
        'vehicle': Vehicle,
        'vehiclemodel': VehicleModel,
        'brand': Brand,
        'category': Category,
        'rental': Rental,
        'rentalhistory': RentalHistory,
        'sale': Sale,
        'servicerequest': ServiceRequest,
        'user': User,
        'review': Review,
        'notification': Notification,
        'activitylog': ActivityLog,
    }
    
    for group_name, config in groups_config.items():
        group, created = Group.objects.get_or_create(name=group_name)
        
        if config['permissions'] == 'all':
            permissions = Permission.objects.all()
        else:
            permissions = []
            for code in config['permissions']:
                if code in permission_map:
                    for action, model_name in permission_map[code]:
                        try:
                            model = model_map.get(model_name)
                            if model:
                                content_type = ContentType.objects.get_for_model(model)
                                perm = Permission.objects.get(
                                    codename=f'{action}_{model_name}',
                                    content_type=content_type
                                )
                                permissions.append(perm)
                        except Permission.DoesNotExist:
                            pass
        
        group.permissions.set(permissions)
        group.save()


# ============================================================================
# 2. FONCTIONS UTILITAIRES
# ============================================================================

def assign_user_group(user, group_name):
    """Assigne un groupe à un utilisateur"""
    try:
        group = Group.objects.get(name=group_name)
        user.groups.clear()
        user.groups.add(group)
        return True
    except Group.DoesNotExist:
        return False


def get_user_group(user):
    """Retourne le groupe d'un utilisateur"""
    groups = user.groups.all()
    if groups.exists():
        return groups.first().name
    return 'client'


def get_default_group_for_user(user):
    """Retourne le groupe par défaut pour un utilisateur"""
    if user.is_superuser:
        return 'super_admin'
    elif user.is_staff:
        return 'admin'
    else:
        user_type_group_map = {
            'admin': 'admin',
            'agent': 'agent',
            'mechanic': 'mechanic',
            'client': 'client',
        }
        return user_type_group_map.get(user.user_type, 'client')


# ============================================================================
# 3. SIGNAL POST_MIGRATE
# ============================================================================

@receiver(post_migrate)
def create_groups_on_migrate(sender, **kwargs):
    """Crée les groupes automatiquement après les migrations"""
    if sender.name == 'vehiculmanagement':
        create_user_groups()


# ============================================================================
# 4. SIGNALS POUR USER
# ============================================================================

@receiver(pre_save, sender=User)
def capture_user_changes(sender, instance, **kwargs):
    """Capture les changements importants sur l'utilisateur"""
    if instance.pk:
        try:
            old = User.objects.get(pk=instance.pk)
            
            if old.user_type != instance.user_type:
                instance._user_type_changed = True
                instance._old_user_type = old.user_type
            
            if old.is_staff != instance.is_staff:
                instance._staff_changed = True
            
            if old.is_superuser != instance.is_superuser:
                instance._superuser_changed = True
                
        except User.DoesNotExist:
            pass


@receiver(post_save, sender=User)
def handle_user_groups(sender, instance, created, **kwargs):
    """Gère l'assignation automatique des groupes"""
    
    if is_seeding():
        return
    
    if created:
        group_name = get_default_group_for_user(instance)
        assign_user_group(instance, group_name)
        return
    
    if hasattr(instance, '_user_type_changed') and instance._user_type_changed:
        if not instance.is_staff and not instance.is_superuser:
            user_type_group_map = {
                'admin': 'admin',
                'agent': 'agent',
                'mechanic': 'mechanic',
                'client': 'client',
            }
            group_name = user_type_group_map.get(instance.user_type, 'client')
            assign_user_group(instance, group_name)
        elif instance.is_staff and not instance.is_superuser:
            assign_user_group(instance, 'admin')
    
    if hasattr(instance, '_staff_changed') and instance._staff_changed:
        if instance.is_staff:
            if instance.is_superuser:
                assign_user_group(instance, 'super_admin')
            else:
                assign_user_group(instance, 'admin')
        else:
            group_name = get_default_group_for_user(instance)
            assign_user_group(instance, group_name)
    
    if hasattr(instance, '_superuser_changed') and instance._superuser_changed:
        if instance.is_superuser:
            assign_user_group(instance, 'super_admin')
        else:
            if instance.is_staff:
                assign_user_group(instance, 'admin')
            else:
                group_name = get_default_group_for_user(instance)
                assign_user_group(instance, group_name)


@receiver(post_save, sender=User)
def log_user_activity(sender, instance, created, **kwargs):
    """Log les activités des utilisateurs"""
    
    if is_seeding():
        return
    
    if created:
        ActivityLog.objects.create(
            user=instance,
            action='create',
            model_name='user',
            object_id=instance.id,
            object_repr=str(instance),
            data={'user_type': instance.user_type, 'email': instance.email}
        )
    elif hasattr(instance, '_user_type_changed') and instance._user_type_changed:
        ActivityLog.objects.create(
            user=instance,
            action='update',
            model_name='user',
            object_id=instance.id,
            object_repr=str(instance),
            data={
                'old_user_type': instance._old_user_type,
                'new_user_type': instance.user_type
            }
        )


@receiver(post_save, sender=User)
def notify_role_change(sender, instance, created, **kwargs):
    """Envoie une notification quand le rôle change"""
    if is_seeding():
        return
    
    if not created and hasattr(instance, '_old_user_type'):
        Notification.objects.create(
            user=instance,
            type='account',
            title='Changement de rôle',
            message=f'Votre rôle a été changé de "{instance._old_user_type}" vers "{instance.user_type}".',
            data={
                'old_role': instance._old_user_type,
                'new_role': instance.user_type
            }
        )


# ============================================================================
# 5. SIGNALS POUR VEHICULE
# ============================================================================

def get_log_user():
    """Retourne l'utilisateur pour les logs"""
    try:
        from threading import local
        _thread_locals = local()
        if hasattr(_thread_locals, 'user'):
            return _thread_locals.user
    except:
        pass
    
    return get_system_user()


@receiver(post_save, sender=Vehicle)
def log_vehicle_activity(sender, instance, created, **kwargs):
    """Log les activités sur les véhicules"""
    
    if is_seeding():
        return
    
    user = get_log_user()
    
    if created:
        ActivityLog.objects.create(
            user=user,
            action='create',
            model_name='vehicle',
            object_id=instance.id,
            object_repr=instance.full_name,
            data={
                'license_plate': instance.license_plate,
                'status': instance.status,
                'brand': instance.model.brand.name,
                'model': instance.model.name
            }
        )
    else:
        try:
            old = Vehicle.objects.get(pk=instance.pk)
            if old.status != instance.status:
                ActivityLog.objects.create(
                    user=user,
                    action='update',
                    model_name='vehicle',
                    object_id=instance.id,
                    object_repr=instance.full_name,
                    data={
                        'old_status': old.status,
                        'new_status': instance.status,
                        'field': 'status'
                    }
                )
        except Vehicle.DoesNotExist:
            pass


@receiver(pre_delete, sender=Vehicle)
def log_vehicle_deletion(sender, instance, **kwargs):
    """Log la suppression d'un véhicule"""
    
    if is_seeding():
        return
    
    user = get_log_user()
    
    ActivityLog.objects.create(
        user=user,
        action='delete',
        model_name='vehicle',
        object_id=instance.id,
        object_repr=instance.full_name,
        data={
            'license_plate': instance.license_plate,
            'status': instance.status,
            'total_rentals': instance.total_rentals,
            'total_revenue': str(instance.total_revenue)
        }
    )


# ============================================================================
# 6. SIGNALS POUR RENTAL
# ============================================================================

@receiver(post_save, sender=Rental)
def handle_rental_created(sender, instance, created, **kwargs):
    """Gère la création de location"""
    
    if is_seeding():
        return
    
    if created:
        # Mettre à jour les statistiques du véhicule
        instance.vehicle.total_rentals += 1
        instance.vehicle.save(update_fields=['total_rentals'])
        
        # Mettre à jour les statistiques de l'utilisateur
        instance.user.total_rentals += 1
        instance.user.save(update_fields=['total_rentals'])
        
        # Créer l'historique
        RentalHistory.objects.create(
            rental=instance,
            status=instance.status,
            notes="Location créée"
        )
        
        # Notification au client
        Notification.objects.create(
            user=instance.user,
            type='rental',
            title='Location créée',
            message=f'Votre location pour {instance.vehicle.full_name} a été créée avec succès.',
            data={
                'rental_id': instance.id,
                'start_date': instance.start_date.isoformat(),
                'end_date': instance.end_date.isoformat(),
                'total_price': str(instance.total_price)
            }
        )


@receiver(pre_save, sender=Rental)
def handle_rental_status_change(sender, instance, **kwargs):
    """Capture le changement de statut de la location"""
    if instance.pk:
        try:
            old = Rental.objects.get(pk=instance.pk)
            if old.status != instance.status:
                instance._status_changed = True
                instance._old_status = old.status
                instance._new_status = instance.status
        except Rental.DoesNotExist:
            pass


@receiver(post_save, sender=Rental)
def handle_rental_status_update(sender, instance, created, **kwargs):
    """Gère les changements de statut de la location"""
    
    if is_seeding():
        return
    
    if not created and hasattr(instance, '_status_changed'):
        
        # Mettre à jour le véhicule
        vehicle = instance.vehicle
        if instance.status == 'confirmed':
            vehicle.status = 'reserved'
        elif instance.status == 'ongoing':
            vehicle.status = 'rented'
        elif instance.status in ['completed', 'cancelled']:
            vehicle.status = 'available'
            if instance.status == 'completed':
                vehicle.total_revenue += instance.total_price
                vehicle.save(update_fields=['total_revenue'])
        vehicle.save(update_fields=['status'])
        
        # Créer l'historique
        RentalHistory.objects.create(
            rental=instance,
            status=instance.status,
            notes=f"Statut changé de {instance._old_status} à {instance._new_status}"
        )
        
        # Notification
        status_messages = {
            'pending': 'votre location est en attente de confirmation.',
            'confirmed': 'votre location a été confirmée.',
            'ongoing': 'votre location a démarré.',
            'completed': 'votre location est terminée.',
            'cancelled': 'votre location a été annulée.',
        }
        
        if instance.status in status_messages:
            Notification.objects.create(
                user=instance.user,
                type='rental',
                title=f'Location {instance.get_status_display()}',
                message=f'Statut mis à jour : {status_messages[instance.status]}',
                data={
                    'rental_id': instance.id,
                    'old_status': instance._old_status,
                    'new_status': instance._new_status
                }
            )


@receiver(post_delete, sender=Rental)
def handle_rental_deleted(sender, instance, **kwargs):
    """Gère la suppression d'une location"""
    
    if is_seeding():
        return
    
    instance.vehicle.total_rentals = max(0, instance.vehicle.total_rentals - 1)
    instance.vehicle.save(update_fields=['total_rentals'])
    
    instance.user.total_rentals = max(0, instance.user.total_rentals - 1)
    instance.user.save(update_fields=['total_rentals'])


# ============================================================================
# 7. SIGNALS POUR SALE
# ============================================================================

@receiver(post_save, sender=Sale)
def handle_sale_created(sender, instance, created, **kwargs):
    """Gère la création de vente"""
    
    if is_seeding():
        return
    
    if created:
        instance.user.total_purchases += 1
        instance.user.total_spent += instance.total_price
        instance.user.save(update_fields=['total_purchases', 'total_spent'])
        
        Notification.objects.create(
            user=instance.user,
            type='sale',
            title='Vente créée',
            message=f'Votre achat de {instance.vehicle.full_name} a été enregistré.',
            data={
                'sale_id': instance.id,
                'price': str(instance.total_price),
                'vehicle': instance.vehicle.full_name
            }
        )


@receiver(pre_save, sender=Sale)
def handle_sale_status_change(sender, instance, **kwargs):
    """Capture le changement de statut de la vente"""
    if instance.pk:
        try:
            old = Sale.objects.get(pk=instance.pk)
            if old.status != instance.status:
                instance._status_changed = True
                instance._old_status = old.status
                instance._new_status = instance.status
        except Sale.DoesNotExist:
            pass


@receiver(post_save, sender=Sale)
def handle_sale_status_update(sender, instance, created, **kwargs):
    """Gère les changements de statut de la vente"""
    
    if is_seeding():
        return
    
    if not created and hasattr(instance, '_status_changed'):
        if instance.status == 'completed':
            Notification.objects.create(
                user=instance.user,
                type='sale',
                title='Vente finalisée',
                message=f'La vente de {instance.vehicle.full_name} a été finalisée avec succès.',
                data={
                    'sale_id': instance.id,
                    'price': str(instance.total_price)
                }
            )


# ============================================================================
# 8. SIGNALS POUR SERVICE REQUEST
# ============================================================================

@receiver(post_save, sender=ServiceRequest)
def handle_service_created(sender, instance, created, **kwargs):
    """Gère la création de demande de service"""
    
    if is_seeding():
        return
    
    if created:
        mechanics = User.objects.filter(user_type='mechanic')
        for mechanic in mechanics:
            Notification.objects.create(
                user=mechanic,
                type='service',
                title='Nouvelle demande de service',
                message=f'Demande de {instance.get_service_type_display()} pour {instance.vehicle.full_name}',
                data={
                    'service_id': instance.id,
                    'vehicle': instance.vehicle.full_name,
                    'type': instance.service_type,
                    'priority': instance.priority
                }
            )


@receiver(pre_save, sender=ServiceRequest)
def handle_service_status_change(sender, instance, **kwargs):
    """Capture le changement de statut du service"""
    if instance.pk:
        try:
            old = ServiceRequest.objects.get(pk=instance.pk)
            if old.status != instance.status:
                instance._status_changed = True
                instance._old_status = old.status
                instance._new_status = instance.status
        except ServiceRequest.DoesNotExist:
            pass


@receiver(post_save, sender=ServiceRequest)
def handle_service_status_update(sender, instance, created, **kwargs):
    """Gère les changements de statut du service"""
    
    if is_seeding():
        return
    
    if not created and hasattr(instance, '_status_changed'):
        if instance.status == 'completed':
            Notification.objects.create(
                user=instance.user,
                type='service',
                title='Service terminé',
                message=f'Le service {instance.get_service_type_display()} pour {instance.vehicle.full_name} est terminé.',
                data={
                    'service_id': instance.id,
                    'cost': str(instance.actual_cost) if instance.actual_cost else '0'
                }
            )


# ============================================================================
# 9. SIGNALS POUR REVIEW
# ============================================================================

@receiver(post_save, sender=Review)
def handle_review_created(sender, instance, created, **kwargs):
    """Met à jour la note moyenne du véhicule"""
    
    if is_seeding():
        return
    
    if created:
        Notification.objects.create(
            user=instance.vehicle.model.brand.user if hasattr(instance.vehicle.model.brand, 'user') else None,
            type='system',
            title='Nouvel avis',
            message=f'Nouvel avis de {instance.user.full_name} pour {instance.vehicle.full_name}',
            data={
                'review_id': instance.id,
                'rating': instance.rating,
                'vehicle': instance.vehicle.full_name
            }
        )


@receiver(post_save, sender=Review)
def update_vehicle_rating(sender, instance, created, **kwargs):
    """Met à jour la note moyenne du véhicule après sauvegarde"""
    
    if is_seeding():
        return
    
    if instance.is_approved:
        vehicle = instance.vehicle
        reviews = Review.objects.filter(vehicle=vehicle, is_approved=True)
        if reviews.exists():
            avg_rating = sum(r.rating for r in reviews) / len(reviews)
            vehicle.rating = avg_rating
            vehicle.save(update_fields=['rating'])


# ============================================================================
# 10. SIGNALS POUR NOTIFICATION
# ============================================================================

@receiver(pre_save, sender=Notification)
def handle_notification_sent(sender, instance, **kwargs):
    """Marque automatiquement la notification comme envoyée"""
    if instance.is_sent and not instance.sent_at:
        instance.sent_at = timezone.now()


# ============================================================================
# 11. SIGNALS POUR BRAND, CATEGORY, VEHICLEMODEL
# ============================================================================

@receiver(post_save, sender=Brand)
def log_brand_activity(sender, instance, created, **kwargs):
    """Log les activités sur les marques"""
    
    if is_seeding():
        return
    
    user = get_log_user()
    
    ActivityLog.objects.create(
        user=user,
        action='create' if created else 'update',
        model_name='brand',
        object_id=instance.id,
        object_repr=instance.name,
        data={'country': instance.country}
    )


@receiver(post_save, sender=Category)
def log_category_activity(sender, instance, created, **kwargs):
    """Log les activités sur les catégories"""
    
    if is_seeding():
        return
    
    user = get_log_user()
    
    ActivityLog.objects.create(
        user=user,
        action='create' if created else 'update',
        model_name='category',
        object_id=instance.id,
        object_repr=instance.name,
        data={'parent': instance.parent.name if instance.parent else None}
    )


@receiver(post_save, sender=VehicleModel)
def log_vehiclemodel_activity(sender, instance, created, **kwargs):
    """Log les activités sur les modèles de véhicules"""
    
    if is_seeding():
        return
    
    user = get_log_user()
    
    ActivityLog.objects.create(
        user=user,
        action='create' if created else 'update',
        model_name='vehiclemodel',
        object_id=instance.id,
        object_repr=f"{instance.brand.name} {instance.name}",
        data={
            'brand': instance.brand.name,
            'year': instance.year,
            'fuel_type': instance.fuel_type
        }
    )


# ============================================================================
# 12. THREAD LOCAL MIDDLEWARE
# ============================================================================

class ThreadLocalMiddleware:
    """
    Middleware pour stocker l'utilisateur courant dans le thread local.
    Permet aux signaux d'accéder à l'utilisateur qui a fait l'action.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        from threading import local
        _thread_locals = local()
        
        if hasattr(request, 'user'):
            _thread_locals.user = request.user
        
        response = self.get_response(request)
        return response