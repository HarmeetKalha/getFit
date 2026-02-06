from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse
from django.utils import timezone
from datetime import date
from .models import DailyLog, Meal
from fitness.models import CalorieCalculation

@login_required
def tracker_dashboard(request):
    """Main tracking dashboard showing today's meals and progress"""
    today = date.today()
    
    # Get or create today's log
    daily_log = None
    latest_plan = CalorieCalculation.objects.filter(user=request.user).first()
    
    if latest_plan:
        daily_log, created = DailyLog.objects.get_or_create(
            user=request.user,
            date=today,
            defaults={
                'target_calories': latest_plan.target_calories,
                'target_protein': latest_plan.protein_grams,
                'target_carbs': latest_plan.carbs_grams,
                'target_fats': latest_plan.fats_grams,
            }
        )
    else:
        # No meal plan yet
        messages.warning(request, 'Please create a meal plan first in the Fitness Planner!')
        return redirect('fitness_planner')
    
    # Get today's meals
    meals = daily_log.meals.all()
    
    context = {
        'daily_log': daily_log,
        'meals': meals,
        'today': today,
    }
    
    return render(request, 'tracker/dashboard.html', context)

@login_required
def add_meal(request):
    """Add a new meal to today's log"""
    if request.method == 'POST':
        try:
            today = date.today()
            
            # Get or create today's log
            daily_log = DailyLog.objects.filter(user=request.user, date=today).first()
            
            if not daily_log:
                latest_plan = CalorieCalculation.objects.filter(user=request.user).first()
                if not latest_plan:
                    messages.error(request, 'Please create a meal plan first!')
                    return redirect('fitness_planner')
                
                daily_log = DailyLog.objects.create(
                    user=request.user,
                    date=today,
                    target_calories=latest_plan.target_calories,
                    target_protein=latest_plan.protein_grams,
                    target_carbs=latest_plan.carbs_grams,
                    target_fats=latest_plan.fats_grams,
                )
            
            # Create meal
            meal_name = request.POST.get('meal_name')
            meal_type = request.POST.get('meal_type')
            calories = float(request.POST.get('calories'))
            protein = float(request.POST.get('protein', 0))
            carbs = float(request.POST.get('carbs', 0))
            fats = float(request.POST.get('fats', 0))
            
            Meal.objects.create(
                daily_log=daily_log,
                meal_name=meal_name,
                meal_type=meal_type,
                calories=calories,
                protein=protein,
                carbs=carbs,
                fats=fats
            )
            
            messages.success(request, f'{meal_name} added successfully!')
            return redirect('tracker_dashboard')
            
        except (ValueError, TypeError):
            messages.error(request, 'Please enter valid numbers for nutritional values.')
    
    return render(request, 'tracker/add_meal.html')

@login_required
def delete_meal(request, meal_id):
    """Delete a meal"""
    meal = get_object_or_404(Meal, id=meal_id, daily_log__user=request.user)
    meal_name = meal.meal_name
    meal.delete()
    messages.success(request, f'{meal_name} deleted successfully!')
    return redirect('tracker_dashboard')

@login_required
def meal_history(request):
    """View historical meal data"""
    logs = DailyLog.objects.filter(user=request.user)[:30]  # Last 30 days
    
    return render(request, 'tracker/history.html', {'logs': logs})

@login_required
def get_daily_progress(request):
    """API endpoint to get real-time progress data"""
    today = date.today()
    daily_log = DailyLog.objects.filter(user=request.user, date=today).first()
    
    if not daily_log:
        return JsonResponse({'error': 'No log for today'}, status=404)
    
    data = {
        'total_calories': daily_log.total_calories,
        'total_protein': daily_log.total_protein,
        'total_carbs': daily_log.total_carbs,
        'total_fats': daily_log.total_fats,
        'target_calories': daily_log.target_calories,
        'target_protein': daily_log.target_protein,
        'target_carbs': daily_log.target_carbs,
        'target_fats': daily_log.target_fats,
        'calories_percentage': daily_log.calories_percentage,
        'protein_percentage': daily_log.protein_percentage,
        'carbs_percentage': daily_log.carbs_percentage,
        'fats_percentage': daily_log.fats_percentage,
    }
    
    return JsonResponse(data)
