from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from .models import BMIRecord, CalorieCalculation
from authapp.models import UserProfile

@login_required
def home_view(request):
    """Home page with BMI calculator"""
    bmi_result = None
    
    if request.method == 'POST':
        try:
            weight = float(request.POST.get('weight'))
            height = float(request.POST.get('height'))
            
            # Calculate BMI
            bmi = weight / ((height / 100) ** 2)
            
            # Determine category
            if bmi < 18.5:
                category = 'Underweight'
                interpretation = 'You may need to gain weight. Consult with a healthcare provider.'
            elif 18.5 <= bmi < 25:
                category = 'Normal weight'
                interpretation = 'You have a healthy weight. Keep up the good work!'
            elif 25 <= bmi < 30:
                category = 'Overweight'
                interpretation = 'You may benefit from losing some weight through diet and exercise.'
            else:
                category = 'Obese'
                interpretation = 'Consider consulting a healthcare provider for weight management.'
            
            # Save BMI record
            BMIRecord.objects.create(
                user=request.user,
                bmi=bmi,
                category=category,
                weight=weight,
                height=height
            )
            
            bmi_result = {
                'bmi': round(bmi, 2),
                'category': category,
                'interpretation': interpretation
            }
            
        except (ValueError, TypeError):
            messages.error(request, 'Please enter valid numbers for weight and height.')
    
    # Get recent BMI records
    recent_bmi = BMIRecord.objects.filter(user=request.user)[:5]
    
    return render(request, 'fitness/home.html', {
        'bmi_result': bmi_result,
        'recent_bmi': recent_bmi
    })

@login_required
def fitness_planner_view(request):
    """Fitness planner with calorie and macro calculations"""
    meal_plan = None
    
    if request.method == 'POST':
        try:
            # Get user data
            age = int(request.POST.get('age'))
            gender = request.POST.get('gender')
            weight = float(request.POST.get('weight'))
            height = float(request.POST.get('height'))
            activity_level = request.POST.get('activity_level')
            goal = request.POST.get('goal')
            
            # Calculate BMR using Mifflin-St Jeor Equation
            if gender == 'male':
                bmr = (10 * weight) + (6.25 * height) - (5 * age) + 5
            else:
                bmr = (10 * weight) + (6.25 * height) - (5 * age) - 161
            
            # Calculate TDEE based on activity level
            activity_multipliers = {
                'sedentary': 1.2,
                'light': 1.375,
                'moderate': 1.55,
                'very': 1.725,
                'extra': 1.9
            }
            
            tdee = bmr * activity_multipliers.get(activity_level, 1.2)
            
            # Adjust calories based on goal
            if goal == 'lose':
                target_calories = tdee - 500  # 500 calorie deficit
                calorie_adjustment = '-500 (for weight loss)'
            elif goal == 'gain':
                target_calories = tdee + 300  # 300 calorie surplus
                calorie_adjustment = '+300 (for muscle gain)'
            else:
                target_calories = tdee
                calorie_adjustment = '0 (maintenance)'
            
            # Calculate macros
            # Protein: 2g per kg of body weight
            protein_grams = weight * 2
            protein_calories = protein_grams * 4
            
            # Fats: 25-30% of total calories
            fats_calories = target_calories * 0.27
            fats_grams = fats_calories / 9
            
            # Carbs: Remaining calories
            carbs_calories = target_calories - protein_calories - fats_calories
            carbs_grams = carbs_calories / 4
            
            # Save calculation
            CalorieCalculation.objects.create(
                user=request.user,
                bmr=bmr,
                tdee=tdee,
                target_calories=target_calories,
                protein_grams=protein_grams,
                carbs_grams=carbs_grams,
                fats_grams=fats_grams,
                goal=goal
            )
            
            # Update user profile
            profile = request.user.profile
            profile.age = age
            profile.gender = gender
            profile.weight = weight
            profile.height = height
            profile.activity_level = activity_level
            profile.fitness_goal = goal
            profile.save()
            
            meal_plan = {
                'bmr': round(bmr, 0),
                'tdee': round(tdee, 0),
                'target_calories': round(target_calories, 0),
                'calorie_adjustment': calorie_adjustment,
                'protein_grams': round(protein_grams, 1),
                'protein_calories': round(protein_calories, 0),
                'carbs_grams': round(carbs_grams, 1),
                'carbs_calories': round(carbs_calories, 0),
                'fats_grams': round(fats_grams, 1),
                'fats_calories': round(fats_calories, 0),
                'goal': goal,
                'goal_display': dict(CalorieCalculation.GOAL_CHOICES)[goal]
            }
            
            messages.success(request, 'Meal plan generated successfully!')
            
        except (ValueError, TypeError) as e:
            messages.error(request, 'Please enter valid data in all fields.')
    
    # Get user profile for pre-filling form
    profile = request.user.profile
    recent_plans = CalorieCalculation.objects.filter(user=request.user)[:5]
    
    return render(request, 'fitness/planner.html', {
        'meal_plan': meal_plan,
        'profile': profile,
        'recent_plans': recent_plans
    })
