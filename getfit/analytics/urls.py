from django.urls import path
from . import views

urlpatterns = [
    path('', views.analytics_dashboard, name='analytics_dashboard'),
    path('add-weight/', views.add_weight, name='add_weight'),
    path('delete-weight/<int:entry_id>/', views.delete_weight, name='delete_weight'),
    path('generate-prediction/', views.generate_prediction, name='generate_prediction'),
    path('api/weight-data/', views.weight_chart_data, name='weight_chart_data'),
]
