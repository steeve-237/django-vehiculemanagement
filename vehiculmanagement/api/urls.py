"""
URLs principales de l'API
"""

from django.urls import path, include

app_name = 'api'

urlpatterns = [
    # API Version 1
    path('v1/', include('vehiculmanagement.api.v1.urls')),
]