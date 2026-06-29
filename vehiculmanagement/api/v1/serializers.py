"""
Sérialiseurs pour l'API v1
"""

from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator
from django.contrib.auth.password_validation import validate_password
from django.db import transaction
from django.db.models import Count, Avg, Sum
from django.utils import timezone
from decimal import Decimal
from django.contrib.auth import authenticate
from rest_framework_simplejwt.tokens import RefreshToken

from vehiculmanagement.constants import REQUEST_STATUS_LABELS, REQUEST_TYPE_LABELS, RequestStatus, RequestType

from ...models import (
    ClientRequest, RequestComment, RequestHistory, User, Brand, Category, VehicleModel, Vehicle,
    Rental, Sale, ServiceRequest, Notification, Review,
    RentalHistory, ActivityLog
)



# ============================================================================
# SÉRIALISEURS DE BASE
# ============================================================================


class UserBaseSerializer(serializers.ModelSerializer):
    """Sérialiseur de base pour User"""
    
    full_name = serializers.SerializerMethodField()
    user_type_display = serializers.CharField(source='get_user_type_display', read_only=True)
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'first_name', 'last_name', 'full_name',
            'phone', 'address', 'city', 'country',
            'user_type', 'user_type_display', 'is_verified',
            'profile_picture', 'total_rentals', 'total_purchases',
            'total_spent', 'rating', 'is_active', 'date_joined', 'last_login'
        ]
        read_only_fields = ['id', 'date_joined', 'last_login']
    
    def get_full_name(self, obj):
        return obj.full_name

class AdminCreateUserSerializer(serializers.ModelSerializer):
    """
    ✅ Sérialiseur pour la création d'utilisateurs par l'admin.
    Permet de spécifier le user_type.
    """
    
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    
    class Meta:
        model = User
        fields = [
            'id', 'username', 'email', 'password',
            'first_name', 'last_name', 'phone', 'address', 'city', 'country',
            'user_type',  # ✅ L'admin peut spécifier le type
            'is_active', 'is_staff', 'is_superuser',
            'profile_picture', 'driver_license', 'identity_card',
            'language', 'email_notifications', 'sms_notifications',
        ]
        extra_kwargs = {
            'email': {'required': True},
            'user_type': {'required': True},  # ✅ Obligatoire pour l'admin
            'is_staff': {'default': False},
            'is_superuser': {'default': False},
        }
    
    def create(self, validated_data):
        """Création de l'utilisateur avec le rôle spécifié"""
        password = validated_data.pop('password', None)
        
        # ✅ Créer l'utilisateur avec le user_type spécifié
        user = User(**validated_data)
        if password:
            user.set_password(password)
        user.save()
        
        return user
    
    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if password:
            instance.set_password(password)
        
        instance.save()
        return instance

class CustomTokenObtainSerializer(serializers.Serializer):
    """
    ✅ Sérialiseur personnalisé pour la connexion avec username, email ou phone
    """
    username = serializers.CharField()  # Peut être username, email ou phone
    password = serializers.CharField(write_only=True)
    methode = serializers.CharField(write_only=True)
    
    def validate(self, attrs):
        username = attrs.get('username')
        password = attrs.get('password')
        methode = attrs.get('methode')

        print("bonjour")

        # print("dans le serialiser",password,username)
        
        if not username or not password:
            raise serializers.ValidationError(
                'Les deux champs sont requis.'
            )
        
        # ✅ Vérifier si c'est un email ou un numéro de téléphone
        user = None
        
        # 1. essayer par email
        if methode == 'email':
            try:
                user = User.objects.get(email=username)
            except User.DoesNotExist:
                pass
        
        # 2. Si pas trouvé, essayer par téléphone
        else:
            try:
                user = User.objects.get(phone=username)
            except User.DoesNotExist:
                pass
        
        # 2. Si toujours pas trouvé, utiliser authenticate
        if not user:
            user = authenticate(username=username, password=password)
        
        if not user:
            raise serializers.ValidationError(
                'Identifiants invalides.'
            )
        
        if not user.check_password(password):
            raise serializers.ValidationError(
                'Mot de passe incorrect.'
            )
        
        # ✅ Générer les tokens
        
        refresh = RefreshToken.for_user(user)
        
        
        return {
            'access': str(refresh.access_token),
            'refresh': str(refresh),
            'user': UserSerializer(user).data
        }


class UserSerializer(UserBaseSerializer):
    """Sérialiseur complet pour User avec création/mise à jour"""
    
    password = serializers.CharField(write_only=True, required=False, validators=[validate_password])
    
    class Meta(UserBaseSerializer.Meta):
        fields = UserBaseSerializer.Meta.fields + [
            'password','is_staff', 'is_superuser',
            'driver_license', 'identity_card', 'verification_code',
            'language', 'email_notifications', 'sms_notifications',
            'last_activity', 'created_at', 'updated_at'
        ]
        read_only_fields = UserBaseSerializer.Meta.read_only_fields + [
            'verification_code', 'last_activity', 'created_at', 'updated_at'
        ]
        extra_kwargs = {
            'email': {'required': True},
            'password': {'write_only': True, 'required': False},
        }
    
    def create(self, validated_data):
        password = validated_data.pop('password', None)
        
        user = User(**validated_data)
        if password:
            user.set_password(password)
        user.save()
        return user
    
    def update(self, instance, validated_data):
        password = validated_data.pop('password', None)
        
        for attr, value in validated_data.items():
            setattr(instance, attr, value)
        
        if password:
            instance.set_password(password)
        
        instance.save()
        return instance


class BrandSerializer(serializers.ModelSerializer):
    """Sérialiseur pour Brand"""
    
    vehicle_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Brand
        fields = [
            'id', 'name', 'logo', 'country', 'description',
            'vehicle_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_vehicle_count(self, obj):
        return obj.models.aggregate(
            count=Count('vehicles')
        )['count'] or 0


class CategorySerializer(serializers.ModelSerializer):
    """Sérialiseur pour Category"""
    
    parent_name = serializers.CharField(source='parent.name', read_only=True)
    children_count = serializers.SerializerMethodField()
    
    class Meta:
        model = Category
        fields = [
            'id', 'name', 'slug', 'description', 'icon', 'image',
            'parent', 'parent_name', 'is_active', 'order',
            'children_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_children_count(self, obj):
        return obj.children.count()


class VehicleModelSerializer(serializers.ModelSerializer):
    """Sérialiseur pour VehicleModel"""
    
    brand_name = serializers.CharField(source='brand.name', read_only=True)
    category_name = serializers.CharField(source='category.name', read_only=True)
    vehicles_count = serializers.SerializerMethodField()
    
    class Meta:
        model = VehicleModel
        fields = [
            'id', 'brand', 'brand_name', 'category', 'category_name',
            'name', 'year', 'engine_size', 'horsepower', 'fuel_type',
            'vehicles_count', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_vehicles_count(self, obj):
        return obj.vehicles.count()


# ============================================================================
# SÉRIALISEURS PRINCIPAUX
# ============================================================================

class VehicleSimpleSerializer(serializers.ModelSerializer):
    """Sérialiseur simple pour la liste des véhicules"""
    
    brand_name = serializers.CharField(source='model.brand.name', read_only=True)
    model_name = serializers.CharField(source='model.name', read_only=True)
    category_name = serializers.CharField(source='model.category.name', read_only=True)
    full_name = serializers.SerializerMethodField()
    is_available = serializers.SerializerMethodField()
    total_rentals = serializers.IntegerField(default=0)
    
    class Meta:
        model = Vehicle
        fields = [
            'id', 'full_name', 'brand_name', 'model_name', 'category_name',
            'license_plate', 'color',
            'mileage', 'fuel_type', 'transmission', 'seats', 'doors',
            'rental_price_per_day', 'rental_price_per_week', 'rental_price_per_month',
            'sale_price', 'deposit_amount',
            'location',
            'status', 'is_available_for_rent', 'is_available_for_sale',
            'is_available', 'is_active', 'is_featured',
            'main_image', 'images',
            'rating', 'total_rentals', 'total_revenue',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_full_name(self, obj):
        return obj.full_name
    
    def get_is_available(self, obj):
        return obj.is_available()
    
    def get_total_rentals(self, obj):
        return obj.total_rentals or 0


class VehicleSerializer(serializers.ModelSerializer):
    """Sérialiseur complet pour le détail d'un véhicule"""
    
    model_name = serializers.CharField(source='model.name', read_only=True)
    brand_name = serializers.CharField(source='model.brand.name', read_only=True)
    category_name = serializers.CharField(source='model.category.name', read_only=True)
    model_details = VehicleModelSerializer(source='model', read_only=True)
    is_available = serializers.SerializerMethodField()
    average_rating = serializers.SerializerMethodField()
    total_reviews = serializers.SerializerMethodField()
    
    rental_price_per_day_formatted = serializers.SerializerMethodField()
    rental_price_per_week_formatted = serializers.SerializerMethodField()
    rental_price_per_month_formatted = serializers.SerializerMethodField()
    sale_price_formatted = serializers.SerializerMethodField()
    deposit_amount_formatted = serializers.SerializerMethodField()
    
    class Meta:
        model = Vehicle
        fields = [
            'id', 'model', 'model_name', 'brand_name', 'category_name',
            'model_details',
            'license_plate', 'color',
            'mileage', 'fuel_type', 'transmission', 'seats', 'doors',
            'rental_price_per_day', 'rental_price_per_day_formatted',
            'rental_price_per_week', 'rental_price_per_week_formatted',
            'rental_price_per_month', 'rental_price_per_month_formatted',
            'sale_price', 'sale_price_formatted',
            'deposit_amount', 'deposit_amount_formatted',
            'location', 'description', 'features',
            'status', 'is_available_for_rent', 'is_available_for_sale',
            'is_available', 'is_active', 'is_featured',
            'main_image', 'images',
            'registration_document', 'insurance_document',
            'last_maintenance_date', 'next_maintenance_date',
            'total_rentals', 'total_revenue',
            'rating', 'average_rating', 'total_reviews',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'total_rentals', 'total_revenue', 'rating',
            'created_at', 'updated_at'
        ]
    
    def get_is_available(self, obj):
        return obj.is_available()
    
    def get_average_rating(self, obj):
        reviews = obj.reviews.filter(is_approved=True)
        if reviews.exists():
            avg = reviews.aggregate(avg=Avg('rating'))['avg']
            return avg or 0
        return 0
    
    def get_total_reviews(self, obj):
        return obj.reviews.filter(is_approved=True).count()
    
    def get_rental_price_per_day_formatted(self, obj):
        return f"{obj.rental_price_per_day:,.0f} FCFA"
    
    def get_rental_price_per_week_formatted(self, obj):
        if obj.rental_price_per_week:
            return f"{obj.rental_price_per_week:,.0f} FCFA"
        return None
    
    def get_rental_price_per_month_formatted(self, obj):
        if obj.rental_price_per_month:
            return f"{obj.rental_price_per_month:,.0f} FCFA"
        return None
    
    def get_sale_price_formatted(self, obj):
        if obj.sale_price:
            return f"{obj.sale_price:,.0f} FCFA"
        return None
    
    def get_deposit_amount_formatted(self, obj):
        return f"{obj.deposit_amount:,.0f} FCFA"


# ============================================================================
# SÉRIALISEURS DE LOCATION
# ============================================================================

class RentalSerializer(serializers.ModelSerializer):
    """Sérialiseur pour Rental"""
    
    user_details = UserBaseSerializer(source='user', read_only=True)
    vehicle_details = VehicleSimpleSerializer(source='vehicle', read_only=True)
    agent_details = UserBaseSerializer(source='agent', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    price_per_day_formatted = serializers.SerializerMethodField()
    subtotal_formatted = serializers.SerializerMethodField()
    tax_formatted = serializers.SerializerMethodField()
    discount_formatted = serializers.SerializerMethodField()
    late_fee_formatted = serializers.SerializerMethodField()
    total_price_formatted = serializers.SerializerMethodField()
    
    days_remaining = serializers.SerializerMethodField()
    is_overdue = serializers.SerializerMethodField()
    
    class Meta:
        model = Rental
        fields = [
            'id', 'user', 'user_details', 'vehicle', 'vehicle_details',
            'agent', 'agent_details',
            'start_date', 'end_date', 'actual_return_date',
            'pickup_location', 'return_location',
            'price_per_day', 'price_per_day_formatted',
            'days', 'subtotal', 'subtotal_formatted',
            'tax', 'tax_formatted',
            'discount', 'discount_formatted',
            'late_fee', 'late_fee_formatted',
            'total_price', 'total_price_formatted',
            'status', 'status_display',
            'payment_method', 'payment_reference',
            'is_paid', 'deposit_paid', 'deposit_refunded',
            'contract_signed', 'contract_file',
            'notes', 'days_remaining', 'is_overdue',
            'created_at', 'updated_at'
        ]
        read_only_fields = [
            'id', 'days', 'subtotal', 'tax', 'discount',
            'late_fee', 'total_price', 'created_at', 'updated_at'
        ]
    
    def get_price_per_day_formatted(self, obj):
        return f"{obj.price_per_day:,.0f} FCFA"
    
    def get_subtotal_formatted(self, obj):
        return f"{obj.subtotal:,.0f} FCFA"
    
    def get_tax_formatted(self, obj):
        return f"{obj.tax:,.0f} FCFA"
    
    def get_discount_formatted(self, obj):
        return f"{obj.discount:,.0f} FCFA"
    
    def get_late_fee_formatted(self, obj):
        return f"{obj.late_fee:,.0f} FCFA"
    
    def get_total_price_formatted(self, obj):
        return f"{obj.total_price:,.0f} FCFA"
    
    def get_days_remaining(self, obj):
        if obj.status in ['confirmed', 'ongoing'] and obj.end_date > timezone.now():
            delta = obj.end_date - timezone.now()
            return delta.days
        return 0
    
    def get_is_overdue(self, obj):
        return obj.status == 'ongoing' and obj.end_date < timezone.now()
    
    def validate(self, data):
        start_date = data.get('start_date')
        end_date = data.get('end_date')
        vehicle = data.get('vehicle')
        
        if start_date and end_date and start_date >= end_date:
            raise serializers.ValidationError({
                'end_date': 'La date de fin doit être postérieure à la date de début.'
            })
        
        if vehicle and start_date and end_date:
            if not vehicle.is_available(start_date, end_date):
                raise serializers.ValidationError({
                    'vehicle': 'Ce véhicule n\'est pas disponible pour cette période.'
                })
        
        return data
    
    def create(self, validated_data):
        validated_data.pop('vehicle_details', None)
        validated_data.pop('user_details', None)
        
        with transaction.atomic():
            rental = Rental.objects.create(**validated_data)
            rental.calculate_total()
            rental.save()
            
            vehicle = rental.vehicle
            vehicle.status = 'reserved'
            vehicle.save()
            
            RentalHistory.objects.create(
                rental=rental,
                status=rental.status,
                notes="Location créée"
            )
            
            return rental


class RentalStatsSerializer(serializers.Serializer):
    """
    ✅ Sérialiseur dédié pour les statistiques des locations.
    Avec validation, formatage et documentation automatique.
    """
    
    # ============================================================
    # STATISTIQUES DE BASE
    # ============================================================
    total = serializers.IntegerField(
        min_value=0,
        help_text="Nombre total de locations"
    )
    pending = serializers.IntegerField(
        min_value=0,
        help_text="Locations en attente"
    )
    confirmed = serializers.IntegerField(
        min_value=0,
        help_text="Locations confirmées"
    )
    ongoing = serializers.IntegerField(
        min_value=0,
        help_text="Locations en cours"
    )
    completed = serializers.IntegerField(
        min_value=0,
        help_text="Locations terminées"
    )
    cancelled = serializers.IntegerField(
        min_value=0,
        help_text="Locations annulées"
    )
    overdue = serializers.IntegerField(
        min_value=0,
        help_text="Locations en retard"
    )
    active_rentals = serializers.IntegerField(
        min_value=0,
        help_text="Locations actives (en cours)"
    )
    
    # ============================================================
    # REVENUS AVEC FORMATAGE
    # ============================================================
    total_revenue = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Revenus totaux (FCFA)"
    )
    period_revenue = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Revenus de la période (FCFA)"
    )
    previous_period_revenue = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Revenus de la période précédente (FCFA)"
    )
    
    # ============================================================
    # PAIEMENTS
    # ============================================================
    paid = serializers.IntegerField(
        min_value=0,
        help_text="Locations payées"
    )
    unpaid = serializers.IntegerField(
        min_value=0,
        help_text="Locations non payées"
    )
    paid_amount = serializers.DecimalField(
        max_digits=12,
        decimal_places=2,
        help_text="Montant total payé (FCFA)"
    )
    
    # ============================================================
    # MOYENNES
    # ============================================================
    avg_days = serializers.DecimalField(
        max_digits=5,
        decimal_places=1,
        help_text="Durée moyenne des locations (jours)"
    )
    
    # ============================================================
    # CHANGEMENTS
    # ============================================================
    changes = serializers.DictField(
        child=serializers.IntegerField(),
        help_text="Évolution en pourcentage"
    )
    
    # ============================================================
    # PÉRIODE
    # ============================================================
    period = serializers.ChoiceField(
        choices=['week', 'month', 'year'],
        help_text="Période d'analyse"
    )
    start_date = serializers.DateTimeField(
        help_text="Date de début de la période"
    )
    end_date = serializers.DateTimeField(
        help_text="Date de fin de la période"
    )
    
    # ============================================================
    # CHAMPS FORMATÉS (pour le frontend)
    # ============================================================
    total_revenue_formatted = serializers.SerializerMethodField()
    period_revenue_formatted = serializers.SerializerMethodField()
    paid_amount_formatted = serializers.SerializerMethodField()
    occupation_rate = serializers.SerializerMethodField()
    
    def get_total_revenue_formatted(self, obj):
        """Formatage des revenus totaux"""
        return f"{obj['total_revenue']:,.0f} FCFA"
    
    def get_period_revenue_formatted(self, obj):
        """Formatage des revenus de la période"""
        return f"{obj['period_revenue']:,.0f} FCFA"
    
    def get_paid_amount_formatted(self, obj):
        """Formatage du montant payé"""
        return f"{obj['paid_amount']:,.0f} FCFA"
    
    def get_occupation_rate(self, obj):
        """Taux d'occupation (locations actives / total)"""
        if obj['total'] == 0:
            return 0
        return round((obj['active_rentals'] / obj['total']) * 100)
    
    # ============================================================
    # VALIDATION PERSONNALISÉE
    # ============================================================
    def validate(self, data):
        """Validation croisée des données"""
        # ✅ Vérifier que pending + confirmed + ongoing + completed + cancelled + overdue = total
        total_calc = (
            data.get('pending', 0) +
            data.get('confirmed', 0) +
            data.get('ongoing', 0) +
            data.get('completed', 0) +
            data.get('cancelled', 0) +
            data.get('overdue', 0)
        )
        
        if total_calc != data.get('total', 0):
            # C'est une incohérence, mais on ne bloque pas, on log juste
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(
                f"Incohérence dans les statistiques: total={data.get('total')}, "
                f"somme des statuts={total_calc}"
            )
        
        return data

class RentalHistorySerializer(serializers.ModelSerializer):
    """Sérialiseur pour RentalHistory"""
    
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    changed_by_name = serializers.CharField(source='changed_by.full_name', read_only=True)
    
    class Meta:
        model = RentalHistory
        fields = [
            'id', 'rental', 'status', 'status_display',
            'changed_by', 'changed_by_name', 'notes', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']


# ============================================================================
# SÉRIALISEURS DE VENTE
# ============================================================================

class SaleSerializer(serializers.ModelSerializer):
    """Sérialiseur pour Sale"""
    
    user_details = UserBaseSerializer(source='user', read_only=True)
    vehicle_details = VehicleSimpleSerializer(source='vehicle', read_only=True)
    agent_details = UserBaseSerializer(source='agent', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    
    sale_price_formatted = serializers.SerializerMethodField()
    tax_formatted = serializers.SerializerMethodField()
    discount_formatted = serializers.SerializerMethodField()
    total_price_formatted = serializers.SerializerMethodField()
    
    class Meta:
        model = Sale
        fields = [
            'id', 'user', 'user_details', 'vehicle', 'vehicle_details',
            'agent', 'agent_details',
            'sale_price', 'sale_price_formatted',
            'tax', 'tax_formatted',
            'discount', 'discount_formatted',
            'total_price', 'total_price_formatted',
            'status', 'status_display',
            'payment_method', 'payment_reference',
            'is_paid', 'contract_signed', 'contract_file',
            'delivery_date', 'notes',
            'sale_date', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'total_price', 'sale_date', 'created_at', 'updated_at']
    
    def get_sale_price_formatted(self, obj):
        return f"{obj.sale_price:,.0f} FCFA"
    
    def get_tax_formatted(self, obj):
        return f"{obj.tax:,.0f} FCFA"
    
    def get_discount_formatted(self, obj):
        return f"{obj.discount:,.0f} FCFA"
    
    def get_total_price_formatted(self, obj):
        return f"{obj.total_price:,.0f} FCFA"
    
    def create(self, validated_data):
        with transaction.atomic():
            sale = Sale.objects.create(**validated_data)
            sale.save()
            
            vehicle = sale.vehicle
            vehicle.status = 'sold'
            vehicle.is_available_for_rent = False
            vehicle.is_available_for_sale = False
            vehicle.save()
            
            return sale


# ============================================================================
# SÉRIALISEURS DE SERVICE
# ============================================================================

class ServiceRequestSerializer(serializers.ModelSerializer):
    """Sérialiseur pour ServiceRequest"""
    
    user_details = UserBaseSerializer(source='user', read_only=True)
    vehicle_details = VehicleSimpleSerializer(source='vehicle', read_only=True)
    rental_details = RentalSerializer(source='rental', read_only=True)
    
    service_type_display = serializers.CharField(source='get_service_type_display', read_only=True)
    status_display = serializers.CharField(source='get_status_display', read_only=True)
    priority_display = serializers.CharField(source='get_priority_display', read_only=True)
    
    estimated_cost_formatted = serializers.SerializerMethodField()
    actual_cost_formatted = serializers.SerializerMethodField()
    
    class Meta:
        model = ServiceRequest
        fields = [
            'id', 'user', 'user_details', 'vehicle', 'vehicle_details',
            'rental', 'rental_details',
            'service_type', 'service_type_display',
            'description', 'priority', 'priority_display',
            'status', 'status_display',
            'scheduled_date', 'completed_date',
            'estimated_cost', 'estimated_cost_formatted',
            'actual_cost', 'actual_cost_formatted',
            'technician_notes', 'user_notes',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_estimated_cost_formatted(self, obj):
        if obj.estimated_cost:
            return f"{obj.estimated_cost:,.0f} FCFA"
        return None
    
    def get_actual_cost_formatted(self, obj):
        if obj.actual_cost:
            return f"{obj.actual_cost:,.0f} FCFA"
        return None


# ============================================================================
# SÉRIALISEURS D'AVIS
# ============================================================================

class ReviewSerializer(serializers.ModelSerializer):
    """Sérialiseur pour Review"""
    
    user_details = UserBaseSerializer(source='user', read_only=True)
    vehicle_details = VehicleSimpleSerializer(source='vehicle', read_only=True)
    rental_details = RentalSerializer(source='rental', read_only=True)
    
    reply_date_formatted = serializers.DateTimeField(source='reply_date', format='%d/%m/%Y %H:%M', read_only=True)
    
    class Meta:
        model = Review
        fields = [
            'id', 'user', 'user_details', 'vehicle', 'vehicle_details',
            'rental', 'rental_details',
            'rating', 'comment', 'reply', 'reply_date',
            'reply_date_formatted', 'is_approved',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def validate(self, data):
        user = data.get('user')
        vehicle = data.get('vehicle')
        
        if user and vehicle:
            if Review.objects.filter(user=user, vehicle=vehicle).exists():
                raise serializers.ValidationError({
                    'vehicle': 'Vous avez déjà laissé un avis pour ce véhicule.'
                })
        
        return data


# ============================================================================
# SÉRIALISEURS DE NOTIFICATION
# ============================================================================

class NotificationSerializer(serializers.ModelSerializer):
    """Sérialiseur pour Notification"""
    
    user_details = UserBaseSerializer(source='user', read_only=True)
    type_display = serializers.CharField(source='get_type_display', read_only=True)
    
    sent_at_formatted = serializers.DateTimeField(source='sent_at', format='%d/%m/%Y %H:%M', read_only=True)
    read_at_formatted = serializers.DateTimeField(source='read_at', format='%d/%m/%Y %H:%M', read_only=True)
    
    class Meta:
        model = Notification
        fields = [
            'id', 'user', 'user_details', 'type', 'type_display',
            'title', 'message', 'link', 'data',
            'is_read', 'is_sent',
            'sent_at', 'sent_at_formatted',
            'read_at', 'read_at_formatted',
            'created_at'
        ]
        read_only_fields = ['id', 'created_at']


# ============================================================================
# SÉRIALISEURS D'ACTIVITÉ
# ============================================================================

class ActivityLogSerializer(serializers.ModelSerializer):
    """Sérialiseur pour ActivityLog"""
    
    user_details = UserBaseSerializer(source='user', read_only=True)
    action_display = serializers.CharField(source='get_action_display', read_only=True)
    
    created_at_formatted = serializers.DateTimeField(source='created_at', format='%d/%m/%Y %H:%M:%S', read_only=True)
    
    class Meta:
        model = ActivityLog
        fields = [
            'id', 'user', 'user_details',
            'action', 'action_display',
            'model_name', 'object_id', 'object_repr',
            'data', 'ip_address', 'user_agent',
            'created_at', 'created_at_formatted'
        ]
        read_only_fields = ['id', 'created_at']


# ============================================================================
# SÉRIALISEURS POUR STATISTIQUES
# ============================================================================

class DashboardStatsSerializer(serializers.Serializer):
    """Sérialiseur pour les statistiques du tableau de bord"""
    
    total_users = serializers.IntegerField()
    total_vehicles = serializers.IntegerField()
    total_rentals = serializers.IntegerField()
    total_sales = serializers.IntegerField()
    active_rentals = serializers.IntegerField()
    total_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    monthly_revenue = serializers.DecimalField(max_digits=12, decimal_places=2)
    pending_services = serializers.IntegerField()
    
    recent_activity = ActivityLogSerializer(many=True)
    recent_rentals = RentalSerializer(many=True)
    popular_vehicles = VehicleSimpleSerializer(many=True)


class RevenueStatsSerializer(serializers.Serializer):
    """Sérialiseur pour les statistiques de revenus"""
    
    period = serializers.CharField()
    total = serializers.DecimalField(max_digits=12, decimal_places=2)
    rentals = serializers.DecimalField(max_digits=12, decimal_places=2)
    sales = serializers.DecimalField(max_digits=12, decimal_places=2)
    services = serializers.DecimalField(max_digits=12, decimal_places=2)

# ============================================================================
# SÉRIALISEURS POUR LES DEMANDES CLIENTS
# ============================================================================

class RequestCommentSerializer(serializers.ModelSerializer):
    """Sérialiseur pour les commentaires de demande"""
    
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    user_avatar = serializers.CharField(source='user.profile_picture', read_only=True)
    
    class Meta:
        model = RequestComment
        fields = [
            'id', 'request', 'user', 'user_name', 'user_avatar',
            'content', 'is_internal', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

class RequestHistorySerializer(serializers.ModelSerializer):
    """Sérialiseur pour l'historique des demandes"""
    
    user_name = serializers.CharField(source='user.full_name', read_only=True)
    status_from_display = serializers.CharField(source='get_status_from_display', read_only=True)
    status_to_display = serializers.CharField(source='get_status_to_display', read_only=True)
    
    class Meta:
        model = RequestHistory
        fields = [
            'id', 'request', 'user', 'user_name',
            'status_from', 'status_from_display',
            'status_to', 'status_to_display',
            'comment', 'created_at'
        ]
        read_only_fields = ['id', 'created_at']

class ClientRequestSerializer(serializers.ModelSerializer):
    """Sérialiseur principal pour les demandes clients"""
    
    # Champs enrichis
    user_details = UserBaseSerializer(source='user', read_only=True)
    vehicle_details = VehicleSimpleSerializer(source='vehicle', read_only=True)
    agent_details = UserBaseSerializer(source='agent', read_only=True)
    
    # Champs calculés
    request_type_display = serializers.SerializerMethodField()
    status_display = serializers.SerializerMethodField()
    status_color = serializers.SerializerMethodField()
    
    # Relations
    comments = RequestCommentSerializer(many=True, read_only=True)
    history = RequestHistorySerializer(many=True, read_only=True)
    
    class Meta:
        model = ClientRequest
        fields = [
            'id',
            'user', 'user_details',
            'vehicle', 'vehicle_details',
            'agent', 'agent_details',
            'request_type', 'request_type_display',
            'status', 'status_display', 'status_color',
            'full_name', 'phone', 'email',
            'identity_number', 'address',
            'additional_info',
            'documents',
            'rejection_reason',
            'meeting_scheduled_at', 'meeting_notes',
            'comments',
            'history',
            'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'created_at', 'updated_at']
    
    def get_request_type_display(self, obj):
        return REQUEST_TYPE_LABELS.get(obj.request_type, obj.request_type)
    
    def get_status_display(self, obj):
        return REQUEST_STATUS_LABELS.get(obj.status, obj.status)
    
    def get_status_color(self, obj):
        from ...constants import REQUEST_STATUS_COLORS
        return REQUEST_STATUS_COLORS.get(obj.status, 'secondary')

class ClientRequestCreateSerializer(serializers.ModelSerializer):
    """Sérialiseur pour la création d'une demande client"""
    
    class Meta:
        model = ClientRequest
        fields = [
            'vehicle',
            'request_type',
            'full_name', 'phone', 'email',
            'identity_number', 'address',
            'additional_info',
            'documents',
        ]
    
    def validate(self, data):
        """Validation personnalisée"""
        # Vérifier que le véhicule existe et est actif
        vehicle = data.get('vehicle')
        if vehicle and not vehicle.is_active:
            raise serializers.ValidationError({
                'vehicle': 'Ce véhicule n\'est pas disponible.'
            })
        
        # Vérifier que le type de demande est valide
        request_type = data.get('request_type')
        if request_type not in dict(RequestType.choices):
            raise serializers.ValidationError({
                'request_type': 'Type de demande invalide.'
            })
        
        return data

class ClientRequestUpdateSerializer(serializers.ModelSerializer):
    """Sérialiseur pour la mise à jour d'une demande client"""
    
    class Meta:
        model = ClientRequest
        fields = [
            'status',
            'agent',
            'rejection_reason',
            'meeting_scheduled_at',
            'meeting_notes',
            'additional_info',
            'documents',
        ]
    
    def validate(self, data):
        """Validation personnalisée"""
        # Si le statut est REJECTED, la raison est obligatoire
        if data.get('status') == RequestStatus.REJECTED:
            if not data.get('rejection_reason') and not self.instance.rejection_reason:
                raise serializers.ValidationError({
                    'rejection_reason': 'La raison du rejet est obligatoire.'
                })
        
        # Vérifier la transition de statut
        if 'status' in data and self.instance:
            new_status = data['status']
            if not self.instance.can_transition_to(new_status):
                raise serializers.ValidationError({
                    'status': f'Transition de {self.instance.status} à {new_status} non autorisée.'
                })
        
        return data

class ClientRequestStatusUpdateSerializer(serializers.ModelSerializer):
    """Sérialiseur pour le changement de statut"""
    
    class Meta:
        model = ClientRequest
        fields = ['status', 'rejection_reason']
    
    def validate(self, data):
        # Si le statut est REJECTED, la raison est obligatoire
        if data.get('status') == RequestStatus.REJECTED:
            if not data.get('rejection_reason'):
                raise serializers.ValidationError({
                    'rejection_reason': 'La raison du rejet est obligatoire.'
                })
        
        # Vérifier la transition
        if 'status' in data and self.instance:
            if not self.instance.can_transition_to(data['status']):
                raise serializers.ValidationError({
                    'status': f'Transition non autorisée.'
                })
        
        return data