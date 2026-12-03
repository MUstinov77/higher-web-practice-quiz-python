"""Модуль с реализацией сервиса вопросов"""

from django.db import transaction

from quiz.dao import AbstractQuestionService
from quiz.models import Question


QUESTION_FIELDS = ('category_id', 'text', 'description', 'options', 'correct_answer', 'explanation', 'difficulty')


class QuestionService(AbstractQuestionService):
    """Реализация сервиса для вопросов"""

    def list_questions(self) -> list[Question]:
        """Получить список вопросов."""
        return list(Question.objects.order_by('pk'))

    def get_question(self, question_id: int) -> Question:
        """Получить вопрос по идентификатору."""
        return Question.objects.get(pk=question_id)

    def get_questions_by_text(self, text: str) -> list[Question]:
        """Найти вопросы по фрагменту текста."""
        return list(Question.objects.filter(text__icontains=text).order_by('pk'))

    def get_questions_for_quiz(self, quiz_id: int) -> list[Question]:
        """Получить список вопросов указанного квиза."""
        return list(Question.objects.filter(quiz_id=quiz_id).order_by('pk'))

    def create_question(self, quiz_id: int, data: dict) -> Question:
        """Создать вопрос для указанного квиза."""
        fields = {field: data[field] for field in QUESTION_FIELDS if field in data}
        question = Question(quiz_id=quiz_id, **fields)
        question.full_clean()
        question.save()
        return question

    @transaction.atomic
    def update_question(self, question_id: int, data: dict) -> Question:
        """Обновить переданные поля вопроса и проверить их совместимость."""
        question = Question.objects.select_for_update().get(pk=question_id)
        fields = {field: data[field] for field in (*QUESTION_FIELDS, 'quiz_id') if field in data}
        if fields:
            for field, value in fields.items():
                setattr(question, field, value)
            question.full_clean()
            question.save(update_fields=fields)
        return question

    def delete_question(self, question_id: int) -> None:
        """Удалить вопрос по идентификатору."""
        self.get_question(question_id).delete()

    def check_answer(self, question_id: int, answer: str) -> bool:
        """Сравнить ответ пользователя с правильным ответом."""
        return self.get_question(question_id).correct_answer == answer

    def random_question_from_quiz(self, quiz_id: int) -> Question:
        """Выбрать случайный вопрос из указанного квиза."""
        question = Question.objects.filter(quiz_id=quiz_id).order_by('?').first()
        if question is None:
            raise Question.DoesNotExist(f'Квиз {quiz_id} не содержит вопросов.')
        return question

