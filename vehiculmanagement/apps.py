"""
Configuration de l'application VehicleManagement
Version simplifiée
"""

from django.apps import AppConfig
from django.utils.translation import gettext_lazy as _


class VehicleManagementConfig(AppConfig):
    """
    Configuration de l'application VehicleManagement
    """
    
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'vehiculmanagement'
    verbose_name = _('Gestion des Véhicules')
    
    def ready(self):
        """
        Code exécuté au démarrage de l'application
        """
        # Importer les signaux
        try:
            import vehiculmanagement.signals
        except ImportError:
            pass