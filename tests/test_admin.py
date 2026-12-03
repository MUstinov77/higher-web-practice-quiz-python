import json

import pytest
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from quiz.models import Category, Difficulty, Question, Quiz


@pytest.mark.django_db
class TestQuizAdmin:
    @pytest.mark.parametrize(
        ('model', 'url_name'),
        [(Category, 'admin:quiz_category_changelist'), (Quiz, 'admin:quiz_quiz_changelist')],
    )
    def test_title_search_and_ordering(
        self, admin_client: Client, model: type[Category] | type[Quiz], url_name: str,
    ) -> None:
        """Проверить сортировку списка и поиск по названию."""
        model.objects.create(title='Zoology')
        astronomy = model.objects.create(title='Astronomy')
        url = reverse(url_name)

        response = admin_client.get(url)
        assert response.status_code == 200
        assert [item.title for item in response.context['cl'].result_list] == ['Astronomy', 'Zoology']

        response = admin_client.get(url, {'q': 'astron'})
        assert response.status_code == 200
        assert list(response.context['cl'].result_list) == [astronomy]

    def test_question_text_search_and_difficulty_filter(
        self, admin_client: Client, question: Question, question_payload: dict,
    ) -> None:
        """Проверить сортировку, поиск по тексту и фильтр сложности вопросов."""
        hard_question = Question.objects.create(
            **(question_payload | {'text': 'Which planet has rings?', 'difficulty': Difficulty.HARD}),
        )
        star_question = Question.objects.create(**(question_payload | {'text': 'How old is the Sun?'}))
        url = reverse('admin:quiz_question_changelist')

        response = admin_client.get(url)
        assert response.status_code == 200
        assert list(response.context['cl'].result_list) == [star_question, hard_question, question]

        response = admin_client.get(url, {'q': 'planet', 'difficulty__exact': Difficulty.EASY})
        assert response.status_code == 200
        assert list(response.context['cl'].result_list) == [question]

    def test_changelist_loads_related_titles_in_one_query(
        self, admin_client: Client, question: Question, question_payload: dict,
    ) -> None:
        """Загрузить вопросы и названия связанных объектов одним запросом."""
        category = Category.objects.create(title='History')
        quiz = Quiz.objects.create(title='Ancient world')
        other_question = Question.objects.create(
            **(question_payload | {'category_id': category.pk, 'quiz_id': quiz.pk}),
        )
        response = admin_client.get(reverse('admin:quiz_question_changelist'))
        assert response.status_code == 200

        queryset = response.context['cl'].queryset.all()
        with CaptureQueriesContext(connection) as queries:
            related_titles = {item.pk: (str(item.category), str(item.quiz)) for item in queryset}

        assert related_titles == {
            question.pk: ('Astronomy', 'Solar system'),
            other_question.pk: ('History', 'Ancient world'),
        }
        assert len(queries) == 1

    def test_manages_question_through_admin_forms(self, admin_client: Client, question_payload: dict) -> None:
        """Создать, изменить и удалить вопрос через формы админки."""
        data = {
            'category': question_payload['category_id'],
            'quiz': question_payload['quiz_id'],
            'text': question_payload['text'],
            'options': json.dumps(question_payload['options']),
            'correct_answer': question_payload['correct_answer'],
            'difficulty': question_payload['difficulty'],
            '_save': 'Save',
        }
        response = admin_client.post(reverse('admin:quiz_question_add'), data)
        assert response.status_code == 302
        question = Question.objects.get()
        assert question.options == question_payload['options']

        change_url = reverse('admin:quiz_question_change', args=[question.pk])
        response = admin_client.post(change_url, data | {'text': 'Which planet orbits closest to the Sun?'})
        assert response.status_code == 302
        question.refresh_from_db()
        assert question.text == 'Which planet orbits closest to the Sun?'

        delete_url = reverse('admin:quiz_question_delete', args=[question.pk])
        response = admin_client.post(delete_url, {'post': 'yes'})
        assert response.status_code == 302
        assert not Question.objects.exists()
