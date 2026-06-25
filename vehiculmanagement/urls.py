"""
URLs de l'application VehicleManagement
Version simplifiée
"""

from django.urls import include, path
from . import views

app_name = 'vehiculmanagement'

urlpatterns = [
    path('api/', include('vehiculmanagement.api.urls')),
]