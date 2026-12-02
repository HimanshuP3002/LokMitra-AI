from django.urls import path
from . import views

app_name = "main"

urlpatterns = [
    path('', views.home, name='home'),
    path('login/', views.login, name='login'),
    path('register/', views.register, name='register'),
    path('citizen_dashboard/', views.dashboard, name='citizen_dashboard'),
    path('roles_permission/', views.role, name='role_permission'),
]
