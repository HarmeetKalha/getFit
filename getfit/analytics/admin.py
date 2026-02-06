from django.contrib import admin
from .models import WeightProgress, GoalPrediction

@admin.register(WeightProgress)
class WeightProgressAdmin(admin.ModelAdmin):
    list_display = ['user', 'weight', 'date', 'notes']
    list_filter = ['date']
    search_fields = ['user__username']

@admin.register(GoalPrediction)
class GoalPredictionAdmin(admin.ModelAdmin):
    list_display = ['user', 'will_achieve', 'predicted_date', 'weekly_change', 'created_at']
    list_filter = ['will_achieve', 'created_at']
    search_fields = ['user__username']
