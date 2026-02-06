from django.db import models
from django.contrib.auth.models import User
from datetime import date

class WeightProgress(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='weight_progress')
    weight = models.FloatField(help_text='Weight in kg')
    date = models.DateField(default=date.today)
    notes = models.TextField(blank=True, null=True)
    
    class Meta:
        ordering = ['-date']
        unique_together = ['user', 'date']
    
    def __str__(self):
        return f"{self.user.username} - {self.weight}kg on {self.date}"

class GoalPrediction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='predictions')
    current_trend = models.CharField(max_length=200)
    predicted_date = models.DateField(null=True, blank=True)
    will_achieve = models.BooleanField(default=False)
    recommendations = models.TextField()
    weekly_change = models.FloatField(help_text='Average weekly weight change in kg')
    confidence_score = models.FloatField(help_text='Prediction confidence (0-1)')
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        ordering = ['-created_at']
    
    def __str__(self):
        return f"{self.user.username} - Prediction on {self.created_at.date()}"
