from django.urls import path
from . import views

urlpatterns = [
    path('', views.tracker_dashboard, name='tracker_dashboard'),
    path('add/', views.add_meal, name='add_meal'),
    path('delete/<int:meal_id>/', views.delete_meal, name='delete_meal'),
    path('history/', views.meal_history, name='meal_history'),
    path('api/progress/', views.get_daily_progress, name='get_daily_progress'),
]
