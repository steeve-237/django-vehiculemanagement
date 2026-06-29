"""
Permissions personnalisées pour l'API v1
"""

from rest_framework import permissions
from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsAdminOrReadOnly(BasePermission):
    """
    Permission qui permet aux administrateurs de modifier,
    et aux autres de lire uniquement.
    """
    
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        return request.user and request.user.is_authenticated and request.user.is_staff


class IsAdminOrAgent(BasePermission):
    """
    Permission pour les administrateurs et les agents.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.is_staff or request.user.user_type in ['admin', 'agent']


class IsAdminOrAgentOrReadOnly(BasePermission):
    """
    Permission pour les administrateurs et les agents en lecture seule.
    """
    
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        if not request.user or not request.user.is_authenticated:
            return False
        return request.user.is_staff or request.user.user_type in ['admin', 'agent']


class IsOwnerOrReadOnly(BasePermission):
    """
    Permission qui permet au propriétaire de modifier,
    et aux autres de lire uniquement.
    """
    
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Vérifier si l'utilisateur est le propriétaire
        if hasattr(obj, 'user') and obj.user == request.user:
            return True
        
        # Vérifier si l'utilisateur est admin
        return request.user.is_staff


class IsAdminOrOwnerOrReadOnly(BasePermission):
    """
    Permission qui permet à l'admin ou au propriétaire de modifier,
    et aux autres de lire uniquement.
    """
    
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Admin
        if request.user.is_staff:
            return True
        
        # Propriétaire
        if hasattr(obj, 'user') and obj.user == request.user:
            return True
        
        return False


class IsAdminOrSelf(BasePermission):
    """
    Permission qui permet à l'admin de voir tous les utilisateurs,
    et aux utilisateurs de voir/modifier leur propre compte.
    """
    
    def has_permission(self, request, view):
        if request.method in SAFE_METHODS:
            return True
        
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Les admins peuvent tout faire
        if request.user.is_staff:
            return True
        
        # Les utilisateurs normaux peuvent accéder à leur propre profil
        if view.action == 'retrieve':
            return True
        
        return False
    
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True
        
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Les admins peuvent tout faire
        if request.user.is_staff:
            return True
        
        # Les utilisateurs peuvent modifier leur propre compte
        return obj == request.user


class IsAuthenticatedOrCreateOnly(BasePermission):
    """
    Permission qui permet de créer sans être authentifié,
    mais nécessite une authentification pour les autres actions.
    """
    
    def has_permission(self, request, view):
        if request.method == 'POST':
            return True
        return request.user and request.user.is_authenticated


class IsVehicleOwnerOrAdmin(BasePermission):
    """
    Permission qui vérifie que l'utilisateur est le propriétaire du véhicule
    ou un administrateur.
    """
    
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Admin
        if request.user.is_staff:
            return True
        
        # Propriétaire du véhicule
        if hasattr(obj, 'vehicle') and hasattr(obj.vehicle, 'owner'):
            return obj.vehicle.owner == request.user
        
        if hasattr(obj, 'owner'):
            return obj.owner == request.user
        
        return False


class IsRentalUserOrAdmin(BasePermission):
    """
    Permission qui vérifie que l'utilisateur est le locataire
    ou un administrateur.
    """
    
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Admin
        if request.user.is_staff:
            return True
        
        # Locataire
        if hasattr(obj, 'user') and obj.user == request.user:
            return True
        
        # Agent qui a géré la location
        if hasattr(obj, 'agent') and obj.agent == request.user:
            return True
        
        return False


class HasVerifiedAccount(BasePermission):
    """
    Permission qui vérifie que le compte de l'utilisateur est vérifié.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        return request.user.is_verified or request.user.is_staff


class IsOwner(BasePermission):
    """
    Permission qui permet uniquement au propriétaire.
    """
    
    def has_object_permission(self, request, view, obj):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if hasattr(obj, 'user'):
            return obj.user == request.user
        
        return False


class HasRolePermission(BasePermission):
    """
    Permission basée sur les rôles utilisateur.
    """
    
    allowed_roles = ['admin', 'agent', 'super_admin']
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if request.user.is_staff:
            return True
        
        return request.user.user_type in self.allowed_roles


class IsSuperAdmin(BasePermission):
    """
    Permission qui permet uniquement aux super administrateurs.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        return request.user.is_superuser


class CanManageUsers(BasePermission):
    """
    ✅ Permission pour gérer les utilisateurs.
    Seuls les admins et super admins peuvent créer/modifier des utilisateurs.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # ✅ Super admin peut tout faire
        if request.user.is_superuser:
            return True
        
        # ✅ Admin staff peut gérer les utilisateurs
        if request.user.is_staff:
            return True
        
        # ✅ Vérifier si l'utilisateur a le rôle 'admin'
        return request.user.user_type == 'admin'


class CanManageRentals(BasePermission):
    """
    Permission pour gérer les locations.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if request.user.is_staff:
            return True
        
        return request.user.user_type in ['admin', 'agent', 'manager']


class CanManageVehicles(BasePermission):
    """
    Permission pour gérer les véhicules.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if request.user.is_staff:
            return True
        
        return request.user.user_type in ['admin', 'agent', 'manager']


class CanManageUsers(BasePermission):
    """
    Permission pour gérer les utilisateurs.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if request.user.is_staff:
            return True
        
        return request.user.user_type in ['admin', 'super_admin']


class CanViewAnalytics(BasePermission):
    """
    Permission pour voir les analyses et statistiques.
    """
    
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if request.user.is_staff:
            return True
        
        return request.user.user_type in ['admin', 'manager', 'super_admin']
    
# ============================================================================
# PERMISSIONS POUR LES DEMANDES CLIENTS
# ============================================================================

class IsRequestOwner(BasePermission):
    """
    Permission pour accéder uniquement à ses propres demandes.
    """
    def has_object_permission(self, request, view, obj):
        if request.user.is_staff:
            return True
        return obj.user == request.user

class CanViewRequests(BasePermission):
    """
    Permission pour voir les demandes clients.
    """
    def has_permission(self, request, view):
        if request.user.is_staff:
            return True
        # Les clients peuvent voir leurs propres demandes
        if request.user.user_type == 'client':
            return True
        return False

class CanManageRequests(BasePermission):
    """
    Permission pour gérer les demandes clients.
    Uniquement les agents, admins et super admins.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        # Super admin et staff ont accès
        if request.user.is_superuser or request.user.is_staff:
            return True
        
        # Agents et admins ont accès
        return request.user.user_type in ['admin', 'agent', 'manager']

class CanChangeRequestStatus(BasePermission):
    """
    Permission pour changer le statut d'une demande.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if request.user.is_superuser or request.user.is_staff:
            return True
        
        return request.user.user_type in ['admin', 'agent', 'manager']
    
    def has_object_permission(self, request, view, obj):
        if request.user.is_superuser or request.user.is_staff:
            return True
        
        return request.user.user_type in ['admin', 'agent', 'manager']

class CanApproveRequest(BasePermission):
    """
    Permission pour approuver une demande.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if request.user.is_superuser or request.user.is_staff:
            return True
        
        return request.user.user_type in ['admin', 'agent', 'manager']

class CanRejectRequest(BasePermission):
    """
    Permission pour rejeter une demande.
    """
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        
        if request.user.is_superuser or request.user.is_staff:
            return True
        
        return request.user.user_type in ['admin', 'agent', 'manager']