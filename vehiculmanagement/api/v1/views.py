"""
Vues pour l'API v1
"""

from rest_framework import viewsets, generics, status, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, Sum, Count, Avg
from django.utils import timezone
from django.shortcuts import get_object_or_404
from datetime import datetime, timedelta
import logging
from rest_framework.views import APIView
from decimal import Decimal

# ✅ IMPORT MANQUANT AJOUTÉ
from django.contrib.auth.models import Group

from vehiculmanagement.constants import REQUEST_STATUS_LABELS, RequestStatus, RequestType

from ...models import (
    ClientRequest, RequestHistory, User, Brand, Category, VehicleModel, Vehicle,
    Rental, Sale, ServiceRequest, Notification, Review,
    RentalHistory, ActivityLog
)
from .serializers import (
    # Sérialiseurs de base
    AdminCreateUserSerializer,
    ClientRequestCreateSerializer,
    ClientRequestSerializer,
    ClientRequestStatusUpdateSerializer,
    ClientRequestUpdateSerializer,
    CustomTokenObtainSerializer,
    RentalStatsSerializer,
    UserSerializer,
    BrandSerializer,
    CategorySerializer,
    VehicleModelSerializer,
    
    # Sérialiseurs principaux
    VehicleSerializer,
    VehicleSimpleSerializer,
    
    # Sérialiseurs de location
    RentalSerializer,
    
    # Sérialiseurs de vente
    SaleSerializer,
    
    # Sérialiseurs de service
    ServiceRequestSerializer,
    
    # Sérialiseurs d'avis
    ReviewSerializer,
    
    # Sérialiseurs de notification
    NotificationSerializer,
    
    # Sérialiseurs d'activité
    ActivityLogSerializer,
    RentalHistorySerializer,
    
    # Sérialiseurs de statistiques
    DashboardStatsSerializer,
    RevenueStatsSerializer,
)

from .filters import (
    ClientRequestFilter, UserFilter, BrandFilter, CategoryFilter, VehicleModelFilter,
    VehicleFilter, RentalFilter, SaleFilter, ServiceRequestFilter,
    ReviewFilter, NotificationFilter
)
from .permissions import (
    CanManageRequests, CanManageUsers, CanViewRequests, IsAdminOrReadOnly, IsAdminOrAgent, IsOwnerOrReadOnly,
    IsAdminOrOwnerOrReadOnly, IsAdminOrAgentOrReadOnly,
    IsAdminOrSelf
)
from .pagination import (
    StandardResultsSetPagination,
    CustomLimitOffsetPagination,
    LargeResultsSetPagination,
    SmallResultsSetPagination
)

logger = logging.getLogger(__name__)


# ============================================================================
# VIEWSETS PRINCIPAUX
# ============================================================================

class UserViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des utilisateurs.
    """
    
    queryset = User.objects.all()
    serializer_class = UserSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = UserFilter
    search_fields = ['username', 'email', 'first_name', 'last_name', 'phone']
    ordering_fields = ['id', 'username', 'email', 'created_at', 'total_spent', 'rating']
    ordering = ['-created_at']
    pagination_class = StandardResultsSetPagination
    
    def get_permissions(self):
        """Permissions personnalisées"""
        if self.action in ['list', 'retrieve']:
            self.permission_classes = [IsAuthenticated]
        elif self.action in ['create']:
            # ✅ Création publique → client seulement
            self.permission_classes = [AllowAny]
        elif self.action in ['admin_create']:
            # ✅ Création par admin → rôle personnalisable
            self.permission_classes = [CanManageUsers]
        else:
            self.permission_classes = [IsAdminOrSelf]
        return super().get_permissions()
    
    def get_serializer_class(self):
        """Sérialiseur différent pour l'admin"""
        if self.action == 'admin_create':
            return AdminCreateUserSerializer
        
        return UserSerializer
    
    def get_queryset(self):
        """Filtrage du queryset"""
        user = self.request.user
        if user.is_superuser or user.is_staff:
            return User.objects.all()
        return User.objects.filter(id=user.id)
    
    # ============================================================
    # ✅ ACTION ADMIN_CREATE - Créer un utilisateur avec rôle
    # ============================================================
    @action(detail=False, methods=['post'], url_path='admin-create')
    def admin_create(self, request):
        """
        ✅ Créer un utilisateur avec un rôle spécifique.
        Réservé aux admins.
        """
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # ✅ Créer l'utilisateur
        user = serializer.save()
        
        # ✅ Assigner le groupe correspondant
        user_type = request.data.get('user_type', 'client')
        group_name = self.get_group_for_user_type(user_type)
        
        try:
            group = Group.objects.get(name=group_name)
            user.groups.clear()
            user.groups.add(group)
        except Group.DoesNotExist:
            pass
        
        # ✅ Log de l'action
        ActivityLog.objects.create(
            user=request.user,
            action='create',
            model_name='user',
            object_id=user.id,
            object_repr=str(user),
            data={
                'user_type': user_type,
                'created_by_admin': True,
                'admin_username': request.user.username
            }
        )
        
        return Response(
            {
                'detail': f'Utilisateur {user.username} créé avec succès.',
                'user': UserSerializer(user).data
            },
            status=status.HTTP_201_CREATED
        )
    
    def get_group_for_user_type(self, user_type):
        """Mapping user_type → groupe"""
        group_map = {
            'admin': 'admin',
            'agent': 'agent',
            'client': 'client',
            'mechanic': 'mechanic',
        }
        return group_map.get(user_type, 'client')
    
    # ============================================================
    # ✅ ACTION CHANGE_ROLE - Changer le rôle d'un utilisateur
    # ============================================================
    @action(detail=True, methods=['patch'], url_path='change-role')
    def change_role(self, request, pk=None):
        """
        ✅ Changer le rôle d'un utilisateur.
        Réservé aux admins.
        """
        user = self.get_object()
        new_user_type = request.data.get('user_type')
        
        if not new_user_type:
            return Response(
                {'error': 'Le champ user_type est requis.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        if new_user_type not in dict(User.USER_TYPES):
            return Response(
                {'error': f'Type utilisateur invalide. Choisir parmi: {list(dict(User.USER_TYPES).keys())}'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # ✅ Sauvegarder l'ancien type pour le log
        old_user_type = user.user_type
        
        # ✅ Mettre à jour le type
        user.user_type = new_user_type
        user.save()
        
        # ✅ Mettre à jour le groupe
        group_name = self.get_group_for_user_type(new_user_type)
        try:
            group = Group.objects.get(name=group_name)
            user.groups.clear()
            user.groups.add(group)
        except Group.DoesNotExist:
            pass
        
        # ✅ Log de l'action
        ActivityLog.objects.create(
            user=request.user,
            action='update',
            model_name='user',
            object_id=user.id,
            object_repr=str(user),
            data={
                'old_user_type': old_user_type,
                'new_user_type': new_user_type,
                'changed_by': request.user.username
            }
        )
        
        # ✅ Notification à l'utilisateur
        Notification.objects.create(
            user=user,
            type='account',
            title='Changement de rôle',
            message=f'Votre rôle a été changé de "{old_user_type}" vers "{new_user_type}".',
            data={
                'old_role': old_user_type,
                'new_role': new_user_type,
                'changed_by': request.user.username
            }
        )
        
        return Response({
            'detail': f'Rôle de {user.username} changé en {new_user_type}.',
            'user': UserSerializer(user).data
        })
    
    # ============================================================
    # ✅ MÉTHODES EXISTANTES
    # ============================================================
    @action(detail=True, methods=['post'])
    def verify(self, request, pk=None):
        """Vérifier un utilisateur"""
        user = self.get_object()
        if user.is_verified:
            return Response(
                {'detail': 'Cet utilisateur est déjà vérifié.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        user.is_verified = True
        user.save()
        return Response({'detail': 'Utilisateur vérifié avec succès.'})
    
    @action(detail=True, methods=['get'])
    def rentals(self, request, pk=None):
        """Récupérer les locations de l'utilisateur"""
        user = self.get_object()
        rentals = user.rentals.all()
        page = self.paginate_queryset(rentals)
        serializer = RentalSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def stats(self, request, pk=None):
        """Statistiques de l'utilisateur"""
        user = self.get_object()
        rentals = user.rentals.all()
        reviews = user.reviews.all()
        
        data = {
            'total_rentals': rentals.count(),
            'active_rentals': rentals.filter(status='ongoing').count(),
            'completed_rentals': rentals.filter(status='completed').count(),
            'total_spent': user.total_spent,
            'average_rating': reviews.aggregate(avg=Avg('rating'))['avg'] or 0,
            'total_reviews': reviews.count(),
            'member_since': user.date_joined,
        }
        return Response(data)
    
class CustomLoginView(APIView):
    """
    ✅ Vue personnalisée pour la connexion avec username, email ou phone
    """
    permission_classes = [AllowAny]
    
    def post(self, request):
        serializer = CustomTokenObtainSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        return Response(serializer.validated_data, status=status.HTTP_200_OK)

class BrandViewSet(viewsets.ModelViewSet):
    """ViewSet pour la gestion des marques"""
    
    queryset = Brand.objects.all()
    serializer_class = BrandSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = BrandFilter
    search_fields = ['name', 'country', 'description']
    ordering_fields = ['id', 'name', 'country', 'created_at']
    ordering = ['name']
    pagination_class = StandardResultsSetPagination  # ✅ Pagination standard
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            self.permission_classes = [AllowAny]
        else:
            self.permission_classes = [IsAdminOrReadOnly]
        return super().get_permissions()
    
    @action(detail=True, methods=['get'])
    def models(self, request, pk=None):
        """Récupérer les modèles d'une marque"""
        brand = self.get_object()
        models = brand.models.all()
        serializer = VehicleModelSerializer(models, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def vehicles(self, request, pk=None):
        """Récupérer les véhicules d'une marque"""
        brand = self.get_object()
        vehicles = Vehicle.objects.filter(model__brand=brand)
        page = self.paginate_queryset(vehicles)
        serializer = VehicleSimpleSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)


class CategoryViewSet(viewsets.ModelViewSet):
    """ViewSet pour la gestion des catégories"""
    
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = CategoryFilter
    search_fields = ['name', 'slug', 'description']
    ordering_fields = ['id', 'name', 'order', 'created_at']
    ordering = ['order', 'name']
    pagination_class = StandardResultsSetPagination  # ✅ Pagination standard
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            self.permission_classes = [AllowAny]
        else:
            self.permission_classes = [IsAdminOrReadOnly]
        return super().get_permissions()
    
    @action(detail=True, methods=['get'])
    def vehicles(self, request, pk=None):
        """Récupérer les véhicules d'une catégorie"""
        category = self.get_object()
        vehicles = Vehicle.objects.filter(model__category=category)
        page = self.paginate_queryset(vehicles)
        serializer = VehicleSimpleSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)


class VehicleModelViewSet(viewsets.ModelViewSet):
    """ViewSet pour la gestion des modèles de véhicules"""
    
    queryset = VehicleModel.objects.all()
    serializer_class = VehicleModelSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = VehicleModelFilter
    search_fields = ['name', 'brand__name', 'engine_size', 'fuel_type']
    ordering_fields = ['id', 'name', 'year', 'created_at']
    ordering = ['-year', 'name']
    pagination_class = StandardResultsSetPagination  # ✅ Pagination standard
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            self.permission_classes = [AllowAny]
        else:
            self.permission_classes = [IsAdminOrReadOnly]
        return super().get_permissions()
    
    @action(detail=True, methods=['get'])
    def vehicles(self, request, pk=None):
        """Récupérer les véhicules d'un modèle"""
        model = self.get_object()
        vehicles = model.vehicles.all()
        page = self.paginate_queryset(vehicles)
        serializer = VehicleSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)


class VehicleViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des véhicules.
    ✅ Utilise CustomLimitOffsetPagination pour supporter limit et offset.
    """
    
    queryset = Vehicle.objects.all()
    serializer_class = VehicleSerializer
    pagination_class = CustomLimitOffsetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = VehicleFilter
    search_fields = [
        'license_plate', 'model__name', 'model__brand__name',
        'color', 'location', 'description'
    ]
    ordering_fields = [
        'id', 'rental_price_per_day', 'sale_price', 'mileage',
        'year', 'rating', 'created_at'
    ]
    ordering = ['-created_at']
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            self.permission_classes = [AllowAny]
        elif self.action in ['create', 'update', 'partial_update', 'destroy']:
            self.permission_classes = [IsAdminOrAgent]
        else:
            self.permission_classes = [IsAuthenticated]
        return super().get_permissions()
    
    def get_serializer_class(self):
        if self.action == 'list':
            return VehicleSimpleSerializer
        return VehicleSerializer
    
    def get_queryset(self):
        """
        ✅ Optimisation : précharger les relations pour éviter les requêtes N+1
        """
        queryset = super().get_queryset()
        
        if self.action == 'list':
            queryset = queryset.select_related(
                'model', 'model__brand', 'model__category'
            ).prefetch_related('reviews')
        else:
            queryset = queryset.select_related(
                'model', 'model__brand', 'model__category'
            ).prefetch_related('reviews', 'images')
        
        return queryset
    
    # ✅ VERSION AVEC LOGS DÉTAILLÉS
    def retrieve(self, request, *args, **kwargs):
        """
        ✅ Récupération d'un véhicule spécifique
        """
        try:
            vehicle_id = kwargs.get('pk')
            
            # Vérifier si l'ID est valide
            if not vehicle_id:
                return Response(
                    {'error': 'ID du véhicule manquant'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            vehicle = Vehicle.objects.get(id=vehicle_id)
            
            if not vehicle:
                return Response(
                    {
                        'error': 'Véhicule non trouvé',
                        'detail': f'Le véhicule avec l\'ID {vehicle_id} n\'existe pas.'
                    },
                    status=status.HTTP_404_NOT_FOUND
                )
            
            # Sérialiser
            serializer = self.get_serializer(vehicle)
            return Response(serializer.data)
            
        except Exception as e:
            logger.error(f"Erreur: {str(e)}")
            return Response(
                {
                    'error': 'Erreur serveur',
                    'detail': str(e)
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )

    def destroy(self, request, *args, **kwargs):
        """✅ Suppression sécurisée d'un véhicule - CORRIGÉE"""
        try:
            instance = self.get_object()
            
            # ✅ Vérifier les permissions
            if not request.user.has_perm('vehiculmanagement.delete_vehicle'):
                return Response(
                    {'error': 'Vous n\'avez pas les droits pour supprimer ce véhicule.'},
                    status=status.HTTP_403_FORBIDDEN
                )
            
            # ✅ Vérifier si le véhicule peut être supprimé
            if instance.status == 'rented':
                return Response(
                    {'error': 'Impossible de supprimer un véhicule en cours de location.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # ✅ Vérifier s'il y a des locations actives
            active_rentals = instance.rentals.filter(
                status__in=['pending', 'confirmed', 'ongoing']
            ).exists()
            
            if active_rentals:
                return Response(
                    {'error': 'Impossible de supprimer un véhicule avec des locations actives.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # ✅ Vérifier s'il y a des demandes clients en cours
            active_requests = instance.client_requests.filter(
                status__in=['pending', 'in_review', 'meeting_required']
            ).exists()
            
            if active_requests:
                return Response(
                    {'error': 'Impossible de supprimer un véhicule avec des demandes en cours.'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # ✅ Soft delete
            old_status = instance.status
            instance.is_active = False
            instance.status = 'unavailable'
            instance.save()
            
            # ✅ Log l'action
            ActivityLog.objects.create(
                user=request.user,
                action='delete',
                model_name='vehicle',
                object_id=instance.id,
                object_repr=instance.full_name,
                data={
                    'license_plate': instance.license_plate,
                    'deleted_by': request.user.username,
                    'deleted_at': timezone.now().isoformat(),
                    'old_status': old_status
                }
            )
            
            # ✅ Retourner une réponse claire
            return Response(
                {
                    'detail': 'Véhicule marqué comme indisponible avec succès.',
                    'id': instance.id,
                    'status': instance.status,
                    'is_active': instance.is_active
                },
                status=status.HTTP_200_OK
            )
            
        except Vehicle.DoesNotExist:
            return Response(
                {'error': 'Véhicule non trouvé.'},
                status=status.HTTP_404_NOT_FOUND
            )
        except Exception as e:
            logger.error(f"Erreur lors de la suppression du véhicule: {str(e)}")
            return Response(
                {'error': f'Erreur lors de la suppression: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )    

    @action(detail=False, methods=['get'])
    def stats(self, request):
        """Récupérer les statistiques des véhicules"""
        total = Vehicle.objects.count()
        available = Vehicle.objects.filter(status='available').count()
        rented = Vehicle.objects.filter(status='rented').count()
        reserved = Vehicle.objects.filter(status='reserved').count()
        maintenance = Vehicle.objects.filter(status='maintenance').count()
        sold = Vehicle.objects.filter(status='sold').count()
        unavailable = Vehicle.objects.filter(status='unavailable').count()
        
        data = {
            'total': total,
            'available': available,
            'rented': rented,
            'reserved': reserved,
            'maintenance': maintenance,
            'sold': sold,
            'unavailable': unavailable,
        }
        return Response(data)
    
    @action(detail=True, methods=['get'])
    def images(self, request, pk=None):
        """Récupérer toutes les images d'un véhicule"""
        try:
            vehicle = Vehicle.objects.get(id=pk)
        except Vehicle.DoesNotExist:
            return Response(
                {'error': 'Véhicule non trouvé'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        images = []
        if vehicle.main_image:
            images.append({
                'id': 0,
                'image': vehicle.main_image.url if vehicle.main_image else None,
                'is_main': True,
                'url': vehicle.main_image.url if vehicle.main_image else None,
            })
        for i, img in enumerate(vehicle.images or []):
            images.append({
                'id': i + 1,
                'image': img,
                'is_main': False,
                'url': img,
            })
        return Response({'images': images})
    
    @action(detail=True, methods=['get'])
    def availability(self, request, pk=None):
        """Vérifier la disponibilité d'un véhicule"""
        try:
            vehicle = Vehicle.objects.get(id=pk)
        except Vehicle.DoesNotExist:
            return Response(
                {'error': 'Véhicule non trouvé'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        start_date = request.query_params.get('start_date')
        end_date = request.query_params.get('end_date')
        
        if not start_date or not end_date:
            return Response(
                {'error': 'Les paramètres start_date et end_date sont requis.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        try:
            start = datetime.fromisoformat(start_date)
            end = datetime.fromisoformat(end_date)
        except ValueError:
            return Response(
                {'error': 'Format de date invalide. Utilisez YYYY-MM-DDTHH:MM:SS.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        is_available = vehicle.is_available(start, end)
        return Response({
            'vehicle_id': vehicle.id,
            'is_available': is_available,
            'start_date': start_date,
            'end_date': end_date
        })
    
    @action(detail=True, methods=['get'])
    def reviews(self, request, pk=None):
        """Récupérer les avis d'un véhicule"""
        try:
            vehicle = Vehicle.objects.get(id=pk)
        except Vehicle.DoesNotExist:
            return Response(
                {'error': 'Véhicule non trouvé'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        reviews = vehicle.reviews.filter(is_approved=True)
        page = self.paginate_queryset(reviews)
        serializer = ReviewSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def rental_history(self, request, pk=None):
        """Récupérer l'historique des locations d'un véhicule"""
        try:
            vehicle = Vehicle.objects.get(id=pk)
        except Vehicle.DoesNotExist:
            return Response(
                {'error': 'Véhicule non trouvé'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        rentals = vehicle.rentals.all().order_by('-start_date')
        page = self.paginate_queryset(rentals)
        serializer = RentalSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    @action(detail=True, methods=['get'])
    def similar(self, request, pk=None):
        """Récupérer les véhicules similaires"""
        try:
            vehicle = Vehicle.objects.get(id=pk)
        except Vehicle.DoesNotExist:
            return Response(
                {'error': 'Véhicule non trouvé'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        similar = Vehicle.objects.filter(
            model__category=vehicle.model.category,
            status='available'
        ).exclude(id=vehicle.id)[:10]
        
        serializer = VehicleSimpleSerializer(similar, many=True)
        return Response(serializer.data)
        
class RentalViewSet(viewsets.ModelViewSet):
    """ViewSet pour la gestion des locations"""
    
    queryset = Rental.objects.all()
    serializer_class = RentalSerializer
    pagination_class = StandardResultsSetPagination  # ✅ Pagination standard
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = RentalFilter
    search_fields = [
        'user__first_name', 'user__last_name', 'user__username',
        'vehicle__license_plate', 'vehicle__model__name',
        'pickup_location', 'return_location', 'payment_reference'
    ]
    ordering_fields = [
        'id', 'start_date', 'end_date', 'total_price',
        'days', 'created_at', 'status'
    ]
    ordering = ['-created_at']
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            self.permission_classes = [IsAuthenticated]
        elif self.action in ['create']:
            self.permission_classes = [IsAuthenticated]
        else:
            self.permission_classes = [IsAdminOrAgentOrReadOnly]
        return super().get_permissions()
    
    def get_queryset(self):
        """Filtrage du queryset"""
        user = self.request.user
        if user.is_superuser or user.is_staff:
            return Rental.objects.all()
        return Rental.objects.filter(
            Q(user=user) | Q(agent=user)
        )
    
    def perform_create(self, serializer):
        """Création d'une location"""
        if self.request.user.is_authenticated:
            serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """Confirmer une location"""
        rental = self.get_object()
        if rental.status != 'pending':
            return Response(
                {'detail': 'Seules les locations en attente peuvent être confirmées.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        rental.status = 'confirmed'
        rental.agent = request.user
        rental.save()
        
        # Mettre à jour le statut du véhicule
        vehicle = rental.vehicle
        vehicle.status = 'reserved'
        vehicle.save()
        
        # Créer un historique
        RentalHistory.objects.create(
            rental=rental,
            status=rental.status,
            changed_by=request.user,
            notes="Location confirmée"
        )
        
        return Response({'detail': 'Location confirmée avec succès.'})
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Annuler une location"""
        rental = self.get_object()
        if rental.status in ['completed', 'cancelled']:
            return Response(
                {'detail': 'Cette location ne peut pas être annulée.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        rental.status = 'cancelled'
        rental.save()
        
        # Libérer le véhicule
        vehicle = rental.vehicle
        vehicle.status = 'available'
        vehicle.save()
        
        RentalHistory.objects.create(
            rental=rental,
            status=rental.status,
            changed_by=request.user,
            notes="Location annulée"
        )
        
        return Response({'detail': 'Location annulée avec succès.'})
    
    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        """Démarrer une location"""
        rental = self.get_object()
        if rental.status != 'confirmed':
            return Response(
                {'detail': 'Seules les locations confirmées peuvent être démarrées.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        rental.status = 'ongoing'
        rental.save()
        
        vehicle = rental.vehicle
        vehicle.status = 'rented'
        vehicle.save()
        
        RentalHistory.objects.create(
            rental=rental,
            status=rental.status,
            changed_by=request.user,
            notes="Location démarrée"
        )
        
        return Response({'detail': 'Location démarrée avec succès.'})
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Terminer une location"""
        rental = self.get_object()
        if rental.status != 'ongoing':
            return Response(
                {'detail': 'Seules les locations en cours peuvent être terminées.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        rental.status = 'completed'
        rental.actual_return_date = timezone.now()
        rental.save()
        
        # Calculer les frais de retard
        if rental.actual_return_date > rental.end_date:
            late_days = (rental.actual_return_date - rental.end_date).days
            rental.late_fee = late_days * rental.price_per_day * Decimal('1.5')
            rental.save()
        
        # Mettre à jour le véhicule
        vehicle = rental.vehicle
        vehicle.status = 'available'
        vehicle.total_rentals += 1
        vehicle.total_revenue += rental.total_price
        vehicle.mileage += 100  # Estimation
        vehicle.save()
        
        RentalHistory.objects.create(
            rental=rental,
            status=rental.status,
            changed_by=request.user,
            notes="Location terminée"
        )
        
        return Response({
            'detail': 'Location terminée avec succès.',
            'late_fee': rental.late_fee
        })
    
    @action(detail=True, methods=['get'])
    def history(self, request, pk=None):
        """Récupérer l'historique d'une location"""
        rental = self.get_object()
        history = rental.history.all().order_by('-created_at')
        serializer = RentalHistorySerializer(history, many=True)
        return Response(serializer.data)


class RentalStatsView(generics.GenericAPIView):
    """
    ✅ Vue pour récupérer les statistiques des locations.
    Utilise un sérialiseur dédié pour la validation et le formatage.
    """
    permission_classes = [IsAuthenticated]
    serializer_class = RentalStatsSerializer  # ✅ Utilisation du sérialiseur
    
    def get(self, request):
        """
        Récupérer les statistiques des locations.
        Paramètre optionnel: period (week, month, year) - défaut: month
        """
        try:
            # Récupérer la période depuis les paramètres
            period = request.query_params.get('period', 'month')
            
            # ✅ Validation de la période via le sérialiseur
            # On peut valider que period est valide
            if period not in ['week', 'month', 'year']:
                return Response(
                    {'error': 'Période invalide. Choisir: week, month, year'},
                    status=status.HTTP_400_BAD_REQUEST
                )
            
            # Définir les dates en fonction de la période
            now = timezone.now()
            if period == 'week':
                start_date = now - timedelta(days=7)
                previous_start = now - timedelta(days=14)
            elif period == 'year':
                start_date = now - timedelta(days=365)
                previous_start = now - timedelta(days=730)
            else:  # month (default)
                start_date = now - timedelta(days=30)
                previous_start = now - timedelta(days=60)
            
            # ============================================================
            # STATISTIQUES DE BASE
            # ============================================================
            
            # Total des locations
            total_rentals = Rental.objects.count()
            
            # Locations par statut
            pending = Rental.objects.filter(status='pending').count()
            confirmed = Rental.objects.filter(status='confirmed').count()
            ongoing = Rental.objects.filter(status='ongoing').count()
            completed = Rental.objects.filter(status='completed').count()
            cancelled = Rental.objects.filter(status='cancelled').count()
            overdue = Rental.objects.filter(status='overdue').count()
            
            # Locations actives
            active_rentals = Rental.objects.filter(status='ongoing').count()
            
            # ============================================================
            # REVENUS
            # ============================================================
            
            # Revenus totaux
            total_revenue = Rental.objects.filter(
                status__in=['confirmed', 'ongoing', 'completed']
            ).aggregate(total=Sum('total_price'))['total'] or 0
            
            # Revenus de la période
            period_revenue = Rental.objects.filter(
                status__in=['confirmed', 'ongoing', 'completed'],
                created_at__gte=start_date
            ).aggregate(total=Sum('total_price'))['total'] or 0
            
            # Revenus de la période précédente
            previous_period_revenue = Rental.objects.filter(
                status__in=['confirmed', 'ongoing', 'completed'],
                created_at__gte=previous_start,
                created_at__lt=start_date
            ).aggregate(total=Sum('total_price'))['total'] or 0

            # ============================================================
            # PAIEMENTS
            # ============================================================
            
            paid = Rental.objects.filter(is_paid=True).count()
            unpaid = Rental.objects.filter(is_paid=False).count()
            
            paid_amount = Rental.objects.filter(
                is_paid=True,
                status__in=['confirmed', 'ongoing', 'completed']
            ).aggregate(total=Sum('total_price'))['total'] or 0

            # ============================================================
            # DURÉE MOYENNE
            # ============================================================
            
            avg_days = Rental.objects.filter(
                status__in=['completed', 'ongoing']
            ).aggregate(avg=Avg('days'))['avg'] or 0

            # ============================================================
            # CHANGEMENTS
            # ============================================================
            
            def calculate_change(current, previous):
                if previous == 0:
                    return 0 if current == 0 else 100
                return round(((current - previous) / previous) * 100)
            
            new_rentals_period = Rental.objects.filter(
                created_at__gte=start_date
            ).count()
            
            new_rentals_previous = Rental.objects.filter(
                created_at__gte=previous_start,
                created_at__lt=start_date
            ).count()
            
            rentals_change = calculate_change(new_rentals_period, new_rentals_previous)
            revenue_change = calculate_change(period_revenue, previous_period_revenue)

            # ============================================================
            # CONSTRUCTION DES DONNÉES
            # ============================================================
            
            data = {
                # Statistiques de base
                'total': total_rentals,
                'pending': pending,
                'confirmed': confirmed,
                'ongoing': ongoing,
                'completed': completed,
                'cancelled': cancelled,
                'overdue': overdue,
                'active_rentals': active_rentals,
                
                # Revenus
                'total_revenue': float(total_revenue),
                'period_revenue': float(period_revenue),
                'previous_period_revenue': float(previous_period_revenue),
                
                # Paiements
                'paid': paid,
                'unpaid': unpaid,
                'paid_amount': float(paid_amount),
                
                # Moyennes
                'avg_days': float(avg_days),
                
                # Changements
                'changes': {
                    'rentals': rentals_change,
                    'revenue': revenue_change,
                },
                
                # Période
                'period': period,
                'start_date': start_date.isoformat(),
                'end_date': now.isoformat(),
            }
            
            # ✅ Utilisation du sérialiseur pour valider et formater
            serializer = self.get_serializer(data)
            
            # ✅ Retourner les données sérialisées
            return Response(serializer.data)
            
        except Exception as e:
            logger.error(f"Erreur sur les statistiques de locations: {str(e)}")
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Erreur lors de la récupération des statistiques: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
        
class SaleViewSet(viewsets.ModelViewSet):
    """ViewSet pour la gestion des ventes"""
    
    queryset = Sale.objects.all()
    serializer_class = SaleSerializer
    pagination_class = StandardResultsSetPagination  # ✅ Pagination standard
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = SaleFilter
    search_fields = [
        'user__first_name', 'user__last_name', 'user__username',
        'vehicle__license_plate', 'vehicle__model__name',
        'payment_reference', 'notes'
    ]
    ordering_fields = [
        'id', 'sale_price', 'total_price', 'sale_date', 'created_at', 'status'
    ]
    ordering = ['-created_at']
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            self.permission_classes = [IsAuthenticated]
        elif self.action in ['create']:
            self.permission_classes = [IsAuthenticated]
        else:
            self.permission_classes = [IsAdminOrAgentOrReadOnly]
        return super().get_permissions()
    
    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or user.is_staff:
            return Sale.objects.all()
        return Sale.objects.filter(
            Q(user=user) | Q(agent=user)
        )
    
    def perform_create(self, serializer):
        if self.request.user.is_authenticated:
            serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def confirm(self, request, pk=None):
        """Confirmer une vente"""
        sale = self.get_object()
        if sale.status != 'pending':
            return Response(
                {'detail': 'Seules les ventes en attente peuvent être confirmées.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        sale.status = 'confirmed'
        sale.agent = request.user
        sale.save()
        
        return Response({'detail': 'Vente confirmée avec succès.'})
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Compléter une vente"""
        sale = self.get_object()
        if sale.status != 'confirmed':
            return Response(
                {'detail': 'Seules les ventes confirmées peuvent être complétées.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        sale.status = 'completed'
        sale.delivery_date = timezone.now()
        sale.save()
        
        # Mettre à jour le véhicule
        vehicle = sale.vehicle
        vehicle.status = 'sold'
        vehicle.is_available_for_rent = False
        vehicle.is_available_for_sale = False
        vehicle.save()
        
        return Response({'detail': 'Vente complétée avec succès.'})


class ServiceRequestViewSet(viewsets.ModelViewSet):
    """ViewSet pour la gestion des demandes de service"""
    
    queryset = ServiceRequest.objects.all()
    serializer_class = ServiceRequestSerializer
    pagination_class = StandardResultsSetPagination  # ✅ Pagination standard
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ServiceRequestFilter
    search_fields = [
        'user__first_name', 'user__last_name', 'user__username',
        'vehicle__license_plate', 'vehicle__model__name',
        'description', 'technician_notes'
    ]
    ordering_fields = [
        'id', 'scheduled_date', 'created_at', 'status', 'priority'
    ]
    ordering = ['-created_at']
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            self.permission_classes = [IsAuthenticated]
        elif self.action in ['create']:
            self.permission_classes = [IsAuthenticated]
        else:
            self.permission_classes = [IsAdminOrAgentOrReadOnly]
        return super().get_permissions()
    
    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or user.is_staff:
            return ServiceRequest.objects.all()
        return ServiceRequest.objects.filter(user=user)
    
    def perform_create(self, serializer):
        if self.request.user.is_authenticated:
            serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def assign(self, request, pk=None):
        """Assigner un technicien à la demande"""
        service = self.get_object()
        if service.status != 'pending':
            return Response(
                {'detail': 'Seules les demandes en attente peuvent être assignées.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        service.status = 'scheduled'
        service.save()
        
        return Response({'detail': 'Demande assignée avec succès.'})
    
    @action(detail=True, methods=['post'])
    def start(self, request, pk=None):
        """Démarrer le service"""
        service = self.get_object()
        if service.status != 'scheduled':
            return Response(
                {'detail': 'Seules les demandes planifiées peuvent être démarrées.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        service.status = 'in_progress'
        service.save()
        
        return Response({'detail': 'Service démarré avec succès.'})
    
    @action(detail=True, methods=['post'])
    def complete(self, request, pk=None):
        """Terminer le service"""
        service = self.get_object()
        if service.status != 'in_progress':
            return Response(
                {'detail': 'Seuls les services en cours peuvent être terminés.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        service.status = 'completed'
        service.completed_date = timezone.now()
        service.save()
        
        return Response({'detail': 'Service terminé avec succès.'})
    
    @action(detail=True, methods=['post'])
    def cancel(self, request, pk=None):
        """Annuler une demande de service"""
        service = self.get_object()
        if service.status in ['completed', 'cancelled']:
            return Response(
                {'detail': 'Cette demande ne peut pas être annulée.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        service.status = 'cancelled'
        service.save()
        
        return Response({'detail': 'Demande annulée avec succès.'})


class ReviewViewSet(viewsets.ModelViewSet):
    """ViewSet pour la gestion des avis"""
    
    queryset = Review.objects.all()
    serializer_class = ReviewSerializer
    pagination_class = StandardResultsSetPagination  # ✅ Pagination standard
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ReviewFilter
    search_fields = ['comment', 'reply', 'user__first_name', 'user__last_name']
    ordering_fields = ['id', 'rating', 'created_at']
    ordering = ['-created_at']
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            self.permission_classes = [AllowAny]
        elif self.action in ['create']:
            self.permission_classes = [IsAuthenticated]
        else:
            self.permission_classes = [IsAdminOrOwnerOrReadOnly]
        return super().get_permissions()
    
    def get_queryset(self):
        if self.request.user.is_authenticated and self.request.user.is_staff:
            return Review.objects.all()
        return Review.objects.filter(is_approved=True)
    
    def perform_create(self, serializer):
        if self.request.user.is_authenticated:
            serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['post'])
    def approve(self, request, pk=None):
        """Approuver un avis"""
        review = self.get_object()
        if review.is_approved:
            return Response(
                {'detail': 'Cet avis est déjà approuvé.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        review.is_approved = True
        review.save()
        
        # Mettre à jour la note du véhicule
        vehicle = review.vehicle
        avg_rating = vehicle.reviews.filter(is_approved=True).aggregate(
            avg=Avg('rating')
        )['avg'] or 0
        vehicle.rating = avg_rating
        vehicle.save()
        
        return Response({'detail': 'Avis approuvé avec succès.'})
    
    @action(detail=True, methods=['post'])
    def reply(self, request, pk=None):
        """Répondre à un avis"""
        review = self.get_object()
        reply_text = request.data.get('reply')
        
        if not reply_text:
            return Response(
                {'detail': 'Le texte de réponse est requis.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        review.reply = reply_text
        review.reply_date = timezone.now()
        review.save()
        
        return Response({'detail': 'Réponse ajoutée avec succès.'})
    
    @action(detail=True, methods=['post'])
    def reject(self, request, pk=None):
        """Rejeter un avis"""
        review = self.get_object()
        if review.is_approved:
            return Response(
                {'detail': 'Cet avis est déjà approuvé.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        review.delete()
        return Response({'detail': 'Avis rejeté et supprimé avec succès.'})


class NotificationViewSet(viewsets.ModelViewSet):
    """ViewSet pour la gestion des notifications"""
    
    queryset = Notification.objects.all()
    serializer_class = NotificationSerializer
    pagination_class = StandardResultsSetPagination  # ✅ Pagination standard
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = NotificationFilter
    search_fields = ['title', 'message']
    ordering_fields = ['id', 'created_at', 'is_read', 'is_sent']
    ordering = ['-created_at']
    
    def get_permissions(self):
        if self.action in ['list', 'retrieve']:
            self.permission_classes = [IsAuthenticated]
        else:
            self.permission_classes = [IsAdminOrAgent]
        return super().get_permissions()
    
    def get_queryset(self):
        user = self.request.user
        if user.is_superuser or user.is_staff:
            return Notification.objects.all()
        return Notification.objects.filter(user=user)
    
    @action(detail=True, methods=['post'])
    def read(self, request, pk=None):
        """Marquer une notification comme lue"""
        notification = self.get_object()
        notification.mark_as_read()
        return Response({'detail': 'Notification marquée comme lue.'})
    
    @action(detail=False, methods=['post'])
    def read_all(self, request):
        """Marquer toutes les notifications comme lues"""
        notifications = self.get_queryset().filter(is_read=False)
        count = notifications.count()
        for notification in notifications:
            notification.mark_as_read()
        return Response({'detail': f'{count} notifications marquées comme lues.'})
    
    @action(detail=False, methods=['get'])
    def unread_count(self, request):
        """Nombre de notifications non lues"""
        count = self.get_queryset().filter(is_read=False).count()
        return Response({'unread_count': count})


# ============================================================================
# VUES POUR STATISTIQUES ET TABLEAU DE BORD
# ============================================================================

class DashboardView(generics.GenericAPIView):
    """Vue pour les statistiques du tableau de bord"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Récupérer les statistiques du tableau de bord"""
        try:
            # Récupérer la période depuis les paramètres
            period = request.query_params.get('period', 'month')
            
            # Définir les dates en fonction de la période
            now = timezone.now()
            if period == 'week':
                start_date = now - timedelta(days=7)
                previous_start = now - timedelta(days=14)
            elif period == 'year':
                start_date = now - timedelta(days=365)
                previous_start = now - timedelta(days=730)
            else:  # month (default)
                start_date = now - timedelta(days=30)
                previous_start = now - timedelta(days=60)
            
            # ============================================================
            # STATISTIQUES DE BASE
            # ============================================================
            total_users = User.objects.count()
            total_vehicles = Vehicle.objects.count()
            total_rentals = Rental.objects.count()
            total_sales = Sale.objects.count()
            active_rentals = Rental.objects.filter(status='ongoing').count()
            
            # ============================================================
            # REVENUS
            # ============================================================
            total_revenue = Rental.objects.filter(
                status__in=['confirmed', 'ongoing', 'completed']
            ).aggregate(total=Sum('total_price'))['total'] or 0
            
            # Revenus de la période
            period_revenue = Rental.objects.filter(
                status__in=['confirmed', 'ongoing', 'completed'],
                created_at__gte=start_date
            ).aggregate(total=Sum('total_price'))['total'] or 0
            
            # Revenus de la période précédente (pour comparaison)
            previous_period_revenue = Rental.objects.filter(
                status__in=['confirmed', 'ongoing', 'completed'],
                created_at__gte=previous_start,
                created_at__lt=start_date
            ).aggregate(total=Sum('total_price'))['total'] or 0
            
            # ============================================================
            # SERVICES EN ATTENTE
            # ============================================================
            pending_services = ServiceRequest.objects.filter(status='pending').count()
            
            # ============================================================
            # CHANGEMENTS EN POURCENTAGE
            # ============================================================
            def calculate_change(current, previous):
                if previous == 0:
                    return 0 if current == 0 else 100
                return round(((current - previous) / previous) * 100)
            
            # Nouveaux utilisateurs
            new_users_period = User.objects.filter(created_at__gte=start_date).count()
            new_users_previous = User.objects.filter(
                created_at__gte=previous_start,
                created_at__lt=start_date
            ).count()
            users_change = calculate_change(new_users_period, new_users_previous)
            
            # Nouveaux véhicules
            new_vehicles_period = Vehicle.objects.filter(created_at__gte=start_date).count()
            new_vehicles_previous = Vehicle.objects.filter(
                created_at__gte=previous_start,
                created_at__lt=start_date
            ).count()
            vehicles_change = calculate_change(new_vehicles_period, new_vehicles_previous)
            
            # Nouvelles locations
            new_rentals_period = Rental.objects.filter(created_at__gte=start_date).count()
            new_rentals_previous = Rental.objects.filter(
                created_at__gte=previous_start,
                created_at__lt=start_date
            ).count()
            rentals_change = calculate_change(new_rentals_period, new_rentals_previous)
            
            # Nouvelles ventes
            new_sales_period = Sale.objects.filter(created_at__gte=start_date).count()
            new_sales_previous = Sale.objects.filter(
                created_at__gte=previous_start,
                created_at__lt=start_date
            ).count()
            sales_change = calculate_change(new_sales_period, new_sales_previous)
            
            # Changement des revenus
            revenue_change = calculate_change(period_revenue, previous_period_revenue)
            
            # Changement des services en attente
            services_pending_period = ServiceRequest.objects.filter(
                status='pending',
                created_at__gte=start_date
            ).count()
            services_pending_previous = ServiceRequest.objects.filter(
                status='pending',
                created_at__gte=previous_start,
                created_at__lt=start_date
            ).count()
            services_change = calculate_change(services_pending_period, services_pending_previous)
            
            # Taux d'occupation
            occupation_rate = round((active_rentals / total_vehicles * 100) if total_vehicles > 0 else 0)
            
            # ============================================================
            # ACTIVITÉS RÉCENTES
            # ============================================================
            recent_activities = ActivityLog.objects.all().order_by('-created_at')[:10]
            recent_activities_data = ActivityLogSerializer(recent_activities, many=True).data
            
            # ============================================================
            # LOCATIONS RÉCENTES
            # ============================================================
            recent_rentals = Rental.objects.all().order_by('-created_at')[:10]
            recent_rentals_data = RentalSerializer(recent_rentals, many=True).data
            
            # ============================================================
            # VÉHICULES POPULAIRES
            # ============================================================
            popular_vehicles = Vehicle.objects.annotate(
                rental_count=Count('rentals')
            ).order_by('-rental_count')[:10]
            popular_vehicles_data = VehicleSimpleSerializer(popular_vehicles, many=True).data
            
            # ============================================================
            # CONSTRUCTION DE LA RÉPONSE
            # ============================================================
            data = {
                # Statistiques de base
                'total_users': total_users,
                'total_vehicles': total_vehicles,
                'total_rentals': total_rentals,
                'total_sales': total_sales,
                'active_rentals': active_rentals,
                
                # Revenus
                'total_revenue': float(total_revenue),
                'period_revenue': float(period_revenue),
                'previous_period_revenue': float(previous_period_revenue),
                
                # Services
                'pending_services': pending_services,
                
                # Taux d'occupation
                'occupation_rate': occupation_rate,
                
                # Changements
                'changes': {
                    'users': users_change,
                    'vehicles': vehicles_change,
                    'rentals': rentals_change,
                    'sales': sales_change,
                    'revenue': revenue_change,
                    'services': services_change,
                },
                
                # Période
                'period': period,
                'start_date': start_date.isoformat(),
                'end_date': now.isoformat(),
                
                # Données récentes
                'recent_activity': recent_activities_data,
                'recent_rentals': recent_rentals_data,
                'popular_vehicles': popular_vehicles_data,
            }
            
            return Response(data)
            
        except Exception as e:
            logger.error(f"Erreur sur le dashboard: {str(e)}")
            import traceback
            traceback.print_exc()
            return Response(
                {'error': f'Erreur lors de la récupération des statistiques: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )


class RevenueStatsView(generics.GenericAPIView):
    """Vue pour les statistiques de revenus"""
    
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        """Récupérer les statistiques de revenus"""
        period = request.query_params.get('period', 'month')
        
        if period == 'week':
            start_date = timezone.now() - timedelta(days=7)
        elif period == 'month':
            start_date = timezone.now() - timedelta(days=30)
        elif period == 'year':
            start_date = timezone.now() - timedelta(days=365)
        else:
            start_date = timezone.now() - timedelta(days=30)
        
        rentals = Rental.objects.filter(
            status__in=['confirmed', 'ongoing', 'completed'],
            created_at__gte=start_date
        )
        
        sales = Sale.objects.filter(
            status__in=['confirmed', 'completed'],
            created_at__gte=start_date
        )
        
        total_rentals = rentals.aggregate(total=Sum('total_price'))['total'] or 0
        total_sales = sales.aggregate(total=Sum('total_price'))['total'] or 0
        
        data = {
            'period': period,
            'total': total_rentals + total_sales,
            'rentals': total_rentals,
            'sales': total_sales,
            'services': 0,
        }
        
        return Response(data)


# ============================================================================
# VUE POUR L'UTILISATEUR CONNECTÉ
# ============================================================================

class CurrentUserView(generics.RetrieveAPIView):
    """
    Vue pour récupérer les informations de l'utilisateur connecté.
    Utilisé par le frontend pour obtenir les données de l'utilisateur après connexion.
    """
    serializer_class = UserSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        """Retourne l'utilisateur actuellement connecté"""
        return self.request.user


# ============================================================================
# VUE POUR L'HISTORIQUE DES ACTIVITÉS
# ============================================================================

class ActivityLogListView(generics.ListAPIView):
    """
    ✅ Vue pour récupérer l'historique des activités avec filtres enrichis.
    """
    serializer_class = ActivityLogSerializer
    permission_classes = [IsAuthenticated]
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['action', 'model_name', 'user']
    search_fields = ['object_repr', 'data']
    ordering_fields = ['created_at', 'updated_at']
    ordering = ['-created_at']
    
    def get_queryset(self):
        """
        ✅ Filtrer les activités selon les permissions de l'utilisateur
        """
        queryset = ActivityLog.objects.all().select_related('user')
        
        # ✅ Les admins voient tout
        if self.request.user.is_superuser or self.request.user.is_staff:
            return queryset
        
        # ✅ Les agents voient les activités des clients qu'ils gèrent
        if self.request.user.user_type == 'agent':
            client_ids = User.objects.filter(user_type='client').values_list('id', flat=True)
            queryset = queryset.filter(user_id__in=client_ids)
            return queryset
        
        # ✅ Les clients voient leurs propres activités
        if self.request.user.user_type == 'client':
            return queryset.filter(user=self.request.user)
        
        return queryset.none()
    
    def list(self, request, *args, **kwargs):
        """
        ✅ Ajouter des métadonnées à la réponse
        """
        response = super().list(request, *args, **kwargs)
        
        # ✅ Ajouter des informations supplémentaires
        response.data = {
            'results': response.data,
            'count': response.data.get('count', 0),
            'total_pages': response.data.get('total_pages', 1),
            'current_page': response.data.get('current_page', 1),
        }
        
        return response


# ============================================================================
# VUE POUR LES STATISTIQUES DES VÉHICULES
# ============================================================================

class VehicleStatsView(generics.GenericAPIView):
    """
    Vue pour récupérer les statistiques des véhicules.
    """
    permission_classes = [AllowAny]
    
    def get(self, request):
        total = Vehicle.objects.count()
        available = Vehicle.objects.filter(status='available').count()
        rented = Vehicle.objects.filter(status='rented').count()
        reserved = Vehicle.objects.filter(status='reserved').count()
        maintenance = Vehicle.objects.filter(status='maintenance').count()
        sold = Vehicle.objects.filter(status='sold').count()
        unavailable = Vehicle.objects.filter(status='unavailable').count()
        
        data = {
            'total': total,
            'available': available,
            'rented': rented,
            'reserved': reserved,
            'maintenance': maintenance,
            'sold': sold,
            'unavailable': unavailable,
        }
        return Response(data)
    
# ============================================================================
# VIEWSET POUR LES DEMANDES CLIENTS
# ============================================================================

class ClientRequestViewSet(viewsets.ModelViewSet):
    """
    ViewSet pour la gestion des demandes clients.
    """
    
    queryset = ClientRequest.objects.all()
    serializer_class = ClientRequestSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_class = ClientRequestFilter
    search_fields = [
        'full_name', 'phone', 'email', 'identity_number',
        'address', 'vehicle__model__name', 'vehicle__license_plate'
    ]
    ordering_fields = [
        'id', 'created_at', 'updated_at',
        'status', 'request_type'
    ]
    ordering = ['-created_at']
    
    def get_permissions(self):
        """Permissions personnalisées"""
        if self.action in ['list']:
            self.permission_classes = [CanViewRequests]
        elif self.action in ['retrieve']:
            self.permission_classes = [CanViewRequests]
        elif self.action in ['create']:
            self.permission_classes = [IsAuthenticated]
        elif self.action in ['update', 'partial_update']:
            self.permission_classes = [CanManageRequests]
        elif self.action in ['destroy']:
            self.permission_classes = [CanManageRequests]
        elif self.action in [
            'change_status', 'add_comment', 'get_comments',
            'get_history', 'my_requests', 'stats'
        ]:
            self.permission_classes = [IsAuthenticated]
        else:
            self.permission_classes = [IsAuthenticated]
        return super().get_permissions()
    
    def get_serializer_class(self):
        """Sérialiseur différent selon l'action"""
        if self.action == 'create':
            return ClientRequestCreateSerializer
        elif self.action in ['update', 'partial_update']:
            return ClientRequestUpdateSerializer
        elif self.action == 'change_status':
            return ClientRequestStatusUpdateSerializer
        return ClientRequestSerializer
    
    def get_queryset(self):
        """Filtrage du queryset selon l'utilisateur"""
        user = self.request.user
        
        # Les admins, staff et agents voient tout
        if user.is_superuser or user.is_staff or user.user_type in ['admin', 'agent', 'manager']:
            return ClientRequest.objects.all().select_related(
                'user', 'vehicle', 'vehicle__model', 'vehicle__model__brand', 'agent'
            ).prefetch_related('comments', 'history')
        
        # Les clients voient seulement leurs demandes
        if user.user_type == 'client':
            return ClientRequest.objects.filter(user=user).select_related(
                'user', 'vehicle', 'vehicle__model', 'vehicle__model__brand', 'agent'
            ).prefetch_related('comments', 'history')
        
        return ClientRequest.objects.none()
    
    def perform_create(self, serializer):
        """Création d'une demande client"""
        request = serializer.save(user=self.request.user)
        
        # ✅ Créer une notification pour les agents
        self._create_request_notification(request)
        
        # ✅ Historique initial
        RequestHistory.objects.create(
            request=request,
            user=self.request.user,
            status_from=RequestStatus.PENDING,
            status_to=RequestStatus.PENDING,
            comment="Demande créée"
        )
        
        # ✅ Log d'activité
        ActivityLog.objects.create(
            user=self.request.user,
            action='create',
            model_name='client_request',
            object_id=request.id,
            object_repr=str(request),
            data={
                'request_type': request.request_type,
                'vehicle_id': request.vehicle_id
            }
        )
    
    def _create_request_notification(self, request):
        """Créer une notification pour les agents"""
        # Récupérer les agents
        agents = User.objects.filter(user_type='agent')
        
        for agent in agents:
            Notification.objects.create(
                user=agent,
                type='service',
                title=f"Nouvelle demande {request.get_request_type_display()}",
                message=f"{request.full_name} a fait une demande pour {request.vehicle.full_name}",
                data={
                    'request_id': request.id,
                    'request_type': request.request_type,
                    'vehicle_id': request.vehicle_id,
                    'client_name': request.full_name
                }
            )
    
    # ============================================================
    # ✅ ACTION: CHANGER LE STATUT
    # ============================================================
    
    @action(detail=True, methods=['post'])
    def change_status(self, request, pk=None):
        """
        Changer le statut d'une demande client.
        """
        client_request = self.get_object()
        serializer = ClientRequestStatusUpdateSerializer(
            client_request, 
            data=request.data,
            context={'request': request}
        )
        serializer.is_valid(raise_exception=True)
        
        old_status = client_request.status
        new_status = serializer.validated_data['status']
        rejection_reason = serializer.validated_data.get('rejection_reason', '')
        
        # ✅ Mettre à jour le statut
        client_request.status = new_status
        if rejection_reason:
            client_request.rejection_reason = rejection_reason
        client_request.save()
        
        # ✅ Historique
        RequestHistory.objects.create(
            request=client_request,
            user=request.user,
            status_from=old_status,
            status_to=new_status,
            comment=rejection_reason or f"Statut changé de {old_status} à {new_status}"
        )
        
        # ✅ Notification au client
        self._notify_status_change(client_request, old_status, new_status, rejection_reason)
        
        # ✅ Log d'activité
        ActivityLog.objects.create(
            user=request.user,
            action='update',
            model_name='client_request',
            object_id=client_request.id,
            object_repr=str(client_request),
            data={
                'old_status': old_status,
                'new_status': new_status,
                'rejection_reason': rejection_reason
            }
        )
        
        return Response({
            'detail': f'Statut changé avec succès.',
            'status': new_status,
            'status_display': REQUEST_STATUS_LABELS.get(new_status, new_status)
        })
    
    def _notify_status_change(self, request, old_status, new_status, reason=''):
        """Notifier le client du changement de statut"""
        
        if new_status == RequestStatus.APPROVED:
            title = "✅ Demande approuvée"
            message = f"Votre demande {request.get_request_type_display()} pour {request.vehicle.full_name} a été approuvée."
        elif new_status == RequestStatus.REJECTED:
            title = "❌ Demande rejetée"
            message = f"Votre demande a été rejetée. Raison: {reason or 'Non spécifiée'}"
        elif new_status == RequestStatus.MEETING_REQUIRED:
            title = "📅 Entretien requis"
            message = "Veuillez vous présenter à notre agence avec votre carte nationale d'identité pour un entretien."
        elif new_status == RequestStatus.COMPLETED:
            title = "✓ Demande finalisée"
            message = f"Votre demande {request.get_request_type_display()} a été finalisée avec succès."
        else:
            title = f"Statut mis à jour: {REQUEST_STATUS_LABELS.get(new_status, new_status)}"
            message = f"Votre demande est maintenant {REQUEST_STATUS_LABELS.get(new_status, new_status)}."
        
        Notification.objects.create(
            user=request.user,
            type='account',
            title=title,
            message=message,
            data={
                'request_id': request.id,
                'old_status': old_status,
                'new_status': new_status,
                'rejection_reason': reason
            }
        )
    
    # ============================================================
    # ✅ ACTION: AJOUTER UN COMMENTAIRE
    # ============================================================
    
    @action(detail=True, methods=['post'])
    def add_comment(self, request, pk=None):
        """
        Ajouter un commentaire à une demande.
        """
        client_request = self.get_object()
        
        content = request.data.get('content')
        is_internal = request.data.get('is_internal', False)
        
        if not content:
            return Response(
                {'error': 'Le contenu du commentaire est requis.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        comment = RequestComment.objects.create(
            request=client_request,
            user=request.user,
            content=content,
            is_internal=is_internal
        )
        
        # ✅ Si commentaire externe, notifier le client
        if not is_internal:
            Notification.objects.create(
                user=client_request.user,
                type='service',
                title="Nouveau commentaire sur votre demande",
                message=content[:200],
                data={
                    'request_id': client_request.id,
                    'comment_id': comment.id
                }
            )
        
        serializer = RequestCommentSerializer(comment)
        return Response(serializer.data, status=status.HTTP_201_CREATED)
    
    # ============================================================
    # ✅ ACTION: OBTENIR LES COMMENTAIRES
    # ============================================================
    
    @action(detail=True, methods=['get'])
    def get_comments(self, request, pk=None):
        """
        Récupérer les commentaires d'une demande.
        """
        client_request = self.get_object()
        
        # Filtrer les commentaires internes pour les clients
        if request.user.user_type == 'client':
            comments = client_request.comments.filter(is_internal=False)
        else:
            comments = client_request.comments.all()
        
        comments = comments.order_by('created_at')
        serializer = RequestCommentSerializer(comments, many=True)
        return Response(serializer.data)
    
    # ============================================================
    # ✅ ACTION: OBTENIR L'HISTORIQUE
    # ============================================================
    
    @action(detail=True, methods=['get'])
    def get_history(self, request, pk=None):
        """
        Récupérer l'historique d'une demande.
        """
        client_request = self.get_object()
        history = client_request.history.all().order_by('-created_at')
        serializer = RequestHistorySerializer(history, many=True)
        return Response(serializer.data)
    
    # ============================================================
    # ✅ ACTION: MES DEMANDES (CLIENT)
    # ============================================================
    
    @action(detail=False, methods=['get'], url_path='my-requests')
    def my_requests(self, request):
        """
        Récupérer les demandes du client connecté.
        """
        if request.user.user_type != 'client' and not request.user.is_staff:
            return Response(
                {'error': 'Cette action est réservée aux clients.'},
                status=status.HTTP_403_FORBIDDEN
            )
        
        requests = ClientRequest.objects.filter(user=request.user)
        
        # Filtrer par statut
        status_filter = request.query_params.get('status')
        if status_filter:
            requests = requests.filter(status=status_filter)
        
        requests = requests.order_by('-created_at')
        page = self.paginate_queryset(requests)
        serializer = ClientRequestSerializer(page, many=True)
        return self.get_paginated_response(serializer.data)
    
    # ============================================================
    # ✅ ACTION: STATISTIQUES DES DEMANDES
    # ============================================================
    
    @action(detail=False, methods=['get'])
    def stats(self, request):
        """
        Récupérer les statistiques des demandes.
        """
        # Pour les agents, stats globales
        if request.user.user_type in ['admin', 'agent', 'manager'] or request.user.is_staff:
            queryset = ClientRequest.objects.all()
        else:
            # Pour les clients, stats personnelles
            queryset = ClientRequest.objects.filter(user=request.user)
        
        stats = {
            'total': queryset.count(),
            'pending': queryset.filter(status=RequestStatus.PENDING).count(),
            'in_review': queryset.filter(status=RequestStatus.IN_REVIEW).count(),
            'meeting_required': queryset.filter(status=RequestStatus.MEETING_REQUIRED).count(),
            'approved': queryset.filter(status=RequestStatus.APPROVED).count(),
            'rejected': queryset.filter(status=RequestStatus.REJECTED).count(),
            'completed': queryset.filter(status=RequestStatus.COMPLETED).count(),
        }
        
        # Par type de demande
        stats['by_type'] = {}
        for req_type in RequestType.values:
            stats['by_type'][req_type] = queryset.filter(request_type=req_type).count()
        
        return Response(stats)