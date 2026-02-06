from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from datetime import date

class DailyLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='daily_logs')
    date = models.DateField(default=date.today)
    target_calories = models.FloatField()
    target_protein = models.FloatField()
    target_carbs = models.FloatField()
    target_fats = models.FloatField()
    
    class Meta:
        ordering = ['-date']
        unique_together = ['user', 'date']
    
    def __str__(self):
        return f"{self.user.username} - {self.date}"
    
    @property
    def total_calories(self):
        return sum(meal.calories for meal in self.meals.all())
    
    @property
    def total_protein(self):
        return sum(meal.protein for meal in self.meals.all())
    
    @property
    def total_carbs(self):
        return sum(meal.carbs for meal in self.meals.all())
    
    @property
    def total_fats(self):
        return sum(meal.fats for meal in self.meals.all())
    
    @property
    def calories_percentage(self):
        if self.target_calories > 0:
            return min((self.total_calories / self.target_calories) * 100, 100)
        return 0
    
    @property
    def protein_percentage(self):
        if self.target_protein > 0:
            return min((self.total_protein / self.target_protein) * 100, 100)
        return 0
    
    @property
    def carbs_percentage(self):
        if self.target_carbs > 0:
            return min((self.total_carbs / self.target_carbs) * 100, 100)
        return 0
    
    @property
    def fats_percentage(self):
        if self.target_fats > 0:
            return min((self.total_fats / self.target_fats) * 100, 100)
        return 0

class Meal(models.Model):
    MEAL_TYPES = [
        ('breakfast', 'Breakfast'),
        ('lunch', 'Lunch'),
        ('dinner', 'Dinner'),
        ('snack', 'Snack'),
    ]
    
    daily_log = models.ForeignKey(DailyLog, on_delete=models.CASCADE, related_name='meals')
    meal_name = models.CharField(max_length=100)
    meal_type = models.CharField(max_length=20, choices=MEAL_TYPES, default='snack')
    calories = models.FloatField()
    protein = models.FloatField(default=0)
    carbs = models.FloatField(default=0)
    fats = models.FloatField(default=0)
    time = models.DateTimeField(default=timezone.now)
    
    class Meta:
        ordering = ['-time']
    
    def __str__(self):
        return f"{self.meal_name} - {self.calories} cal"
