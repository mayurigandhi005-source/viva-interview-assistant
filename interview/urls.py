from django.urls import path
from . import views
from .report import result_view

urlpatterns = [
    path('', views.home, name='home'),
    path('register/', views.register_view, name='register'),
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),
    path('dashboard/', views.dashboard_view, name='dashboard'),
    path('upload_resume/', views.upload_resume, name='upload_resume'),
    path('interview/<int:interview_id>/', views.interview_view, name='interview'),
    path('save_answer/', views.save_answer, name='save_answer'),
    path('result/<int:interview_id>/', result_view, name='result'),
]