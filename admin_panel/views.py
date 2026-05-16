from django.shortcuts import render, redirect
from django.http import JsonResponse
from config.db import questions_collection, test_cases_collection
from core.utils import generate_question_from_topic
import json
from datetime import datetime

def admin_required(view_func):
    def wrapper(request, *args, **kwargs):
        if not request.session.get('is_admin'):
            return redirect('home')
        return view_func(request, *args, **kwargs)
    return wrapper

@admin_required
def dashboard_view(request):
    questions = list(questions_collection.find().sort('_id', -1))
    return render(request, 'admin_panel/dashboard.html', {'questions': questions})

@admin_required
def generate_question_api(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            topic = data.get('topic')
            if not topic:
                return JsonResponse({'error': 'Topic is required'}, status=400)
                
            # Use AI to generate
            ai_data = generate_question_from_topic(topic)
            
            # Save to MongoDB
            new_question = {
                'title': ai_data.get('title', f"Question on {topic}"),
                'description': ai_data.get('description', ''),
                'difficulty': ai_data.get('difficulty', 'Medium'),
                'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            result = questions_collection.insert_one(new_question)
            question_id = str(result.inserted_id)
            
            # Add basic test cases
            sample_in = ai_data.get('sample_input', '1')
            sample_out = ai_data.get('sample_output', '1')
            test_cases_collection.insert_one({
                'question_id': question_id,
                'input': sample_in,
                'expected_output': sample_out,
                'is_hidden': False
            })
            
            # Add a hidden test case dummy
            test_cases_collection.insert_one({
                'question_id': question_id,
                'input': sample_in + "0",
                'expected_output': sample_out + "0",
                'is_hidden': True
            })
            
            return JsonResponse({'success': True, 'question_id': question_id, 'title': new_question['title']})
        except Exception as e:
            return JsonResponse({'error': str(e)}, status=500)
    return JsonResponse({'error': 'Invalid request'}, status=405)
