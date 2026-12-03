"""Модуль c моделями приложения quiz"""

from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import models


validate_nonblank_title = RegexValidator(regex=r'\S', message='Введите название.', code='blank_title')


class Category(models.Model):
    """Модель категории вопросов"""

    title = models.CharField(max_length=100, validators=[validate_nonblank_title])

    def __str__(self) -> str:
        """Показать название категории."""
        return self.title


class Quiz(models.Model):
    """Модель квиза"""

    title = models.CharField(max_length=200, validators=[validate_nonblank_title])
    description = models.CharField(max_length=500, blank=True)

    def __str__(self) -> str:
        """Показать название квиза."""
        return self.title


class Difficulty(models.TextChoices):
    """Варианты сложностей для вопросов"""

    EASY = 'easy', 'Лёгкий'
    MEDIUM = 'medium', 'Средний'
    HARD = 'hard', 'Сложный'


def validate_answer_options(options: object) -> None:
    """Проверьте, что список содержит минимум две разные непустые строки."""
    if not isinstance(options, list) or len(options) < 2:
        raise ValidationError('Укажите массив из двух или более вариантов ответа.', code='invalid_options')
    if any(not isinstance(option, str) or not option.strip() for option in options):
        raise ValidationError('Каждый вариант ответа должен быть непустой строкой.', code='invalid_option')
    if len(set(options)) != len(options):
        raise ValidationError('Варианты ответа должны быть уникальными.', code='duplicate_options')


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

    def __str__(self) -> str:
        """Показать текст вопроса."""
        return self.text

    def clean(self) -> None:
        """Проверьте, что правильный ответ входит в список вариантов."""
        super().clean()
        if self.correct_answer and isinstance(self.options, list) and self.correct_answer not in self.options:
            raise ValidationError({'correct_answer': 'Правильный ответ должен быть одним из вариантов.'})
