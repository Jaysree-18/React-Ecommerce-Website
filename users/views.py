from django.shortcuts import render, redirect
from django.contrib import messages
from django.contrib.auth.hashers import make_password, check_password
from config.db import users_collection, submissions_collection, assessments_collection
from bson.objectid import ObjectId

from datetime import datetime, timedelta

def login_view(request):
    if request.method == 'POST':
        email = request.POST.get('email')
        password = request.POST.get('password')

        user = users_collection.find_one({'email': email})
        if user and check_password(password, user['password']):
            last_practice = user.get('last_practice')
            streak = user.get('streak', 0)
            today = datetime.now().date()
            
            if last_practice:
                last_practice_date = datetime.strptime(last_practice, "%Y-%m-%d").date()
                if last_practice_date < today - timedelta(days=1):
                    # Streak broken
                    streak = 0
                
            login_count = user.get('login_count', 0) + 1
                
            users_collection.update_one(
                {'_id': user['_id']},
                {'$set': {'last_login': today.strftime("%Y-%m-%d"), 'streak': streak, 'login_count': login_count}}
            )

            request.session['login_time'] = datetime.now().timestamp()

            request.session['user_id'] = str(user['_id'])
            request.session['user_name'] = user['name']
            request.session['is_admin'] = user.get('is_admin', False)
            messages.success(request, f'Successfully logged in! Your current streak is {streak} day(s) 🔥')
            return redirect('home')
        else:
            messages.error(request, 'Invalid email or password.')

    return render(request, 'users/login.html')

def signup_view(request):
    if request.method == 'POST':
        name = request.POST.get('name')
        email = request.POST.get('email')
        password = request.POST.get('password')

        if users_collection.find_one({'email': email}):
            messages.error(request, 'Email already exists.')
        else:
            new_user = {
                'name': name,
                'email': email,
                'password': make_password(password),
                'score': 0,
                'is_admin': False
            }
            users_collection.insert_one(new_user)
            messages.success(request, 'Account created successfully! Please login.')
            return redirect('login')

    return render(request, 'users/signup.html')

def logout_view(request):
    user_id = request.session.get('user_id')
    login_time = request.session.get('login_time')
    
    if user_id and login_time:
        time_spent_minutes = int((datetime.now().timestamp() - login_time) / 60)
        users_collection.update_one(
            {'_id': ObjectId(user_id)},
            {'$inc': {'time_spent': time_spent_minutes}}
        )
        
    request.session.flush()
    messages.success(request, 'Successfully logged out.')
    return redirect('home')

from config.db import users_collection, submissions_collection, assessments_collection

def profile_view(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
    
    user = users_collection.find_one({'_id': ObjectId(user_id)})
    submissions = list(submissions_collection.find({'user_id': user_id}).sort('_id', -1))
    assessments = list(assessments_collection.find({'user_id': user_id}).sort('_id', -1))
    
    context = {
        'user_data': user,
        'submissions': submissions,
        'assessments': assessments
    }
    return render(request, 'users/profile.html', context)

def history_view(request):
    user_id = request.session.get('user_id')
    if not user_id:
        return redirect('login')
        
    user = users_collection.find_one({'_id': ObjectId(user_id)})
    if not user:
        return redirect('login')
        
    submissions = list(submissions_collection.find({'user_id': user_id}).sort('timestamp', -1))
    assessments = list(assessments_collection.find({'user_id': user_id}).sort('timestamp', -1))
    
    return render(request, 'users/history.html', {
        'submissions': submissions,
        'assessments': assessments
    })
