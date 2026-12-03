import pytest
from django.db import connection
from django.test import Client
from django.test.utils import CaptureQueriesContext
from django.urls import reverse

from quiz.models import Category, Question, Quiz


def test_swagger_describes_options_as_array(client: Client) -> None:
    """Описать варианты ответа как массив уникальных строк в схеме API."""
    response = client.get(reverse('schema-json', kwargs={'format': 'json'}))

    assert response.status_code == 200
    options = response.json()['definitions']['Question']['properties']['options']
    assert options['type'] == 'array'
    assert options['items']['type'] == 'string'
    assert options['minItems'] == 2
    assert options['uniqueItems'] is True


@pytest.mark.django_db
class TestCategoryAPI:
    def test_create_and_get_category(self, client: Client) -> None:
        """Тест создания и получения категории"""

        create_url = reverse('category-create')
        response = client.post(
            create_url,
            {'title': 'History'},
            content_type='application/json'
        )
        assert response.status_code == 201

        category_id = response.json()['id']
        get_url = reverse('category-get-by-id', kwargs={'id': category_id})
        response = client.get(get_url)
        assert response.status_code == 200
        assert response.json() == {'id': category_id, 'title': 'History'}

    def test_list_categories(self, client: Client) -> None:
        """Вернуть список сохранённых категорий."""
        science = Category.objects.create(title='Science')
        arts = Category.objects.create(title='Arts')

        response = client.get(reverse('category-create'))

        assert response.status_code == 200
        assert {category['id']: category['title'] for category in response.json()} == {
            science.pk: 'Science', arts.pk: 'Arts',
        }

    def test_update_and_delete_category(self, client: Client) -> None:
        """Обновить категорию и проверить, что после удаления она недоступна."""
        category = Category.objects.create(title='Science')
        url = reverse('category-get-by-id', kwargs={'id': category.pk})

        response = client.put(url, {'title': 'Natural science'}, content_type='application/json')
        assert response.status_code == 200
        assert response.json() == {'id': category.pk, 'title': 'Natural science'}
        category.refresh_from_db()
        assert category.title == 'Natural science'

        response = client.delete(url)
        assert response.status_code == 204
        assert response.content == b''
        assert client.get(url).status_code == 404


@pytest.mark.django_db
class TestQuizAPI:
    def test_create_update_and_delete_quiz(self, client: Client) -> None:
        """Проверить создание, чтение, обновление и удаление квиза через API."""
        list_url = reverse('quiz-create')
        response = client.post(list_url, {'title': 'Astronomy'}, content_type='application/json')
        assert response.status_code == 201
        quiz_id = response.json()['id']
        created = {'id': quiz_id, 'title': 'Astronomy', 'description': ''}
        assert response.json() == created

        response = client.get(list_url)
        assert response.status_code == 200
        assert response.json() == [created]

        detail_url = reverse('quiz-get-by-id', kwargs={'id': quiz_id})
        response = client.get(detail_url)
        assert response.status_code == 200
        assert response.json() == created

        update = {'title': 'Space', 'description': 'Questions about planets'}
        response = client.put(detail_url, update, content_type='application/json')
        assert response.status_code == 200
        assert response.json() == update | {'id': quiz_id}
        assert client.get(detail_url).json() == response.json()

        assert client.delete(detail_url).status_code == 204
        assert client.get(detail_url).status_code == 404

    def test_search_quizzes_by_title(self, client: Client) -> None:
        """Вернуть совпадения по фрагменту названия или пустой список."""
        quiz = Quiz.objects.create(title='Как устроена Солнечная система')
        Quiz.objects.create(title='История науки')

        response = client.get(reverse('quiz-by-title', kwargs={'title': 'Солнечная система'}))
        assert response.status_code == 200
        assert response.json() == [{'id': quiz.pk, 'title': quiz.title, 'description': ''}]

        response = client.get(reverse('quiz-by-title', kwargs={'title': 'химия'}))
        assert response.status_code == 200
        assert response.json() == []

    def test_search_quiz_title_with_slash(self, client: Client) -> None:
        """Найти квиз по фрагменту названия с закодированным слешем."""
        quiz = Quiz.objects.create(title='Fractions 1/2')

        response = client.get('/api/quiz/by_title/1%2F2')

        assert response.status_code == 200
        assert [item['id'] for item in response.json()] == [quiz.pk]

    def test_random_question_for_quiz(self, client: Client, question: Question, question_payload: dict) -> None:
        """Выбрать вопрос из нужного квиза при наличии вопросов в других квизах."""
        other_quiz = Quiz.objects.create(title='Another quiz')
        Question.objects.create(**(question_payload | {'quiz_id': other_quiz.pk}))
        url = reverse('quiz-random-question', kwargs={'id': question.quiz_id})

        response = client.get(url)

        assert response.status_code == 200
        assert response.json()['id'] == question.pk
        assert response.json()['quiz_id'] == question.quiz_id

    def test_random_question_returns_404_for_empty_quiz(self, client: Client, question: Question) -> None:
        """Вернуть 404 для пустого квиза, даже если доступен вопрос из другого квиза."""
        empty_quiz = Quiz.objects.create(title='Empty quiz')
        assert empty_quiz.pk != question.quiz_id

        response = client.get(reverse('quiz-random-question', kwargs={'id': empty_quiz.pk}))

        assert response.status_code == 404


@pytest.mark.django_db
class TestQuestionAPI:
    def test_serializes_questions_with_related_ids_in_one_query(
        self, client: Client, question: Question, question_payload: dict,
    ) -> None:
        """Отдать список вопросов с category_id и quiz_id одним запросом."""
        category = Category.objects.create(title='History')
        quiz = Quiz.objects.create(title='Ancient world')
        question_payload.update({'category_id': category.pk, 'quiz_id': quiz.pk})
        other_question = Question.objects.create(**question_payload)
        url = reverse('question-create')

        with CaptureQueriesContext(connection) as queries:
            response = client.get(url)

        assert response.status_code == 200
        assert {item['id']: (item['category_id'], item['quiz_id']) for item in response.json()} == {
            question.pk: (question.category_id, question.quiz_id),
            other_question.pk: (category.pk, quiz.pk),
        }
        assert len(queries) == 1

    def test_create_update_and_delete_question(self, client: Client, question_payload: dict) -> None:
        """Проверить, что API сохраняет данные вопроса и его связи."""
        list_url = reverse('question-create')
        response = client.post(list_url, question_payload, content_type='application/json')
        assert response.status_code == 201
        question_id = response.json()['id']
        created = question_payload | {'id': question_id, 'description': '', 'explanation': ''}
        assert response.json() == created

        response = client.get(list_url)
        assert response.status_code == 200
        assert response.json() == [created]

        detail_url = reverse('question-get-by-id', kwargs={'id': question_id})
        response = client.get(detail_url)
        assert response.status_code == 200
        assert response.json() == created

        other_quiz = Quiz.objects.create(title='Another quiz')
        changes = {'quiz_id': other_quiz.pk, 'explanation': 'Mercury has the smallest orbit'}
        response = client.put(detail_url, question_payload | changes, content_type='application/json')
        assert response.status_code == 200
        assert response.json() == created | changes
        assert client.get(detail_url).json() == response.json()

        assert client.delete(detail_url).status_code == 204
        assert client.get(detail_url).status_code == 404

    def test_search_questions_by_text(self, client: Client, question: Question, question_payload: dict) -> None:
        """Вернуть только вопросы с совпадающим фрагментом текста."""
        Question.objects.create(**(question_payload | {'text': 'What is the largest ocean?'}))

        response = client.get(reverse('question-by-text', kwargs={'text': 'planet is closest'}))
        assert response.status_code == 200
        assert [item['id'] for item in response.json()] == [question.pk]

        response = client.get(reverse('question-by-text', kwargs={'text': 'volcano'}))
        assert response.status_code == 200
        assert response.json() == []

    def test_search_question_text_with_slash(self, client: Client, question_payload: dict) -> None:
        """Найти вопрос по фрагменту текста с закодированным слешем."""
        question = Question.objects.create(**(question_payload | {'text': 'What is 1/2 as a decimal?'}))

        response = client.get('/api/question/by_text/1%2F2')

        assert response.status_code == 200
        assert [item['id'] for item in response.json()] == [question.pk]

    @pytest.mark.parametrize(('answer', 'expected'), [('Mercury', True), ('Venus', False)])
    def test_check_answer(self, client: Client, question: Question, answer: str, expected: bool) -> None:
        """Вернуть результат для правильного и неправильного ответа."""
        url = reverse('question-check', kwargs={'id': question.pk})
        response = client.post(url, {'answer': answer}, content_type='application/json')

        assert response.status_code == 200
        assert response.json() == {'is_correct': expected}

    def test_check_requires_answer(self, client: Client, question: Question) -> None:
        """Вернуть ошибку валидации для запроса без ответа."""
        url = reverse('question-check', kwargs={'id': question.pk})
        response = client.post(url, {}, content_type='application/json')

        assert response.status_code == 400
        assert 'answer' in response.json()

    @pytest.mark.parametrize(
        'field', ('category_id', 'quiz_id', 'text', 'options', 'correct_answer', 'difficulty'),
    )
    def test_create_requires_question_fields(self, client: Client, question_payload: dict, field: str) -> None:
        """Отклонить создание вопроса без обязательного поля."""
        question_payload.pop(field)
        response = client.post(reverse('question-create'), question_payload, content_type='application/json')

        assert response.status_code == 400
        assert field in response.json()
        assert not Question.objects.exists()

    @pytest.mark.parametrize(
        ('field', 'value'),
        [
            pytest.param('options', ['Mercury'], id='one-option'),
            pytest.param('options', {'first': 'Mercury', 'second': 'Venus'}, id='options-object'),
            pytest.param('options', ['Mercury', 'Venus', 'Mercury'], id='duplicate-option'),
            pytest.param('options', ['Mercury', None], id='null-option'),
            pytest.param('options', ['Mercury', {'label': 'Venus'}], id='object-option'),
            pytest.param('options', ['Mercury', 2], id='numeric-option'),
            pytest.param('options', ['Mercury', ' \t '], id='blank-option'),
            pytest.param('correct_answer', 'Earth', id='answer-outside-options'),
            pytest.param('category_id', 999_999, id='unknown-category'),
            pytest.param('quiz_id', 999_999, id='unknown-quiz'),
            pytest.param('difficulty', 'advanced', id='unknown-difficulty'),
            pytest.param('text', 'a' * 501, id='text-too-long'),
        ],
    )
    def test_create_rejects_invalid_question(
        self, client: Client, question_payload: dict, field: str, value: object,
    ) -> None:
        """Отклонить некорректное поле и не сохранять вопрос."""
        response = client.post(
            reverse('question-create'), question_payload | {field: value}, content_type='application/json',
        )

        assert response.status_code == 400
        assert field in response.json()
        assert not Question.objects.exists()

    def test_rejects_invalid_update_without_changing_question(
        self, client: Client, question: Question, question_payload: dict,
    ) -> None:
        """После ошибки проверки новых вариантов сохранить прежний вопрос."""
        url = reverse('question-get-by-id', kwargs={'id': question.pk})
        response = client.put(
            url, question_payload | {'options': ['Earth', 'Mars']}, content_type='application/json',
        )

        assert response.status_code == 400
        assert 'correct_answer' in response.json()
        question.refresh_from_db()
        assert question.options == question_payload['options']
        assert question.correct_answer == question_payload['correct_answer']
