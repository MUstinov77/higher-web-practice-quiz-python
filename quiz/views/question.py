"""Модуль с контроллерами для вопросов"""

from drf_yasg.utils import swagger_auto_schema
from rest_framework import status
from rest_framework.generics import ListAPIView, ListCreateAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.request import Request
from rest_framework.response import Response

from quiz.models import Question
from quiz.serializers import AnswerCheckResultSerializer, AnswerSerializer, QuestionSerializer
from quiz.services.question import QuestionService
from quiz.views.base import ServiceAPIView


class QuestionCollectionView(ServiceAPIView, ListCreateAPIView):
    """Список и создание вопросов."""

    queryset = Question.objects.all()
    serializer_class = QuestionSerializer

    def list(self, request: Request, *args, **kwargs) -> Response:
        """Получить все вопросы."""
        questions = QuestionService().list_questions()
        return Response(self.get_serializer(questions, many=True).data)


class QuestionDetailView(ServiceAPIView, RetrieveUpdateDestroyAPIView):
    """Получение, обновление и удаление вопроса."""

    queryset = Question.objects.all()
    serializer_class = QuestionSerializer

    def get_object(self) -> Question:
        """Найти вопрос по идентификатору из маршрута."""
        question = QuestionService().get_question(self.kwargs['id'])
        self.check_object_permissions(self.request, question)
        return question

    def perform_destroy(self, instance: Question) -> None:
        """Удалить вопрос через сервис."""
        QuestionService().delete_question(instance.pk)


class QuestionSearchView(ServiceAPIView, ListAPIView):
    """Поиск вопросов по тексту."""

    queryset = Question.objects.all()
    serializer_class = QuestionSerializer

    def list(self, request: Request, *args, **kwargs) -> Response:
        """Получить вопросы, содержащие заданный текст."""
        questions = QuestionService().get_questions_by_text(kwargs['text'])
        return Response(self.get_serializer(questions, many=True).data)


class AnswerCheckView(ServiceAPIView):
    """Проверка ответа на вопрос."""

    queryset = Question.objects.all()
    serializer_class = AnswerSerializer

    @swagger_auto_schema(responses={status.HTTP_200_OK: AnswerCheckResultSerializer})
    def post(self, request: Request, *args, **kwargs) -> Response:
        """Проверить ответ пользователя."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        is_correct = QuestionService().check_answer(kwargs['id'], serializer.validated_data['answer'])
        return Response({'is_correct': is_correct})
