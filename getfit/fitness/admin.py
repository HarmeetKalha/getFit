from django.contrib import admin
from .models import BMIRecord, CalorieCalculation

@admin.register(BMIRecord)
class BMIRecordAdmin(admin.ModelAdmin):
    list_display = ['user', 'bmi', 'category', 'weight', 'height', 'date']
    list_filter = ['category', 'date']
    search_fields = ['user__username']

@admin.register(CalorieCalculation)
class CalorieCalculationAdmin(admin.ModelAdmin):
    list_display = ['user', 'goal', 'target_calories', 'protein_grams', 'created_at']
    list_filter = ['goal', 'created_at']
    search_fields = ['user__username']
