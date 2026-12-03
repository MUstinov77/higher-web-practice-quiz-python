"""Модуль с контроллерами для категорий"""

from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.request import Request
from rest_framework.response import Response

from quiz.models import Category
from quiz.serializers import CategorySerializer
from quiz.services.category import CategoryService
from quiz.views.base import ServiceAPIView


class CategoryCollectionView(ServiceAPIView, ListCreateAPIView):
    """Список и создание категорий."""

    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def list(self, request: Request, *args, **kwargs) -> Response:
        """Получить все категории."""
        categories = CategoryService().list_categories()
        return Response(self.get_serializer(categories, many=True).data)


class CategoryDetailView(ServiceAPIView, RetrieveUpdateDestroyAPIView):
    """Получение, обновление и удаление категории."""

    queryset = Category.objects.all()
    serializer_class = CategorySerializer

    def get_object(self) -> Category:
        """Найти категорию по идентификатору из маршрута."""
        category = CategoryService().get_category(self.kwargs['id'])
        self.check_object_permissions(self.request, category)
        return category

    def perform_destroy(self, instance: Category) -> None:
        """Удалить категорию через сервис."""
        CategoryService().delete_category(instance.pk)
