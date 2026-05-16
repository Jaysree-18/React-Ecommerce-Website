from django.urls import path
from . import views

urlpatterns = [
    path('', views.home, name='home'),
    path('editor/', views.editor, name='editor'),
    path('editor/<str:question_id>/', views.editor, name='editor_with_q'),
    path('run_code/', views.run_code, name='run_code'),
    path('submit_code/', views.submit_code, name='submit_code'),
    path('assessment/setup/', views.assessment_setup, name='assessment_setup'),
    path('assessment/quiz/', views.assessment_quiz, name='assessment_quiz'),
    path('assessment/result/', views.assessment_result, name='assessment_result'),
]
