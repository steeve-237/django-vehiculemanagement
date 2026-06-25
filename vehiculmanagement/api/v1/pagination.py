"""
Pagination personnalisée pour l'API v1
"""

from rest_framework.pagination import (
    PageNumberPagination,
    LimitOffsetPagination,
    CursorPagination
)
from rest_framework.response import Response


class StandardResultsSetPagination(PageNumberPagination):
    """
    Pagination standard avec page et taille de page personnalisables.
    Compatible avec les paramètres page et page_size.
    """
    
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100
    page_query_param = 'page'
    
    def get_paginated_response(self, data):
        return Response({
            'count': self.page.paginator.count,
            'total_pages': self.page.paginator.num_pages,
            'current_page': self.page.number,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
            'results': data,
            'page_size': self.get_page_size(self.request)
        })


class LargeResultsSetPagination(PageNumberPagination):
    """
    Pagination avec une plus grande taille de page.
    """
    
    page_size = 50
    page_size_query_param = 'page_size'
    max_page_size = 500
    page_query_param = 'page'


class SmallResultsSetPagination(PageNumberPagination):
    """
    Pagination avec une plus petite taille de page.
    """
    
    page_size = 10
    page_size_query_param = 'page_size'
    max_page_size = 50
    page_query_param = 'page'


class CustomLimitOffsetPagination(LimitOffsetPagination):
    """
    ✅ Pagination utilisant les paramètres limit et offset.
    ✅ Compatible avec le frontend qui utilise limit et offset.
    ✅ Retourne une structure normalisée avec count et results.
    """
    
    default_limit = 20
    max_limit = 100
    limit_query_param = 'limit'
    offset_query_param = 'offset'
    
    def get_paginated_response(self, data):
        """
        ✅ Normalise la réponse pour le frontend.
        ✅ Structure: { count, results, limit, offset, next, previous }
        """
        return Response({
            'count': self.count,
            'results': data,
            'limit': self.limit,
            'offset': self.offset,
            'next': self.get_next_link(),
            'previous': self.get_previous_link(),
        })
    
    def get_next_link(self):
        """
        ✅ Génère le lien pour la page suivante.
        """
        if self.offset + self.limit >= self.count:
            return None
        return self.request.build_absolute_uri(
            f"{self.request.path}?limit={self.limit}&offset={self.offset + self.limit}"
        )
    
    def get_previous_link(self):
        """
        ✅ Génère le lien pour la page précédente.
        """
        if self.offset <= 0:
            return None
        previous_offset = max(self.offset - self.limit, 0)
        return self.request.build_absolute_uri(
            f"{self.request.path}?limit={self.limit}&offset={previous_offset}"
        )


class CustomCursorPagination(CursorPagination):
    """
    Pagination utilisant un curseur pour une navigation efficace.
    """
    
    page_size = 20
    cursor_query_param = 'cursor'
    ordering = '-created_at'
    page_size_query_param = 'page_size'
    max_page_size = 100


# ============================================================================
# ✅ FABRIQUE DE PAGINATION
# ============================================================================

def get_pagination_class(pagination_type: str = 'standard'):
    """
    ✅ Retourne la classe de pagination appropriée.
    
    Args:
        pagination_type: 'standard', 'large', 'small', 'limit_offset', 'cursor'
    
    Returns:
        Classe de pagination
    """
    pagination_map = {
        'standard': StandardResultsSetPagination,
        'large': LargeResultsSetPagination,
        'small': SmallResultsSetPagination,
        'limit_offset': CustomLimitOffsetPagination,
        'cursor': CustomCursorPagination,
    }
    return pagination_map.get(pagination_type, StandardResultsSetPagination)