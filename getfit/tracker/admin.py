from django.contrib import admin
from .models import DailyLog, Meal

@admin.register(DailyLog)
class DailyLogAdmin(admin.ModelAdmin):
    list_display = ['user', 'date', 'target_calories', 'total_calories']
    list_filter = ['date']
    search_fields = ['user__username']

@admin.register(Meal)
class MealAdmin(admin.ModelAdmin):
    list_display = ['meal_name', 'meal_type', 'calories', 'protein', 'carbs', 'fats', 'time']
    list_filter = ['meal_type', 'time']
    search_fields = ['meal_name', 'daily_log__user__username']
