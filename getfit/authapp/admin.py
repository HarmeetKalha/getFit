from django.contrib import admin
from .models import UserProfile

@admin.register(UserProfile)
class UserProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'age', 'gender', 'height', 'weight', 'fitness_goal']
    list_filter = ['gender', 'fitness_goal', 'activity_level']
    search_fields = ['user__username', 'user__email']
