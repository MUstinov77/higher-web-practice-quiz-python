"""Маршруты REST API викторин."""

from django.urls import path

from quiz.views.category import CategoryCollectionView, CategoryDetailView
from quiz.views.question import AnswerCheckView, QuestionCollectionView, QuestionDetailView, QuestionSearchView
from quiz.views.quiz import QuizCollectionView, QuizDetailView, QuizRandomQuestionView, QuizSearchView


urlpatterns = [
    path('category', CategoryCollectionView.as_view(), name='category-create'),
    path('category/<int:id>', CategoryDetailView.as_view(), name='category-get-by-id'),
    path('question', QuestionCollectionView.as_view(), name='question-create'),
    path('question/by_text/<path:text>', QuestionSearchView.as_view(), name='question-by-text'),
    path('question/<int:id>', QuestionDetailView.as_view(), name='question-get-by-id'),
    path('question/<int:id>/check', AnswerCheckView.as_view(), name='question-check'),
    path('quiz', QuizCollectionView.as_view(), name='quiz-create'),
    path('quiz/by_title/<path:title>', QuizSearchView.as_view(), name='quiz-by-title'),
    path('quiz/<int:id>', QuizDetailView.as_view(), name='quiz-get-by-id'),
    path('quiz/<int:id>/random_question', QuizRandomQuestionView.as_view(), name='quiz-random-question'),
]
