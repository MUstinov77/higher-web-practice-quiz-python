import pytest

from quiz.models import Category, Question, Quiz


@pytest.fixture
def question_payload(db: None) -> dict:
    """Подготовить данные вопроса с существующей категорией и квизом."""
    category = Category.objects.create(title='Astronomy')
    quiz = Quiz.objects.create(title='Solar system')
    return {
        'category_id': category.pk,
        'quiz_id': quiz.pk,
        'text': 'Which planet is closest to the Sun?',
        'options': ['Mercury', 'Venus'],
        'correct_answer': 'Mercury',
        'difficulty': 'easy',
    }


@pytest.fixture
def question(question_payload: dict) -> Question:
    """Сохранить вопрос напрямую через ORM для проверки сервисов и маршрутов."""
    return Question.objects.create(**question_payload)
