"""
Machine Learning utilities for fitness analytics and predictions
"""
import numpy as np
from sklearn.linear_model import LinearRegression
from datetime import datetime, timedelta
from django.db.models import Avg

def analyze_weight_trend(weight_data):
    """
    Analyze weight trend using linear regression
    
    Args:
        weight_data: List of tuples [(date, weight), ...]
    
    Returns:
        dict with trend analysis results
    """
    if len(weight_data) < 2:
        return {
            'trend': 'insufficient_data',
            'slope': 0,
            'weekly_change': 0,
            'confidence': 0
        }
    
    # Convert dates to days since first entry
    first_date = weight_data[0][0]
    X = np.array([(date - first_date).days for date, _ in weight_data]).reshape(-1, 1)
    y = np.array([weight for _, weight in weight_data])
    
    # Fit linear regression
    model = LinearRegression()
    model.fit(X, y)
    
    # Calculate R² score (confidence)
    confidence = model.score(X, y)
    
    # Calculate weekly change (slope * 7 days)
    daily_change = model.coef_[0]
    weekly_change = daily_change * 7
    
    # Determine trend
    if abs(weekly_change) < 0.1:
        trend = 'stable'
    elif weekly_change > 0:
        trend = 'gaining'
    else:
        trend = 'losing'
    
    return {
        'trend': trend,
        'slope': daily_change,
        'weekly_change': weekly_change,
        'confidence': max(0, min(1, confidence)),
        'model': model,
        'X': X,
        'y': y
    }

def predict_goal_achievement(current_weight, target_weight, weight_data, user_goal):
    """
    Predict if and when user will achieve their goal
    
    Args:
        current_weight: Current weight in kg
        target_weight: Target weight in kg
        weight_data: List of tuples [(date, weight), ...]
        user_goal: 'lose', 'gain', or 'maintain'
    
    Returns:
        dict with prediction results
    """
    trend_analysis = analyze_weight_trend(weight_data)
    
    if trend_analysis['trend'] == 'insufficient_data':
        return {
            'will_achieve': False,
            'predicted_date': None,
            'weeks_needed': None,
            'current_trend': 'Not enough data to make a prediction',
            'recommendations': 'Keep tracking your weight for at least 2 weeks to get predictions.',
            'confidence': 0
        }
    
    weekly_change = trend_analysis['weekly_change']
    weight_difference = target_weight - current_weight
    
    # Check if trend aligns with goal
    if user_goal == 'lose' and weekly_change >= 0:
        will_achieve = False
        recommendation = "Your weight is stable or increasing. To lose weight, create a calorie deficit by reducing intake or increasing activity."
    elif user_goal == 'gain' and weekly_change <= 0:
        will_achieve = False
        recommendation = "Your weight is stable or decreasing. To gain muscle, increase calorie intake and focus on protein-rich foods."
    elif user_goal == 'maintain' and abs(weekly_change) > 0.2:
        will_achieve = False
        recommendation = "Your weight is changing. To maintain, adjust your calorie intake to match your expenditure."
    else:
        # Calculate weeks needed
        if abs(weekly_change) < 0.01:
            weeks_needed = None
            will_achieve = False
            recommendation = "Your weight is very stable. Adjust your diet or exercise routine to see progress."
        else:
            weeks_needed = abs(weight_difference / weekly_change)
            
            # Predict date
            predicted_date = datetime.now().date() + timedelta(weeks=weeks_needed)
            
            # Healthy weight loss/gain is 0.5-1 kg per week
            if user_goal in ['lose', 'gain']:
                if 0.3 <= abs(weekly_change) <= 1.0:
                    will_achieve = True
                    recommendation = f"Great progress! You're on track to reach your goal by {predicted_date.strftime('%B %d, %Y')}. Keep up the good work!"
                elif abs(weekly_change) < 0.3:
                    will_achieve = True
                    recommendation = f"You're making slow but steady progress. Consider slightly adjusting your calorie intake to reach your goal faster."
                else:
                    will_achieve = False
                    recommendation = "Your weight is changing too rapidly. This may not be sustainable. Aim for 0.5-1 kg per week for healthy progress."
            else:
                will_achieve = True
                recommendation = "You're maintaining your weight well. Continue your current routine."
            
            return {
                'will_achieve': will_achieve,
                'predicted_date': predicted_date if will_achieve and weeks_needed else None,
                'weeks_needed': weeks_needed if will_achieve else None,
                'current_trend': f"You're {'losing' if weekly_change < 0 else 'gaining'} {abs(weekly_change):.2f} kg per week on average",
                'recommendations': recommendation,
                'confidence': trend_analysis['confidence']
            }
    
    return {
        'will_achieve': will_achieve,
        'predicted_date': None,
        'weeks_needed': None,
        'current_trend': f"You're {'losing' if weekly_change < 0 else 'gaining' if weekly_change > 0 else 'maintaining'} {abs(weekly_change):.2f} kg per week on average",
        'recommendations': recommendation,
        'confidence': trend_analysis['confidence']
    }

def generate_recommendations(user_profile, calorie_data, weight_trend):
    """
    Generate personalized recommendations based on user data
    
    Args:
        user_profile: UserProfile instance
        calorie_data: Recent calorie tracking data
        weight_trend: Weight trend analysis results
    
    Returns:
        list of recommendation strings
    """
    recommendations = []
    
    # Weight trend recommendations
    if weight_trend['trend'] == 'stable' and user_profile.fitness_goal != 'maintain':
        recommendations.append("💡 Your weight is stable. Consider adjusting your calorie intake to see progress toward your goal.")
    
    # Calorie tracking recommendations
    if calorie_data:
        avg_adherence = calorie_data.get('avg_adherence', 0)
        if avg_adherence < 70:
            recommendations.append("📊 Try to stay closer to your daily calorie target for better results.")
        elif avg_adherence > 95:
            recommendations.append("🎯 Excellent adherence to your meal plan! Keep it up!")
    
    # Goal-specific recommendations
    if user_profile.fitness_goal == 'gain':
        recommendations.append("💪 Focus on protein-rich foods and strength training to build muscle effectively.")
    elif user_profile.fitness_goal == 'lose':
        recommendations.append("🏃 Combine your calorie deficit with regular cardio for optimal fat loss.")
    
    # Activity level recommendations
    if user_profile.activity_level == 'sedentary':
        recommendations.append("🚶 Consider increasing your activity level with daily walks or light exercise.")
    
    return recommendations
