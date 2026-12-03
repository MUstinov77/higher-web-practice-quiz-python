import pytest
from django.core.exceptions import ValidationError

from quiz.models import Category, Question, Quiz
from quiz.services.category import CategoryService
from quiz.services.question import QuestionService
from quiz.services.quiz import QuizService


@pytest.mark.django_db
class TestCategoryService:
    def setup_method(self) -> None:
        """Подготавливает сервис"""

        self.service = CategoryService()

    def test_create_and_get_category(self) -> None:
        """Тест создания и получения категории"""

        category = self.service.create_category('Science')
        fetched = self.service.get_category(category.id)
        assert fetched.title == 'Science'

    def test_list_categories(self) -> None:
        """Получить все сохранённые категории."""
        science = Category.objects.create(title='Science')
        history = Category.objects.create(title='History')

        assert set(self.service.list_categories()) == {science, history}

    def test_update_category(self) -> None:
        """Тест обновления категории"""

        category = Category.objects.create(title='Old')
        updated = self.service.update_category(category.id, {'title': 'New'})
        assert updated.title == 'New'

    def test_rejects_whitespace_title(self) -> None:
        """Отклонить название из пробелов при создании и обновлении категории."""
        with pytest.raises(ValidationError) as create_error:
            self.service.create_category(' \t ')
        assert 'title' in create_error.value.message_dict
        assert not Category.objects.exists()

        category = self.service.create_category('Science')
        with pytest.raises(ValidationError) as update_error:
            self.service.update_category(category.pk, {'title': ' \t '})
        assert 'title' in update_error.value.message_dict
        category.refresh_from_db()
        assert category.title == 'Science'

    def test_delete_category(self) -> None:
        """Тест удаления категории"""

        category = Category.objects.create(title='Temp')
        self.service.delete_category(category.id)
        assert Category.objects.count() == 0


@pytest.mark.django_db
class TestQuizService:
    def test_create_update_and_delete_quiz(self) -> None:
        """Проверить сохранение, частичное обновление и удаление квиза."""
        service = QuizService()
        quiz = service.create_quiz({'title': 'Solar system'})

        assert service.list_quizzes() == [quiz]
        assert service.get_quiz(quiz.pk).description == ''

        service.update_quiz(quiz.pk, {'description': 'Questions about planets'})
        quiz.refresh_from_db()
        assert quiz.title == 'Solar system'
        assert quiz.description == 'Questions about planets'

        service.delete_quiz(quiz.pk)
        with pytest.raises(Quiz.DoesNotExist):
            service.get_quiz(quiz.pk)

    def test_rejects_whitespace_title(self) -> None:
        """Отклонить название из пробелов при создании и обновлении квиза."""
        service = QuizService()
        with pytest.raises(ValidationError) as create_error:
            service.create_quiz({'title': ' \t '})
        assert 'title' in create_error.value.message_dict
        assert not Quiz.objects.exists()

        quiz = service.create_quiz({'title': 'Solar system'})
        with pytest.raises(ValidationError) as update_error:
            service.update_quiz(quiz.pk, {'title': ' \t '})
        assert 'title' in update_error.value.message_dict
        quiz.refresh_from_db()
        assert quiz.title == 'Solar system'

    def test_search_quizzes_by_title(self) -> None:
        """Найти совпадения по фрагменту названия и вернуть пустой список без совпадений."""
        solar_system = Quiz.objects.create(title='The Solar System')
        solar_eclipses = Quiz.objects.create(title='Solar Eclipses')
        Quiz.objects.create(title='Oceans')

        service = QuizService()
        assert set(service.get_quizes_by_title('SOLAR')) == {solar_system, solar_eclipses}
        assert service.get_quizes_by_title('History') == []


@pytest.mark.django_db
class TestQuestionService:
    def test_create_and_get_question(self, question_payload: dict) -> None:
        """Проверить сохранение вопроса, его вариантов и связей."""
        service = QuestionService()
        payload = question_payload.copy()
        quiz_id = payload.pop('quiz_id')
        payload['options'] = ['Mercury', 'Venus', 'Earth']
        created = service.create_question(quiz_id, payload)

        assert service.list_questions() == [created]
        saved = service.get_question(created.pk)
        assert saved.quiz_id == quiz_id
        assert saved.category_id == payload['category_id']
        assert saved.text == payload['text']
        assert saved.options == payload['options']
        assert saved.correct_answer == payload['correct_answer']

    def test_search_questions_by_text(self, question: Question, question_payload: dict) -> None:
        """Найти вопрос по фрагменту текста и проверить отсутствие совпадений."""
        Question.objects.create(**(question_payload | {'text': 'What is the largest ocean?'}))

        service = QuestionService()
        assert service.get_questions_by_text('PLANET IS CLOSEST') == [question]
        assert service.get_questions_by_text('volcano') == []

    @pytest.mark.parametrize(('answer', 'expected'), [('Mercury', True), ('Venus', False)])
    def test_check_answer(self, question: Question, answer: str, expected: bool) -> None:
        """Различить правильный и неправильный ответы."""
        assert QuestionService().check_answer(question.pk, answer) is expected

    def test_selects_questions_for_requested_quiz(self, question: Question, question_payload: dict) -> None:
        """Ограничить список и случайную выборку вопросами указанного квиза."""
        other_quiz = Quiz.objects.create(title='Another quiz')
        Question.objects.create(**(question_payload | {'quiz_id': other_quiz.pk}))

        service = QuestionService()
        assert service.get_questions_for_quiz(question.quiz_id) == [question]
        assert service.random_question_from_quiz(question.quiz_id) == question

    def test_empty_quiz_has_no_random_question(self, question: Question) -> None:
        """Проверить пустой квиз при наличии вопроса в другом квизе."""
        empty_quiz = Quiz.objects.create(title='Empty quiz')
        service = QuestionService()

        assert service.get_questions_for_quiz(empty_quiz.pk) == []
        with pytest.raises(Question.DoesNotExist):
            service.random_question_from_quiz(empty_quiz.pk)

        assert service.get_questions_for_quiz(question.quiz_id) == [question]

    def test_rejects_answer_outside_updated_options(self, question: Question) -> None:
        """Сохранить прежние варианты, если новые исключают правильный ответ."""
        service = QuestionService()
        original_options = question.options.copy()
        original_answer = question.correct_answer

        with pytest.raises(ValidationError) as error:
            service.update_question(question.pk, {'options': ['Earth', 'Mars']})

        assert 'correct_answer' in error.value.message_dict
        question.refresh_from_db()
        assert question.options == original_options
        assert question.correct_answer == original_answer

    def test_rejects_duplicate_answer_options(self, question: Question) -> None:
        """Отклонить повторяющиеся варианты при обновлении через сервис."""
        original_options = question.options.copy()

        with pytest.raises(ValidationError) as error:
            QuestionService().update_question(question.pk, {'options': ['Mercury', 'Mercury']})

        assert 'options' in error.value.message_dict
        question.refresh_from_db()
        assert question.options == original_options

    def test_update_options_and_answer_together(self, question: Question) -> None:
        """Сохранить согласованные варианты и правильный ответ одним обновлением."""
        service = QuestionService()
        original_text = question.text

        service.update_question(question.pk, {'options': ['Earth', 'Mars'], 'correct_answer': 'Earth'})

        question.refresh_from_db()
        assert question.options == ['Earth', 'Mars']
        assert question.correct_answer == 'Earth'
        assert question.text == original_text

    def test_delete_question(self, question: Question) -> None:
        """Убедиться, что удалённый вопрос больше недоступен."""
        service = QuestionService()
        service.delete_question(question.pk)

        with pytest.raises(Question.DoesNotExist):
            service.get_question(question.pk)
