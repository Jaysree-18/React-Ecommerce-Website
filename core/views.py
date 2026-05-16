import json
import urllib.request
from django.shortcuts import render, redirect
from django.http import JsonResponse
from config.db import questions_collection, test_cases_collection, submissions_collection, assessments_collection
from core.utils import generate_ai_hint, generate_mcqs, generate_dynamic_coding_question
from bson.objectid import ObjectId
from datetime import datetime

def home(request):
    return render(request, 'core/home.html')

def editor(request, question_id=None):
    if not request.session.get('user_id'):
        return redirect('login')
        
    difficulty = request.GET.get('difficulty', 'Easy')
    lang = request.GET.get('lang', 'python')
        
    if question_id:
        try:
            question = questions_collection.find_one({'_id': ObjectId(question_id)})
        except Exception:
            question = None
    else:
        # Fetch user's previous solved titles
        solved_titles = []
        user_id = request.session.get('user_id')
        if user_id:
            past_submissions = submissions_collection.find({'user_id': user_id, 'status': 'Passed'})
            solved_titles = list(set([sub.get('question_title') for sub in past_submissions if sub.get('question_title')]))

        # To speed up the server, check for an existing question first
        existing_question = questions_collection.find_one({
            'difficulty': {'$regex': f'^{difficulty}$', '$options': 'i'},
            'language': lang,
            'title': {'$nin': solved_titles}
        })

        if existing_question:
            question = existing_question
        else:
            # Dynamically generate a new question if none found
            ai_question = generate_dynamic_coding_question(lang, difficulty, solved_titles)
            
            # Save generated question to DB so it can be verified on submit
            question = {
                'title': ai_question['title'],
                'description': ai_question['description'],
                'difficulty': ai_question['difficulty'],
                'language': lang,
                'created_at': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            res = questions_collection.insert_one(question)
            question['_id'] = res.inserted_id
            
            # Save the test cases for this question
            test_cases_collection.insert_one({
                'question_id': str(res.inserted_id),
                'input': ai_question['sample_input'],
                'expected_output': ai_question['sample_output'],
                'is_hidden': False
            })
            test_cases_collection.insert_one({
                'question_id': str(res.inserted_id),
                'input': ai_question['hidden_input'],
                'expected_output': ai_question['hidden_output'],
                'is_hidden': True
            })
        
    if not question:
        return redirect('home')
    
    question['str_id'] = str(question['_id'])
    
    # Fetch sample test cases
    sample_cases = list(test_cases_collection.find({'question_id': question['str_id'], 'is_hidden': False}))
        
    return render(request, 'core/editor.html', {
        'question': question, 
        'sample_cases': sample_cases,
        'current_lang': question.get('language', 'python')
    })

PISTON_RUNTIMES_CACHE = None

def get_piston_runtimes():
    global PISTON_RUNTIMES_CACHE
    if PISTON_RUNTIMES_CACHE is not None:
        return PISTON_RUNTIMES_CACHE
    req = urllib.request.Request('https://emkc.org/api/v2/piston/runtimes')
    req.add_header('User-Agent', 'Mozilla/5.0')
    with urllib.request.urlopen(req, timeout=5) as response:
        PISTON_RUNTIMES_CACHE = json.loads(response.read().decode('utf-8'))
    return PISTON_RUNTIMES_CACHE

def execute_piston(language, code, stdin=""):
    try:
        runtimes = get_piston_runtimes()
    except:
        # Trigger fallback
        raise Exception("API down")
        
    piston_lang = language
    if language == 'cpp': piston_lang = 'c++'
    
    runtime = next((r for r in runtimes if r['language'] == piston_lang), None)
    if not runtime:
        # Raise exception to trigger the local execution fallback
        raise Exception(f'Language {language} is not supported by Piston API')
        
    payload = {
        "language": piston_lang,
        "version": runtime['version'],
        "files": [{"name": "main", "content": code}],
        "stdin": stdin
    }

    exec_req = urllib.request.Request(
        'https://emkc.org/api/v2/piston/execute',
        data=json.dumps(payload).encode('utf-8'),
        headers={'Content-Type': 'application/json', 'User-Agent': 'Mozilla/5.0'},
        method='POST'
    )
    
    try:
        with urllib.request.urlopen(exec_req) as exec_response:
            return json.loads(exec_response.read().decode('utf-8'))
    except Exception as e:
        # Fallback for 401 Unauthorized or API down (Local Execution)
        import subprocess
        import tempfile
        import os
        import re
        import shutil
        
        try:
            if language == 'python':
                with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False) as f:
                    f.write(code)
                    tmp_name = f.name
                process = subprocess.run(['python', tmp_name], input=stdin, text=True, capture_output=True, timeout=5, shell=True)
                os.remove(tmp_name)
            elif language == 'javascript':
                with tempfile.NamedTemporaryFile(mode='w', suffix='.js', delete=False) as f:
                    f.write(code)
                    tmp_name = f.name
                process = subprocess.run(['node', tmp_name], input=stdin, text=True, capture_output=True, timeout=5, shell=True)
                os.remove(tmp_name)
            elif language in ['c', 'cpp']:
                ext = '.c' if language == 'c' else '.cpp'
                compiler = 'gcc' if language == 'c' else 'g++'
                with tempfile.NamedTemporaryFile(mode='w', suffix=ext, delete=False) as f:
                    f.write(code)
                    tmp_name = f.name
                exe_name = tmp_name[:-len(ext)] + '.exe'
                compile_proc = subprocess.run(f'{compiler} "{tmp_name}" -o "{exe_name}"', text=True, capture_output=True, timeout=10, shell=True)
                if compile_proc.returncode != 0:
                    os.remove(tmp_name)
                    return {'compile': {'output': ''}, 'run': {'output': '', 'stderr': compile_proc.stderr or f'Compiler {compiler} not found', 'code': 1}}
                process = subprocess.run(f'"{exe_name}"', input=stdin, text=True, capture_output=True, timeout=5, shell=True)
                os.remove(tmp_name)
                if os.path.exists(exe_name): os.remove(exe_name)
            elif language == 'java':
                match = re.search(r'class\s+([A-Za-z0-9_]+)', code)
                class_name = match.group(1) if match else "Main"
                tmp_dir = tempfile.mkdtemp()
                tmp_name = os.path.join(tmp_dir, f'{class_name}.java')
                with open(tmp_name, 'w') as f:
                    f.write(code)
                compile_proc = subprocess.run(f'javac "{tmp_name}"', text=True, capture_output=True, timeout=10, shell=True)
                if compile_proc.returncode != 0:
                    shutil.rmtree(tmp_dir, ignore_errors=True)
                    return {'compile': {'output': ''}, 'run': {'output': '', 'stderr': compile_proc.stderr or 'javac not found', 'code': 1}}
                process = subprocess.run(f'java -cp "{tmp_dir}" {class_name}', input=stdin, text=True, capture_output=True, timeout=5, shell=True)
                shutil.rmtree(tmp_dir, ignore_errors=True)
            else:
                return {'compile': {'output': ''}, 'run': {'output': f'Local execution not supported for {language}', 'stderr': '', 'code': 1}}
                
            return {
                'compile': {'output': ''},
                'run': {
                    'output': process.stdout,
                    'stderr': process.stderr,
                    'code': process.returncode
                }
            }
        except Exception as inner_e:
            return {'compile': {'output': ''}, 'run': {'output': '', 'stderr': str(inner_e), 'code': 1}}

def run_code(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        language = data.get('language')
        code = data.get('code')
        stdin = data.get('stdin', '')
        # Simple run without test cases
        exec_result = execute_piston(language, code, stdin)
        return JsonResponse(exec_result)
    return JsonResponse({'error': 'Invalid request'}, status=405)

def submit_code(request):
    if request.method == 'POST':
        data = json.loads(request.body)
        language = data.get('language')
        code = data.get('code')
        question_id = data.get('question_id')
        
        import re
        if language == 'python':
            code = re.sub(r'input\s*\([^)]*\)', 'input()', code)
            
        user_id = request.session.get('user_id')
        
        if not user_id:
            return JsonResponse({'error': 'Not logged in'}, status=401)
            
        if question_id and question_id != 'dummy':
            test_cases = list(test_cases_collection.find({'question_id': question_id}))
            passed_all = True
            error_msg = ""
            last_output = ""
            
            for i, tc in enumerate(test_cases):
                res = execute_piston(language, code, tc.get('input', ''))
                run_res = res.get('run', {})
                out = run_res.get('output', '').strip()
                err = run_res.get('stderr', '').strip()
                if i == 0:
                    last_output = out
                
                if err or run_res.get('code', 0) != 0:
                    passed_all = False
                    error_msg = err if err else out
                    break
                    
                expected_str = str(tc.get('expected_output', '')).strip()
                if out != expected_str:
                    # Allow extra prompt text before the actual output
                    if not out.endswith(expected_str):
                        passed_all = False
                        error_msg = f"Failed on input: {tc.get('input')}. Expected {expected_str}, got {out}"
                        break
            
            status = 'Passed' if passed_all else 'Failed'
            hint = ""
            if not passed_all and error_msg:
                hint = generate_ai_hint(error_msg, language)
                
            submissions_collection.insert_one({
                'user_id': user_id,
                'question_id': question_id,
                'question_title': questions_collection.find_one({'_id': ObjectId(question_id)})['title'] if question_id != 'dummy' else 'Practice Run',
                'language': language,
                'code': code,
                'status': status,
                'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
            
            if passed_all:
                from config.db import users_collection
                user = users_collection.find_one({'_id': ObjectId(user_id)})
                if user:
                    today_str = datetime.now().strftime("%Y-%m-%d")
                    
                    updates = {'$inc': {'practice_count': 1}}
                    
                    if user.get('last_practice') != today_str:
                        updates['$set'] = {'last_practice': today_str}
                        updates['$inc']['streak'] = 1
                        
                    users_collection.update_one(
                        {'_id': ObjectId(user_id)},
                        updates
                    )
            
            
            return JsonResponse({
                'success': True,
                'passed': passed_all,
                'output': last_output,
                'error': error_msg,
                'hint': hint
            })
        else:
            # Dummy run
            res = execute_piston(language, code)
            return JsonResponse({'success': True, 'passed': True, 'output': res.get('run', {}).get('output')})
            
    return JsonResponse({'error': 'Invalid request'}, status=405)

def assessment_setup(request):
    if not request.session.get('user_id'): return redirect('login')
    if request.method == 'POST':
        language = request.POST.get('language')
        difficulty = request.POST.get('difficulty')
        
        # Fetch user's past MCQs
        user_id = request.session.get('user_id')
        solved_mcqs = []
        if user_id:
            past_assessments = assessments_collection.find({'user_id': user_id})
            for a in past_assessments:
                solved_mcqs.extend(a.get('questions_asked', []))
        
        # Generate MCQs using AI
        questions = generate_mcqs(language, difficulty, 5, list(set(solved_mcqs)))
        request.session['quiz_data'] = {
            'language': language,
            'difficulty': difficulty,
            'questions': questions
        }
        return redirect('assessment_quiz')
        
    return render(request, 'core/assessment_setup.html')

def assessment_quiz(request):
    if not request.session.get('user_id'): return redirect('login')
    quiz_data = request.session.get('quiz_data')
    if not quiz_data: return redirect('assessment_setup')
    
    if request.method == 'POST':
        score = 0
        total = len(quiz_data['questions'])
        for i, q in enumerate(quiz_data['questions']):
            ans = request.POST.get(f'q_{i}')
            if ans == q['answer']:
                score += 1
                
        percentage = (score / total) * 100
        passed = percentage >= 60  # 60% passing criteria as requested
        
        assessments_collection.insert_one({
            'user_id': request.session['user_id'],
            'language': quiz_data['language'],
            'difficulty': quiz_data['difficulty'],
            'score': score,
            'total': total,
            'percentage': percentage,
            'passed': passed,
            'questions_asked': [q['question'] for q in quiz_data['questions']],
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        })
        
        request.session['last_result'] = {'score': percentage, 'passed': passed, 'total': total, 'correct': score}
        return redirect('assessment_result')
        
    return render(request, 'core/assessment_quiz.html', {'quiz': quiz_data})

def assessment_result(request):
    if not request.session.get('user_id'): return redirect('login')
    result = request.session.get('last_result')
    if not result: return redirect('assessment_setup')
    return render(request, 'core/assessment_result.html', {'result': result})
