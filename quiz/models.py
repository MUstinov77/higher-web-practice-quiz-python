"""Модуль c моделями приложения quiz"""

from django.core.exceptions import ValidationError
from django.db import models


class Category(models.Model):
    """Модель категории вопросов"""

    title = models.CharField(max_length=100)


class Quiz(models.Model):
    """Модель квиза"""

    title = models.CharField(max_length=200)
    description = models.CharField(max_length=500, blank=True)


class Difficulty(models.TextChoices):
    """Варианты сложностей для вопросов"""

    EASY = 'easy', 'Лёгкий'
    MEDIUM = 'medium', 'Средний'
    HARD = 'hard', 'Сложный'


def validate_answer_options(options: object) -> None:
    """Проверьте, что варианты ответа представлены массивом из двух или более элементов."""
    if not isinstance(options, list) or len(options) < 2:
        raise ValidationError('Укажите массив из двух или более вариантов ответа.', code='invalid_options')


class Question(models.Model):
    """Модель вопроса"""

    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='questions')
    quiz = models.ForeignKey(Quiz, on_delete=models.CASCADE, related_name='questions')
    text = models.CharField(max_length=500)
    description = models.CharField(max_length=500, blank=True)
    options = models.JSONField(validators=[validate_answer_options])
    correct_answer = models.TextField()
    explanation = models.CharField(max_length=250, blank=True)
    difficulty = models.CharField(max_length=6, choices=Difficulty.choices)

    def clean(self) -> None:
        """Проверьте, что правильный ответ входит в список вариантов."""
        super().clean()
        if self.correct_answer and isinstance(self.options, list) and self.correct_answer not in self.options:
            raise ValidationError({'correct_answer': 'Правильный ответ должен быть одним из вариантов.'})
