from django.urls import path
from . import views

urlpatterns = [
    path('', views.home_view, name='home'),
    path('planner/', views.fitness_planner_view, name='fitness_planner'),
]
