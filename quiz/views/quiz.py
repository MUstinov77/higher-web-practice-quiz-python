"""Модуль с контроллерами для квизов"""

from rest_framework.generics import ListAPIView, ListCreateAPIView, RetrieveAPIView, RetrieveUpdateDestroyAPIView
from rest_framework.request import Request
from rest_framework.response import Response

from quiz.models import Question, Quiz
from quiz.serializers import QuestionSerializer, QuizSerializer
from quiz.services.question import QuestionService
from quiz.services.quiz import QuizService
from quiz.views.base import ServiceAPIView


class QuizCollectionView(ServiceAPIView, ListCreateAPIView):
    """Список и создание квизов."""

    queryset = Quiz.objects.all()
    serializer_class = QuizSerializer

    def list(self, request: Request, *args, **kwargs) -> Response:
        """Получить все квизы."""
        quizzes = QuizService().list_quizzes()
        return Response(self.get_serializer(quizzes, many=True).data)


class QuizDetailView(ServiceAPIView, RetrieveUpdateDestroyAPIView):
    """Получение, обновление и удаление квиза."""

    queryset = Quiz.objects.all()
    serializer_class = QuizSerializer

    def get_object(self) -> Quiz:
        """Найти квиз по идентификатору из маршрута."""
        quiz = QuizService().get_quiz(self.kwargs['id'])
        self.check_object_permissions(self.request, quiz)
        return quiz

    def perform_destroy(self, instance: Quiz) -> None:
        """Удалить квиз через сервис."""
        QuizService().delete_quiz(instance.pk)


class QuizSearchView(ServiceAPIView, ListAPIView):
    """Поиск квизов по названию."""

    queryset = Quiz.objects.all()
    serializer_class = QuizSerializer

    def list(self, request: Request, *args, **kwargs) -> Response:
        """Получить квизы, содержащие заданный фрагмент названия."""
        quizzes = QuizService().get_quizes_by_title(kwargs['title'])
        return Response(self.get_serializer(quizzes, many=True).data)


class QuizRandomQuestionView(ServiceAPIView, RetrieveAPIView):
    """Случайный вопрос из указанного квиза."""

    queryset = Quiz.objects.all()
    serializer_class = QuestionSerializer

    def get_object(self) -> Question:
        """Выбрать вопрос из квиза по идентификатору из маршрута."""
        question = QuestionService().random_question_from_quiz(self.kwargs['id'])
        self.check_object_permissions(self.request, question)
        return question
