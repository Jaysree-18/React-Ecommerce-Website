from django.urls import path
from . import views

urlpatterns = [
    path('', views.dashboard_view, name='admin_dashboard'),
    path('generate-question/', views.generate_question_api, name='generate_question_api'),
]
