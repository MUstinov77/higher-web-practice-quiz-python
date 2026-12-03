"""Модуль с реализацией сервиса квизов"""

from quiz.dao import AbstractQuizService
from quiz.models import Quiz


class QuizService(AbstractQuizService):
    """Реализация сервиса для квиза"""

    def list_quizzes(self) -> list[Quiz]:
        """Получить список квизов."""
        return list(Quiz.objects.order_by('pk'))

    def get_quiz(self, quiz_id: int) -> Quiz:
        """Получить квиз по идентификатору."""
        return Quiz.objects.get(pk=quiz_id)

    def get_quizes_by_title(self, title: str) -> list[Quiz]:
        """Найти квизы по фрагменту названия."""
        return list(Quiz.objects.filter(title__icontains=title).order_by('pk'))

    def create_quiz(self, data: dict) -> Quiz:
        """Создать квиз."""
        quiz = Quiz(title=data.get('title', ''), description=data.get('description', ''))
        quiz.full_clean()
        quiz.save()
        return quiz

    def update_quiz(self, quiz_id: int, data: dict) -> Quiz:
        """Обновить переданные поля квиза."""
        quiz = self.get_quiz(quiz_id)
        fields = {field: data[field] for field in ('title', 'description') if field in data}
        if fields:
            for field, value in fields.items():
                setattr(quiz, field, value)
            quiz.full_clean()
            quiz.save(update_fields=fields)
        return quiz

    def delete_quiz(self, quiz_id: int) -> None:
        """Удалить квиз по идентификатору."""
        self.get_quiz(quiz_id).delete()
