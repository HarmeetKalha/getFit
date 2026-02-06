from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.http import JsonResponse, HttpResponse
from datetime import date, timedelta, datetime
from .models import WeightProgress, GoalPrediction
from .ml_utils import analyze_weight_trend, predict_goal_achievement, generate_recommendations
from tracker.models import DailyLog
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import io
import base64
import numpy as np
from sklearn.linear_model import LinearRegression

@login_required
def analytics_dashboard(request):
    """Analytics dashboard with ML predictions and visualizations"""
    
    # Get weight progress data
    weight_data = WeightProgress.objects.filter(user=request.user).order_by('date')
    
    # Get latest prediction
    latest_prediction = GoalPrediction.objects.filter(user=request.user).order_by('-created_at').first()
    
    # Prepare chart data for Chart.js
    chart_data = {
        'dates': [wp.date.strftime('%Y-%m-%d') for wp in weight_data],
        'weights': [float(wp.weight) for wp in weight_data]
    }
    
    # Generate ML-powered graphs if we have enough data
    graphs = {}
    analysis_summary = None
    
    if weight_data.count() >= 2:
        graphs = generate_analytics_graphs(request.user, weight_data)
        analysis_summary = generate_analysis_summary(request.user, weight_data)
    
    context = {
        'weight_data': weight_data,
        'latest_prediction': latest_prediction,
        'chart_data': chart_data,
        'graphs': graphs,
        'analysis_summary': analysis_summary,
    }
    
    return render(request, 'analytics/dashboard.html', context)

def generate_analytics_graphs(user, weight_data):
    """Generate matplotlib graphs and return as base64 encoded images"""
    graphs = {}
    
    # Prepare data
    dates = [wp.date for wp in weight_data]
    weights = [float(wp.weight) for wp in weight_data]
    
    # Set style
    plt.style.use('dark_background')
    
    # 1. Weight Progress with Trend Line
    fig, ax = plt.subplots(figsize=(10, 6))
    
    # Use simple indices for x-axis
    x_indices = list(range(len(weights)))
    ax.plot(x_indices, weights, marker='o', linestyle='-', linewidth=2, 
            markersize=8, color='#6366f1', label='Actual Weight')
    
    # Add trend line using linear regression
    if len(weights) >= 2:
        model = LinearRegression()
        X = np.array(x_indices).reshape(-1, 1)
        y = np.array(weights)
        model.fit(X, y)
        trend_line = model.predict(X)
        ax.plot(x_indices, trend_line, linestyle='--', linewidth=2, 
                color='#f59e0b', label='Trend Line', alpha=0.8)
    
    # Add target weight line if set
    if user.profile.target_weight:
        ax.axhline(y=float(user.profile.target_weight), color='#10b981', 
                   linestyle=':', linewidth=2, label='Target Weight')
    
    # Format x-axis with date labels (show actual dates)
    num_labels = min(10, len(x_indices))
    tick_step = max(1, len(x_indices) // num_labels)
    tick_indices = x_indices[::tick_step]
    tick_labels = [dates[i].strftime('%b %d') for i in range(0, len(dates), tick_step)]
    
    ax.set_xticks(tick_indices)
    ax.set_xticklabels(tick_labels, rotation=45)
    
    ax.set_xlabel('Date', fontsize=12, color='#cbd5e1')
    ax.set_ylabel('Weight (kg)', fontsize=12, color='#cbd5e1')
    ax.set_title('Weight Progress Over Time', fontsize=14, fontweight='bold', color='#f1f5f9')
    ax.legend(loc='best', framealpha=0.9)
    ax.grid(True, alpha=0.2)
    ax.tick_params(colors='#94a3b8')
    fig.patch.set_facecolor('#1e293b')
    ax.set_facecolor('#0f172a')
    plt.tight_layout()
    
    graphs['weight_progress'] = fig_to_base64(fig)
    plt.close(fig)
    
    # 2. Weekly Weight Change Analysis
    if len(weights) >= 3:
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Calculate weekly changes
        weekly_changes = []
        weekly_labels = []
        for i in range(1, len(weights)):
            days_diff = (dates[i] - dates[i-1]).days
            if days_diff > 0:
                weight_change = weights[i] - weights[i-1]
                weekly_change = (weight_change / days_diff) * 7
                weekly_changes.append(weekly_change)
                weekly_labels.append(dates[i].strftime('%m/%d'))
        
        colors = ['#10b981' if change < 0 else '#ef4444' for change in weekly_changes]
        x_pos = list(range(len(weekly_changes)))
        ax.bar(x_pos, weekly_changes, color=colors, alpha=0.7, edgecolor='white', linewidth=1.5)
        ax.axhline(y=0, color='white', linestyle='-', linewidth=1, alpha=0.5)
        
        ax.set_xticks(x_pos[::max(1, len(x_pos)//10)])
        ax.set_xticklabels([weekly_labels[i] for i in x_pos[::max(1, len(x_pos)//10)]], rotation=45)
        
        ax.set_xlabel('Date', fontsize=12, color='#cbd5e1')
        ax.set_ylabel('Weekly Weight Change (kg)', fontsize=12, color='#cbd5e1')
        ax.set_title('Weekly Weight Change Analysis', fontsize=14, fontweight='bold', color='#f1f5f9')
        ax.grid(True, alpha=0.2, axis='y')
        ax.tick_params(colors='#94a3b8')
        fig.patch.set_facecolor('#1e293b')
        ax.set_facecolor('#0f172a')
        plt.tight_layout()
        
        graphs['weekly_change'] = fig_to_base64(fig)
        plt.close(fig)
    
    # 3. Prediction Forecast (if target weight is set)
    if user.profile.target_weight and len(weights) >= 2:
        fig, ax = plt.subplots(figsize=(10, 6))
        
        # Historical data
        x_indices = list(range(len(weights)))
        ax.plot(x_indices, weights, marker='o', linestyle='-', linewidth=2, 
                markersize=8, color='#6366f1', label='Historical Weight')
        
        # Predict future with bounds
        model = LinearRegression()
        X = np.array(x_indices).reshape(-1, 1)
        y = np.array(weights)
        model.fit(X, y)
        
        # Calculate how many days to reach target (or max 90 days)
        current_weight = weights[-1]
        target_weight = float(user.profile.target_weight)
        daily_change = model.coef_[0]
        
        # Determine prediction days
        if abs(daily_change) > 0.01:
            days_to_target = abs((target_weight - current_weight) / daily_change)
            prediction_days = min(int(days_to_target) + 1, 90)
        else:
            prediction_days = 90
        
        # Generate predictions but clip to reasonable bounds
        future_indices = list(range(len(weights), len(weights) + prediction_days))
        future_weights_raw = model.predict(np.array(future_indices).reshape(-1, 1))
        
        # Clip predictions to reasonable bounds (don't go below 30kg or above 200kg)
        # Also stop at target weight if trend is moving toward it
        future_weights = []
        for i, fw in enumerate(future_weights_raw):
            # Clip to reasonable bounds
            fw = max(30, min(200, fw))
            
            # If we're losing weight and reached target, stop there
            if daily_change < 0 and fw <= target_weight:
                fw = target_weight
            # If we're gaining weight and reached target, stop there
            elif daily_change > 0 and fw >= target_weight:
                fw = target_weight
            
            future_weights.append(fw)
            
            # Stop predicting once we hit target
            if abs(fw - target_weight) < 0.5:
                future_indices = future_indices[:i+1]
                future_weights = future_weights[:i+1]
                break
        
        ax.plot(future_indices, future_weights, linestyle='--', linewidth=2, 
                color='#f59e0b', label='Predicted Trend', alpha=0.8)
        
        # Target weight line
        ax.axhline(y=target_weight, color='#10b981', 
                   linestyle=':', linewidth=2, label='Target Weight')
        
        # Fill area between prediction and target
        ax.fill_between(future_indices, future_weights, target_weight, 
                        alpha=0.2, color='#10b981')
        
        # Format x-axis with actual date labels
        last_date = dates[-1]
        all_indices = x_indices + future_indices
        all_dates = dates + [last_date + timedelta(days=i+1) for i in range(len(future_indices))]
        
        # Show evenly spaced date labels
        num_labels = min(10, len(all_indices))
        tick_step = max(1, len(all_indices) // num_labels)
        tick_indices = all_indices[::tick_step]
        tick_labels = [all_dates[i].strftime('%b %d') for i in range(0, len(all_dates), tick_step)]
        
        ax.set_xticks(tick_indices)
        ax.set_xticklabels(tick_labels, rotation=45)
        
        ax.set_xlabel('Date', fontsize=12, color='#cbd5e1')
        ax.set_ylabel('Weight (kg)', fontsize=12, color='#cbd5e1')
        ax.set_title('Weight Prediction Forecast (ML-Powered)', fontsize=14, fontweight='bold', color='#f1f5f9')
        ax.legend(loc='best', framealpha=0.9)
        ax.grid(True, alpha=0.2)
        ax.tick_params(colors='#94a3b8')
        fig.patch.set_facecolor('#1e293b')
        ax.set_facecolor('#0f172a')
        plt.tight_layout()
        
        graphs['prediction_forecast'] = fig_to_base64(fig)
        plt.close(fig)
    
    # 4. BMI Trend (if height is available)
    if user.profile.height:
        fig, ax = plt.subplots(figsize=(10, 6))
        
        height_m = float(user.profile.height) / 100
        bmis = [weight / (height_m ** 2) for weight in weights]
        
        x_indices = list(range(len(bmis)))
        ax.plot(x_indices, bmis, marker='o', linestyle='-', linewidth=2, 
                markersize=8, color='#8b5cf6', label='BMI')
        
        # BMI category zones
        ax.axhspan(0, 18.5, alpha=0.1, color='#3b82f6', label='Underweight')
        ax.axhspan(18.5, 25, alpha=0.1, color='#10b981', label='Normal')
        ax.axhspan(25, 30, alpha=0.1, color='#f59e0b', label='Overweight')
        ax.axhspan(30, 50, alpha=0.1, color='#ef4444', label='Obese')
        
        # Format x-axis with date labels
        ax.set_xticks(x_indices[::max(1, len(x_indices)//10)])
        ax.set_xticklabels([dates[i].strftime('%m/%d') for i in x_indices[::max(1, len(x_indices)//10)]], rotation=45)
        
        ax.set_xlabel('Date', fontsize=12, color='#cbd5e1')
        ax.set_ylabel('BMI', fontsize=12, color='#cbd5e1')
        ax.set_title('BMI Trend Analysis', fontsize=14, fontweight='bold', color='#f1f5f9')
        ax.legend(loc='best', framealpha=0.9, fontsize=9)
        ax.grid(True, alpha=0.2)
        ax.tick_params(colors='#94a3b8')
        fig.patch.set_facecolor('#1e293b')
        ax.set_facecolor('#0f172a')
        plt.tight_layout()
        
        graphs['bmi_trend'] = fig_to_base64(fig)
        plt.close(fig)
    
    return graphs

def generate_analysis_summary(user, weight_data):
    """Generate detailed analysis summary using ML"""
    
    # Prepare data for ML
    weight_list = [(wp.date, float(wp.weight)) for wp in weight_data]
    
    # Analyze trend
    trend_analysis = analyze_weight_trend(weight_list)
    
    # Get calorie tracking data
    recent_logs = DailyLog.objects.filter(user=user).order_by('-date')[:30]
    
    summary = {
        'total_entries': weight_data.count(),
        'tracking_days': (weight_data.last().date - weight_data.first().date).days if weight_data.count() >= 2 else 0,
        'current_weight': float(weight_data.last().weight) if weight_data.exists() else 0,
        'starting_weight': float(weight_data.first().weight) if weight_data.exists() else 0,
        'total_change': 0,
        'weekly_avg_change': trend_analysis['weekly_change'],
        'trend': trend_analysis['trend'],
        'confidence': trend_analysis['confidence'] * 100,
        'insights': []
    }
    
    if weight_data.count() >= 2:
        summary['total_change'] = summary['current_weight'] - summary['starting_weight']
        
        # Generate insights
        if summary['total_change'] < 0:
            summary['insights'].append(f"📉 You've lost {abs(summary['total_change']):.1f} kg since you started tracking!")
        elif summary['total_change'] > 0:
            summary['insights'].append(f"📈 You've gained {summary['total_change']:.1f} kg since you started tracking!")
        else:
            summary['insights'].append("➡️ Your weight has remained stable since you started tracking!")
        
        if abs(summary['weekly_avg_change']) > 0.5:
            summary['insights'].append(f"⚡ Your average weekly change is {abs(summary['weekly_avg_change']):.2f} kg - that's a {'rapid' if abs(summary['weekly_avg_change']) > 1 else 'good'} pace!")
        
        if summary['confidence'] > 80:
            summary['insights'].append(f"✅ High confidence prediction ({summary['confidence']:.0f}%) - your data shows a consistent pattern!")
        elif summary['confidence'] > 50:
            summary['insights'].append(f"📊 Moderate confidence ({summary['confidence']:.0f}%) - keep tracking for more accurate predictions!")
        
        # Calorie tracking insights
        if recent_logs.exists():
            avg_adherence = sum([log.calories_percentage for log in recent_logs]) / recent_logs.count()
            summary['insights'].append(f"🎯 Your average calorie target adherence is {avg_adherence:.0f}%!")
    
    return summary

def fig_to_base64(fig):
    """Convert matplotlib figure to base64 encoded string"""
    buf = io.BytesIO()
    fig.savefig(buf, format='png', dpi=100, bbox_inches='tight', facecolor='#1e293b')
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    buf.close()
    return img_base64

@login_required
def add_weight(request):
    """Add a weight entry"""
    if request.method == 'POST':
        try:
            weight = float(request.POST.get('weight'))
            entry_date = request.POST.get('date', date.today())
            notes = request.POST.get('notes', '')
            
            # Create or update weight entry
            WeightProgress.objects.update_or_create(
                user=request.user,
                date=entry_date,
                defaults={'weight': weight, 'notes': notes}
            )
            
            # Update user profile weight
            profile = request.user.profile
            profile.weight = weight
            profile.save()
            
            messages.success(request, 'Weight entry added successfully!')
            return redirect('analytics_dashboard')
            
        except (ValueError, TypeError):
            messages.error(request, 'Please enter a valid weight.')
    
    return render(request, 'analytics/add_weight.html', {'today': date.today()})

@login_required
def generate_prediction(request):
    """Generate ML-based prediction"""
    
    # Get weight progress data
    weight_entries = WeightProgress.objects.filter(user=request.user).order_by('date')
    
    if weight_entries.count() < 2:
        messages.warning(request, 'You need at least 2 weight entries to generate predictions. Keep tracking!')
        return redirect('add_weight')
    
    # Prepare data for ML
    weight_data = [(entry.date, entry.weight) for entry in weight_entries]
    
    # Get user profile
    profile = request.user.profile
    current_weight = profile.weight
    target_weight = profile.target_weight
    user_goal = profile.fitness_goal
    
    if not target_weight:
        messages.warning(request, 'Please set a target weight in your profile first!')
        return redirect('profile')
    
    # Generate prediction
    prediction_result = predict_goal_achievement(
        current_weight=current_weight,
        target_weight=target_weight,
        weight_data=weight_data,
        user_goal=user_goal
    )
    
    # Save prediction
    GoalPrediction.objects.create(
        user=request.user,
        current_trend=prediction_result['current_trend'],
        predicted_date=prediction_result['predicted_date'],
        will_achieve=prediction_result['will_achieve'],
        recommendations=prediction_result['recommendations'],
        weekly_change=prediction_result.get('weekly_change', 0) or 0,
        confidence_score=prediction_result['confidence']
    )
    
    messages.success(request, 'Prediction generated successfully!')
    return redirect('analytics_dashboard')

@login_required
def weight_chart_data(request):
    """API endpoint for weight chart data"""
    weight_entries = WeightProgress.objects.filter(user=request.user).order_by('date')
    
    data = {
        'dates': [entry.date.strftime('%Y-%m-%d') for entry in weight_entries],
        'weights': [float(entry.weight) for entry in weight_entries]
    }
    
    # Add target weight line if set
    profile = request.user.profile
    if profile.target_weight:
        data['target_weight'] = float(profile.target_weight)
    
    return JsonResponse(data)

@login_required
def delete_weight(request, entry_id):
    """Delete a weight entry"""
    try:
        weight_entry = WeightProgress.objects.get(id=entry_id, user=request.user)
        weight_entry.delete()
        messages.success(request, 'Weight entry deleted successfully!')
    except WeightProgress.DoesNotExist:
        messages.error(request, 'Weight entry not found.')
    
    return redirect('analytics_dashboard')
