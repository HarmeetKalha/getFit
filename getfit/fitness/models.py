from django.db import models
from django.contrib.auth.models import User

class BMIRecord(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='bmi_records')
    bmi = models.FloatField()
    category = models.CharField(max_length=50)
    weight = models.FloatField(help_text='Weight in kg')
    height = models.FloatField(help_text='Height in cm')
    date = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-date']
    
    def __str__(self):
        return f"{self.user.username} - BMI: {self.bmi:.2f} ({self.category})"

class CalorieCalculation(models.Model):
    GOAL_CHOICES = [
        ('lose', 'Lose Weight'),
        ('maintain', 'Maintain Weight'),
        ('gain', 'Gain Muscle'),
    ]
    
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='calorie_calculations')
    bmr = models.FloatField(help_text='Basal Metabolic Rate')
    tdee = models.FloatField(help_text='Total Daily Energy Expenditure')
    target_calories = models.FloatField()
    protein_grams = models.FloatField()
    carbs_grams = models.FloatField()
    fats_grams = models.FloatField()
    goal = models.CharField(max_length=20, choices=GOAL_CHOICES)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - {self.goal} Plan ({self.target_calories:.0f} cal)"
