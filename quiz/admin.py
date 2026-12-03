"""Настройки админки для категорий, квизов и вопросов."""

from django.contrib import admin

from quiz.models import Category, Question, Quiz


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    """Управление категориями вопросов."""

    list_display = ('title', 'id')
    search_fields = ('title',)
    ordering = ('title', 'id')


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    """Управление квизами."""

    list_display = ('title', 'description', 'id')
    search_fields = ('title',)
    ordering = ('title', 'id')


@admin.register(Question)
class QuestionAdmin(admin.ModelAdmin):
    """Управление вопросами и их связями с квизами и категориями."""

    list_display = ('text', 'category', 'quiz', 'difficulty', 'correct_answer', 'id')
    search_fields = ('text',)
    ordering = ('text', 'id')
    list_filter = ('category', 'quiz', 'difficulty')
    list_select_related = ('category', 'quiz')
    autocomplete_fields = ('category', 'quiz')
