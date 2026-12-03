"""Модуль c сериализаторами"""

from drf_yasg import openapi
from rest_framework import serializers

from quiz.models import Category, Question, Quiz, validate_answer_options
from quiz.services.category import CategoryService
from quiz.services.question import QuestionService
from quiz.services.quiz import QuizService


class CategorySerializer(serializers.ModelSerializer):
    """Сериализатор для категорий"""

    class Meta:
        """Поля категории в API."""

        model = Category
        fields = ('id', 'title')

    def create(self, validated_data: dict) -> Category:
        """Создать категорию через сервис."""
        return CategoryService().create_category(validated_data['title'])

    def update(self, instance: Category, validated_data: dict) -> Category:
        """Обновить категорию через сервис."""
        return CategoryService().update_category(instance.pk, validated_data)


class AnswerOptionsField(serializers.JSONField):
    """JSON-массив вариантов ответа."""

    class Meta:
        """Формат вариантов ответа в Swagger."""

        swagger_schema_fields = {
            'type': openapi.TYPE_ARRAY,
            'items': openapi.Items(type=openapi.TYPE_STRING),
            'min_items': 2,
            'unique_items': True,
        }


class QuestionSerializer(serializers.ModelSerializer):
    """Сериализатор для вопросов"""

    category_id = serializers.PrimaryKeyRelatedField(
        source='category',
        queryset=Category.objects.all(),
        pk_field=serializers.IntegerField(min_value=1),
    )
    quiz_id = serializers.PrimaryKeyRelatedField(
        source='quiz',
        queryset=Quiz.objects.all(),
        pk_field=serializers.IntegerField(min_value=1),
    )
    options = AnswerOptionsField(validators=[validate_answer_options])

    class Meta:
        """Поля вопроса в API."""

        model = Question
        fields = (
            'id', 'category_id', 'quiz_id', 'text', 'description', 'options',
            'correct_answer', 'explanation', 'difficulty',
        )
        extra_kwargs = {'correct_answer': {'trim_whitespace': False}}

    def create(self, validated_data: dict) -> Question:
        """Создать вопрос в указанном квизе через сервис."""
        quiz_id = validated_data.pop('quiz').pk
        validated_data['category_id'] = validated_data.pop('category').pk
        return QuestionService().create_question(quiz_id, validated_data)

    def update(self, instance: Question, validated_data: dict) -> Question:
        """Обновить вопрос через сервис."""
        for field in ('category', 'quiz'):
            if field in validated_data:
                validated_data[f'{field}_id'] = validated_data.pop(field).pk
        return QuestionService().update_question(instance.pk, validated_data)


class QuizSerializer(serializers.ModelSerializer):
    """Сериализатор для квизов"""

    class Meta:
        """Поля квиза в API."""

        model = Quiz
        fields = ('id', 'title', 'description')

    def create(self, validated_data: dict) -> Quiz:
        """Создать квиз через сервис."""
        return QuizService().create_quiz(validated_data)

    def update(self, instance: Quiz, validated_data: dict) -> Quiz:
        """Обновить квиз через сервис."""
        return QuizService().update_quiz(instance.pk, validated_data)


class AnswerSerializer(serializers.Serializer):
    """Ответ пользователя для проверки."""

    answer = serializers.CharField(trim_whitespace=False)


class AnswerCheckResultSerializer(serializers.Serializer):
    """Результат проверки ответа."""

    is_correct = serializers.BooleanField(read_only=True)
