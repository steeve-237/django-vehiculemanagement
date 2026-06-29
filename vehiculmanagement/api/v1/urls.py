"""
URLs pour l'API v1
"""

from django.urls import path, include
from rest_framework.routers import DefaultRouter
from rest_framework_simplejwt.views import (
    TokenObtainPairView,
    TokenRefreshView,
    TokenVerifyView
)

from . import views

router = DefaultRouter()

router.register(r'users', views.UserViewSet, basename='users')
router.register(r'brands', views.BrandViewSet, basename='brands')
router.register(r'categories', views.CategoryViewSet, basename='categories')
router.register(r'vehicle-models', views.VehicleModelViewSet, basename='vehicle-models')
router.register(r'vehicles', views.VehicleViewSet, basename='vehicles')
router.register(r'rentals', views.RentalViewSet, basename='rentals')
router.register(r'sales', views.SaleViewSet, basename='sales')
router.register(r'services', views.ServiceRequestViewSet, basename='services')
router.register(r'reviews', views.ReviewViewSet, basename='reviews')
router.register(r'notifications', views.NotificationViewSet, basename='notifications')
router.register(r'requests', views.ClientRequestViewSet, basename='requests')

urlpatterns = [
    # Authentification JWT
    path('auth/token/', views.CustomLoginView.as_view(), name='custom_token_obtain_pair'),
    path('auth/token/refresh/', TokenRefreshView.as_view(), name='token_refresh'),
    path('auth/token/verify/', TokenVerifyView.as_view(), name='token_verify'),
    
    # Utilisateur connecté
    path('users/me/', views.CurrentUserView.as_view(), name='current-user'),
    
    # Dashboard et statistiques
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),
    path('revenue-stats/', views.RevenueStatsView.as_view(), name='revenue-stats'),
    path('rentals/stats/', views.RentalStatsView.as_view(), name='rental-stats'),
    
    # ✅ ACTIVITÉS ET CHANGEMENTS
    path('activity-logs/', views.ActivityLogListView.as_view(), name='activity-logs'),
    # path('changes/', views.ChangesCheckView.as_view(), name='changes-check'),  # ✅ NOUVEAU
    
    # Statistiques véhicules
    path('vehicles/stats/', views.VehicleStatsView.as_view(), name='vehicle-stats'),
    
    # Router
    path('', include(router.urls)),
]