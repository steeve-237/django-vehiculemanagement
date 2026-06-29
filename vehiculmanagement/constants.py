"""
Constantes globales pour VehicleManagement
"""

from decimal import Decimal

from django.db import models

# ============================================================================
# PARAMÈTRES DE LOCATION
# ============================================================================

# Nombre maximum de jours de location
MAX_RENTAL_DAYS = 30

# Âge minimum pour louer un véhicule
MINIMUM_AGE_FOR_RENTAL = 21

# Pourcentage de la caution
DEPOSIT_PERCENTAGE = 20

# Frais de retard par jour (en FCFA)
LATE_FEE_PER_DAY = 50

# Heures avant annulation gratuite
FREE_CANCELLATION_HOURS = 24

# Nombre maximum de locations actives par utilisateur
MAX_ACTIVE_RENTALS = 3

# Heures pour prolonger une location
RENTAL_EXTENSION_HOURS = 12

# ============================================================================
# PARAMÈTRES DE PAIEMENT
# ============================================================================

# Devise par défaut
CURRENCY = 'XAF'

# Taux de TVA (19%)
TAX_RATE = Decimal('0.19')

# Montant minimum de paiement
MINIMUM_PAYMENT_AMOUNT = 1

# Montant maximum de paiement
MAXIMUM_PAYMENT_AMOUNT = 100000

# ============================================================================
# PARAMÈTRES DES VÉHICULES
# ============================================================================

# Kilométrage maximum avant maintenance (en km)
MAINTENANCE_MILEAGE_LIMIT = 10000

# Âge maximum d'un véhicule pour la location (en années)
MAX_VEHICLE_AGE_FOR_RENTAL = 15

# Nombre minimum de véhicules pour être propriétaire
MIN_VEHICLES_FOR_OWNER = 1

# ============================================================================
# PARAMÈTRES DES UTILISATEURS
# ============================================================================

# Nombre maximum de tentatives de connexion
MAX_LOGIN_ATTEMPTS = 5

# Temps de blocage après échec (en minutes)
LOGIN_ATTEMPT_TIMEOUT = 30

# Longueur minimale du mot de passe
MIN_PASSWORD_LENGTH = 8

# ============================================================================
# PARAMÈTRES DES NOTIFICATIONS
# ============================================================================

# Nombre maximum de notifications par jour
MAX_NOTIFICATIONS_PER_DAY = 100

# Délai d'expiration des notifications (en jours)
NOTIFICATION_EXPIRY_DAYS = 30

# ============================================================================
# PARAMÈTRES DE L'API
# ============================================================================

# Nombre d'éléments par page (pagination)
PAGE_SIZE = 20

# Nombre maximum d'éléments par page
MAX_PAGE_SIZE = 100

# ============================================================================
# STATUTS
# ============================================================================

# Statuts des véhicules
VEHICLE_STATUS = {
    'AVAILABLE': 'available',
    'RENTED': 'rented',
    'RESERVED': 'reserved',
    'MAINTENANCE': 'maintenance',
    'SOLD': 'sold',
    'OUT_OF_SERVICE': 'out_of_service',
    'PENDING': 'pending',
}

# Statuts des locations
RENTAL_STATUS = {
    'PENDING': 'pending',
    'CONFIRMED': 'confirmed',
    'ONGOING': 'ongoing',
    'COMPLETED': 'completed',
    'CANCELLED': 'cancelled',
    'REJECTED': 'rejected',
    'OVERDUE': 'overdue',
    'EXTENDED': 'extended',
}

# Statuts des paiements
PAYMENT_STATUS = {
    'PENDING': 'pending',
    'PROCESSING': 'processing',
    'PARTIAL': 'partial',
    'PAID': 'paid',
    'FAILED': 'failed',
    'REFUNDED': 'refunded',
    'CHARGEBACK': 'chargeback',
}

# ============================================================================
# MESSAGES D'ERREUR
# ============================================================================

ERROR_MESSAGES = {
    'VEHICLE_NOT_FOUND': 'Véhicule non trouvé.',
    'USER_NOT_FOUND': 'Utilisateur non trouvé.',
    'RENTAL_NOT_FOUND': 'Location non trouvée.',
    'VEHICLE_NOT_AVAILABLE': 'Ce véhicule n\'est pas disponible.',
    'INVALID_DATES': 'Les dates sélectionnées sont invalides.',
    'MAX_RENTAL_DAYS_EXCEEDED': f'La durée maximale de location est de {MAX_RENTAL_DAYS} jours.',
    'MAX_ACTIVE_RENTALS_EXCEEDED': f'Vous avez atteint le nombre maximum de locations actives ({MAX_ACTIVE_RENTALS}).',
    'USER_NOT_VERIFIED': 'Votre compte doit être vérifié pour effectuer cette action.',
    'INSUFFICIENT_FUNDS': 'Fonds insuffisants.',
    'PAYMENT_FAILED': 'Le paiement a échoué.',
    'INVALID_CREDENTIALS': 'Identifiants incorrects.',
    'ACCESS_DENIED': 'Accès refusé.',
    'RESOURCE_NOT_FOUND': 'Ressource non trouvée.',
    'VALIDATION_ERROR': 'Erreur de validation.',
    'SERVER_ERROR': 'Erreur interne du serveur.',
}

# ============================================================================
# MESSAGES DE SUCCÈS
# ============================================================================

SUCCESS_MESSAGES = {
    'RENTAL_CREATED': 'Location créée avec succès.',
    'RENTAL_CONFIRMED': 'Location confirmée avec succès.',
    'RENTAL_COMPLETED': 'Location terminée avec succès.',
    'RENTAL_CANCELLED': 'Location annulée avec succès.',
    'PAYMENT_SUCCESS': 'Paiement effectué avec succès.',
    'USER_CREATED': 'Utilisateur créé avec succès.',
    'USER_UPDATED': 'Utilisateur mis à jour avec succès.',
    'VEHICLE_CREATED': 'Véhicule créé avec succès.',
    'VEHICLE_UPDATED': 'Véhicule mis à jour avec succès.',
    'REVIEW_CREATED': 'Avis créé avec succès.',
    'REVIEW_UPDATED': 'Avis mis à jour avec succès.',
    'NOTIFICATION_SENT': 'Notification envoyée avec succès.',
}

# ============================================================================
# RÔLES ET PERMISSIONS
# ============================================================================

USER_ROLES = {
    'SUPER_ADMIN': 'super_admin',
    'ADMIN': 'admin',
    'MANAGER': 'manager',
    'OWNER': 'owner',
    'CUSTOMER': 'customer',
    'EMPLOYEE': 'employee',
    'PARTNER': 'partner',
}

USER_ROLE_PERMISSIONS = {
    'super_admin': ['*'],
    'admin': ['view_all', 'edit_all', 'delete_all'],
    'manager': ['view_all', 'edit_own', 'delete_own'],
    'owner': ['view_own', 'edit_own', 'delete_own'],
    'customer': ['view_own', 'edit_own'],
    'employee': ['view_all', 'edit_own'],
    'partner': ['view_own', 'edit_own'],
}

class RequestType(models.TextChoices):
    """Types de demandes clients"""
    RENTAL = 'rental', 'Demande de location'
    PURCHASE = 'purchase', "Demande d'achat"
    SELL = 'sell', 'Proposition de vente'

class RequestStatus(models.TextChoices):
    """Statuts des demandes clients"""
    PENDING = 'pending', 'En attente'
    IN_REVIEW = 'in_review', 'En cours d\'étude'
    MEETING_REQUIRED = 'meeting_required', 'Entretien requis'
    APPROVED = 'approved', 'Approuvée'
    REJECTED = 'rejected', 'Rejetée'
    COMPLETED = 'completed', 'Finalisée'

class RequestStatusTransition(models.TextChoices):
    """Transitions autorisées des statuts"""
    PENDING_TO_REVIEW = 'pending_to_review'
    REVIEW_TO_MEETING = 'review_to_meeting'
    REVIEW_TO_APPROVED = 'review_to_approved'
    REVIEW_TO_REJECTED = 'review_to_rejected'
    MEETING_TO_REVIEW = 'meeting_to_review'
    MEETING_TO_APPROVED = 'meeting_to_approved'
    MEETING_TO_REJECTED = 'meeting_to_rejected'
    APPROVED_TO_COMPLETED = 'approved_to_completed'
    APPROVED_TO_REJECTED = 'approved_to_rejected'

# ============================================================
# CONFIGURATION DES STATUTS
# ============================================================

REQUEST_STATUS_COLORS = {
    RequestStatus.PENDING: 'warning',
    RequestStatus.IN_REVIEW: 'info',
    RequestStatus.MEETING_REQUIRED: 'warning',
    RequestStatus.APPROVED: 'success',
    RequestStatus.REJECTED: 'danger',
    RequestStatus.COMPLETED: 'secondary',
}

REQUEST_STATUS_LABELS = {
    RequestStatus.PENDING: '⏳ En attente',
    RequestStatus.IN_REVIEW: '🔍 En cours d\'étude',
    RequestStatus.MEETING_REQUIRED: '📅 Entretien requis',
    RequestStatus.APPROVED: '✅ Approuvée',
    RequestStatus.REJECTED: '❌ Rejetée',
    RequestStatus.COMPLETED: '✓ Finalisée',
}

REQUEST_TYPE_LABELS = {
    RequestType.RENTAL: '🚗 Location',
    RequestType.PURCHASE: '💰 Achat',
    RequestType.SELL: '📤 Vente',
}

# ============================================================
# PERMISSIONS CUSTOM
# ============================================================

REQUEST_PERMISSIONS = {
    'can_view_requests': 'Can view client requests',
    'can_manage_requests': 'Can manage client requests',
    'can_approve_requests': 'Can approve client requests',
    'can_reject_requests': 'Can reject client requests',
    'can_change_request_status': 'Can change request status',
}