"""Обработка ошибок сервисов в REST API."""

from django.core.exceptions import ObjectDoesNotExist, ValidationError as DjangoValidationError
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.fields import get_error_detail
from rest_framework.generics import GenericAPIView
from rest_framework.response import Response


class ServiceAPIView(GenericAPIView):
    """Представление, которое преобразует ошибки доступа к данным в ошибки API."""

    http_method_names = ('get', 'post', 'put', 'delete', 'head', 'options')
    lookup_field = 'id'

    def handle_exception(self, exc: Exception) -> Response:
        """Вернуть ответ API для ошибки поиска или валидации."""
        if isinstance(exc, ObjectDoesNotExist):
            exc = NotFound()
        elif isinstance(exc, DjangoValidationError):
            exc = ValidationError(get_error_detail(exc))
        return super().handle_exception(exc)
