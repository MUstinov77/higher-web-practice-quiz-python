"""Модуль с реализацией сервиса категорий"""

from quiz.dao import AbstractCategoryService
from quiz.models import Category


class CategoryService(AbstractCategoryService):
    """Реализация сервиса для категорий"""

    def list_categories(self) -> list[Category]:
        """Получить список категорий."""
        return list(Category.objects.order_by('pk'))

    def get_category(self, category_id: int) -> Category:
        """Получить категорию по идентификатору."""
        return Category.objects.get(pk=category_id)

    def create_category(self, title: str) -> Category:
        """Создать категорию."""
        category = Category(title=title)
        category.full_clean()
        category.save()
        return category

    def update_category(self, category_id: int, data: dict) -> Category:
        """Обновить название категории, если оно передано."""
        category = self.get_category(category_id)
        if 'title' in data:
            category.title = data['title']
            category.full_clean()
            category.save(update_fields=['title'])
        return category

    def delete_category(self, category_id: int) -> None:
        """Удалить категорию по идентификатору."""
        self.get_category(category_id).delete()
