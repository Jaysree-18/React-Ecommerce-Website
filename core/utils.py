import os
import json
import random
from dotenv import load_dotenv

load_dotenv()

# Check if Gemini API key exists
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

try:
    if GEMINI_API_KEY:
        from google import genai
        client = genai.Client(api_key=GEMINI_API_KEY)
    else:
        client = None
except ImportError:
    client = None

def generate_ai_hint(error_message, language):
    """Generates an AI hint based on the error message."""
    prompt = f"The user encountered the following error in their {language} code:\n{error_message}\n\nProvide a short, helpful hint to guide them without giving away the exact code solution."
    
    if client:
        try:
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
            )
            return response.text
        except Exception as e:
            return f"Please check your loop conditions or array indices. (AI Error: {str(e)})"
    else:
        # Fallback Mock logic
        hints = [
            "Check your loop conditions to avoid infinite loops or off-by-one errors.",
            "Make sure you are not accessing an index out of bounds.",
            "Double-check your variable initialization and types.",
            "Are you returning the expected output format?"
        ]
        return f"{random.choice(hints)} (Set GEMINI_API_KEY for real AI hints)"

def generate_mcqs(language, difficulty, count=5, solved_mcq_questions=None):
    """Generates MCQs using AI."""
    if solved_mcq_questions is None:
        solved_mcq_questions = []
        
    avoid_str = ""
    if solved_mcq_questions:
        avoid_str = f" DO NOT generate any questions similar to these past questions: {json.dumps(solved_mcq_questions)}."
        
    prompt = f"Generate {count} multiple choice questions strictly about {language} programming concepts and syntax. Difficulty level: {difficulty}.{avoid_str} Return ONLY a JSON array of objects. Each object should have keys: 'question', 'options' (array of 4 strings), 'answer' (the exact string of the correct option)."
    
    if client:
        try:
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
            )
            # Try to parse JSON from the response text
            text = response.text.strip()
            if text.startswith("```json"):
                text = text[7:-3].strip()
            elif text.startswith("```"):
                text = text[3:-3].strip()
            return json.loads(text)
        except Exception as e:
            print(f"GenAI MCQ Error: {e}")
            pass # Fall back to mock
            
    # Mock data fallback with varied questions per difficulty
    mock_pools = {
        'easy': [
            {"question": f"What is the primary purpose of a variable in {language}?", "options": ["To store data values", "To compile the code", "To execute loops", "To render UI"], "answer": "To store data values"},
            {"question": f"Which of the following is considered a boolean value in {language}?", "options": ["10", "'True'", "True", "3.14"], "answer": "True"},
            {"question": f"What is the correct way to write a comment in {language}?", "options": ["// comment", "/* comment */", "# comment", "Depends on the language syntax"], "answer": "Depends on the language syntax"},
            {"question": f"Which operator is typically used for assignment in {language}?", "options": ["==", "=", "===", "=>"], "answer": "="},
            {"question": f"What does the 'if' statement do in {language}?", "options": ["Iterates over an array", "Performs conditional execution", "Declares a function", "Imports a library"], "answer": "Performs conditional execution"},
            {"question": f"What is a string in {language}?", "options": ["A numerical value", "A sequence of characters", "A boolean value", "A decimal number"], "answer": "A sequence of characters"},
            {"question": f"Which of the following is a fundamental data type in {language}?", "options": ["Integer", "Database", "API", "Framework"], "answer": "Integer"},
            {"question": f"How do you start a loop in {language} typically?", "options": ["loop", "for / while", "repeat", "iterate"], "answer": "for / while"},
            {"question": f"What is the output of '2' + '2' typically in {language} if they are strings?", "options": ["4", "22", "Error", "None"], "answer": "22"},
            {"question": f"Which symbol is often used for string concatenation in {language}?", "options": ["+", "-", "*", "/"], "answer": "+"}
        ],
        'medium': [
            {"question": f"Which of the following is a core principle of Object-Oriented Programming often used in {language}?", "options": ["Encapsulation", "Compilation", "Garbage Collection", "Hoisting"], "answer": "Encapsulation"},
            {"question": f"What is the time complexity of a binary search algorithm in an array?", "options": ["O(1)", "O(n)", "O(log n)", "O(n^2)"], "answer": "O(log n)"},
            {"question": f"Which data structure operates on a Last-In-First-Out (LIFO) principle?", "options": ["Queue", "Tree", "Stack", "Linked List"], "answer": "Stack"},
            {"question": f"What does 'DRY' stand for in software development?", "options": ["Don't Repeat Yourself", "Do Run Yesterday", "Direct Return Yield", "Deploy Rapidly Yearly"], "answer": "Don't Repeat Yourself"},
            {"question": f"If an algorithm has a time complexity of O(n^2), how does the execution time grow as the input size doubles?", "options": ["It doubles", "It quadruples", "It halves", "It stays the same"], "answer": "It quadruples"},
            {"question": f"Which of the following is used to handle exceptions/errors gracefully in {language}?", "options": ["if-else blocks", "try-catch blocks", "switch statements", "for loops"], "answer": "try-catch blocks"},
            {"question": f"What is a common use case for a Hash Map (or Dictionary)?", "options": ["Sorting elements", "O(1) key-value lookups", "LIFO storage", "Rendering UI"], "answer": "O(1) key-value lookups"},
            {"question": f"In {language}, what is a function that calls itself known as?", "options": ["Iterative function", "Recursive function", "Anonymous function", "Lambda function"], "answer": "Recursive function"},
            {"question": f"Which algorithmic paradigm breaks a problem down into smaller subproblems and combines their solutions?", "options": ["Greedy", "Dynamic Programming", "Divide and Conquer", "Backtracking"], "answer": "Divide and Conquer"},
            {"question": f"What is the primary purpose of version control systems like Git?", "options": ["To compile code faster", "To track changes and collaborate", "To detect syntax errors", "To execute cloud servers"], "answer": "To track changes and collaborate"}
        ],
        'hard': [
            {"question": f"What is the concept of a closure in {language}?", "options": ["A function that remembers its outer lexical environment", "A way to close database connections", "A technique to end an application", "A compilation step"], "answer": "A function that remembers its outer lexical environment"},
            {"question": f"Which of the following algorithms is used to find the shortest path in a graph?", "options": ["Depth First Search", "Dijkstra's Algorithm", "Merge Sort", "Binary Search"], "answer": "Dijkstra's Algorithm"},
            {"question": f"What does the term 'Concurrency' mean in the context of {language}?", "options": ["Executing multiple sequences of instructions simultaneously", "Running code on a single thread", "Connecting to a database", "Compiling code in parallel"], "answer": "Executing multiple sequences of instructions simultaneously"},
            {"question": f"What is the worst-case time complexity of QuickSort?", "options": ["O(n log n)", "O(n)", "O(n^2)", "O(log n)"], "answer": "O(n^2)"},
            {"question": f"Which data structure is most suitable for implementing a priority queue?", "options": ["Array", "Linked List", "Heap", "Stack"], "answer": "Heap"},
            {"question": f"In {language}, what is a common problem associated with multithreading?", "options": ["Syntax Errors", "Deadlocks", "Compilation Failures", "Infinite Loops"], "answer": "Deadlocks"},
            {"question": f"What does 'Garbage Collection' refer to in modern programming languages?", "options": ["Removing unused libraries", "Automatic memory management", "Deleting old log files", "Clearing the cache"], "answer": "Automatic memory management"},
            {"question": f"Which of the following is a characteristic of Dynamic Programming?", "options": ["Greedy choices", "Overlapping subproblems", "Randomized pivots", "LIFO execution"], "answer": "Overlapping subproblems"},
            {"question": f"What is a 'Race Condition' in software development?", "options": ["Optimizing code for speed", "When multiple threads access shared data concurrently", "A fast compilation process", "A type of loop structure"], "answer": "When multiple threads access shared data concurrently"},
            {"question": f"Which design pattern ensures that only one instance of a class exists?", "options": ["Factory", "Observer", "Singleton", "Decorator"], "answer": "Singleton"}
        ]
    }
    
    diff_key = difficulty.lower()
    mock_pool = mock_pools.get(diff_key, mock_pools['easy'])
    
    # Shuffle and pick `count` unique questions
    random.shuffle(mock_pool)
    filtered_pool = [q for q in mock_pool if f"[{difficulty}] {q['question']}" not in solved_mcq_questions]
    if not filtered_pool:
        filtered_pool = mock_pool
        
    selected_questions = filtered_pool[:count]
    
    # If count is somehow larger than the pool, just cycle them
    if count > len(filtered_pool):
        selected_questions = (filtered_pool * ((count // len(filtered_pool)) + 1))[:count]
        
    result = []
    for i, q in enumerate(selected_questions):
        modified_q = q.copy()
        modified_q['question'] = f"[{difficulty}] {modified_q['question']}"
        result.append(modified_q)
        
    return result

def generate_question_from_topic(topic):
    """Generates a coding question from a topic."""
    prompt = f"Generate a coding question based on the topic: '{topic}'. Return a JSON object with keys: 'title', 'description', 'difficulty' (Easy, Medium, Hard), 'sample_input', 'sample_output'."
    
    if client:
        try:
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
            )
            text = response.text.strip()
            if text.startswith("```json"):
                text = text[7:-3].strip()
            elif text.startswith("```"):
                text = text[3:-3].strip()
            return json.loads(text)
        except Exception as e:
            print(f"GenAI Topic Error: {e}")
            pass
            
    # Mock data fallback
    return {
        "title": f"Solve: {topic}",
        "description": f"Write a program to solve {topic}. Make sure it is efficient.",
        "difficulty": "Medium",
        "sample_input": "5",
        "sample_output": "120"
    }

def generate_dynamic_coding_question(language, difficulty, solved_titles=None):
    """Generates a dynamic coding question for a specific language and difficulty."""
    if solved_titles is None:
        solved_titles = []
        
    import random
    
    topics_pool = {
        'easy': [
            "Print 'Hello World'", "Print your name", "Take input and print it", "Add two numbers", "Swap two numbers",
            "Check even or odd", "Check positive/negative", "Find largest of 2 numbers", "Find largest of 3 numbers", "Check leap year",
            "Print 1 to 100", "Print 100 to 1", "Print even numbers (1 to 50)", "Print odd numbers (1 to 50)", "Sum of first n numbers",
            "Factorial of a number", "Reverse a number", "Count digits", "Sum of digits", "Check palindrome number",
            "Reverse string", "Check palindrome string", "Count vowels", "Convert to uppercase", "Find string length",
            "Print array elements", "Find sum of array", "Find max element", "Find min element", "Count elements",
            "Print multiplication table", "Find square of number", "Find cube of number", "Check divisible by 5", "Check divisible by 3 and 7"
        ],
        'medium': [
            "Check prime number", "Print primes up to n", "Fibonacci series", "Armstrong number", "Perfect number",
            "Print star triangle", "Print pyramid", "Print inverted triangle", "Print diamond pattern", "Count frequency of digits",
            "Second largest element", "Remove duplicates", "Merge two arrays", "Sort array (manual)", "Find frequency of elements",
            "Check anagram", "First non-repeating character", "Count each character", "Remove spaces", "Replace characters",
            "Function for factorial", "Function for prime", "Function for max element", "Function for reverse string", "Function for sum of array",
            "Linear search", "Binary search", "Bubble sort", "Selection sort", "Insertion sort",
            "GCD of two numbers", "LCM of two numbers", "Sum of even digits", "Product of digits", "Check strong number"
        ],
        'hard': [
            "Kadane’s Algorithm (max subarray sum)", "Rotate array", "Find missing number", "Find duplicate element", "Intersection of arrays",
            "Longest substring without repeating characters", "String compression", "Check valid palindrome (ignore symbols)", "Longest common prefix", "Group anagrams",
            "Factorial using recursion", "Fibonacci using recursion", "Tower of Hanoi", "Reverse string using recursion", "Sum of array using recursion",
            "Implement stack", "Implement queue", "Check balanced parentheses", "Reverse stack", "Find middle element of stack",
            "Two sum problem", "Majority element", "Move zeros to end", "Stock buy and sell", "Trapping rain water",
            "Pascal’s triangle", "Number pyramid", "Spiral matrix print", "Zigzag pattern", "Matrix multiplication"
        ]
    }
    diff_key = difficulty.lower()
    
    available_topics = [t for t in topics_pool.get(diff_key, topics_pool['easy']) if f"{language} - {t}" not in solved_titles]
    if not available_topics:
        available_topics = [f"Bonus Challenge {random.randint(1, 1000)}"]
        
    selected_topic = random.choice(available_topics)
    
    avoid_str = ""
    if solved_titles:
        avoid_str = f" DO NOT generate a question with any of these titles or topics: {json.dumps(solved_titles)}."
        
    diff_instructions = ""
    if difficulty.lower() == 'easy':
        diff_instructions = "CRITICAL: This is an EASY level question. Make it EXTREMELY basic. Ask for simple arithmetic, basic loops, or basic string printing. NO complex logic, NO arrays of objects, NO nested loops. Ensure the input/output are simple primitives like integers or strings."
    elif difficulty.lower() == 'medium':
        diff_instructions = "This is a MEDIUM level question. Include moderate logic like array manipulation, string processing, or basic algorithms."
    elif difficulty.lower() == 'hard':
        diff_instructions = "This is a HARD level question. Include advanced algorithms, complex data structures, and edge cases."
        
    prompt = f"Generate a simple, direct, and straightforward coding question strictly for a {language} programmer at a {difficulty} difficulty level. Focus on the topic: '{selected_topic}'. {diff_instructions} The 'description' MUST be very short (1-2 sentences maximum) and direct, without any unnecessary storytelling or long paragraphs. The question must be solvable in {language}.{avoid_str} CRITICAL: 'sample_input', 'sample_output', 'hidden_input', and 'hidden_output' MUST contain EXACTLY the raw string inputs and expected outputs. Ensure the outputs are perfectly formatted to match what the code would print. No extra conversational text. Return ONLY a valid JSON object with keys: 'title', 'description', 'difficulty', 'sample_input', 'sample_output', 'hidden_input', 'hidden_output'. Do not use markdown blocks, return just the JSON string."
    
    if client:
        try:
            response = client.models.generate_content(
                model='gemini-2.5-flash',
                contents=prompt,
            )
            text = response.text.strip()
            if text.startswith("```json"):
                text = text[7:-3].strip()
            elif text.startswith("```"):
                text = text[3:-3].strip()
            return json.loads(text)
        except Exception as e:
            print(f"GenAI Dynamic Question Error: {e}")
            pass
            
    # Mock fallback with randomization per difficulty
    import os
    
    bank_path = os.path.join(os.path.dirname(__file__), 'question_bank.json')
    try:
        with open(bank_path, 'r') as f:
            question_bank = json.load(f)
    except FileNotFoundError:
        question_bank = {'easy': [], 'medium': [], 'hard': []}
        
    diff_key = difficulty.lower()
    if diff_key not in question_bank or not question_bank[diff_key]:
        # Ultimate fallback
        mock_questions = [{"topic": "Basic Program", "si": "1", "so": "1", "hi": "2", "ho": "2"}]
    else:
        mock_questions = [q for q in question_bank[diff_key] if f"{language} - {q['topic']}" not in solved_titles]
        if not mock_questions:
            mock_questions = [{"topic": "Bonus Topic", "si": "1", "so": "1", "hi": "2", "ho": "2"}]
            
    random_choice = random.choice(mock_questions)
    
    return {
        "title": f"{language} - {random_choice['topic']}",
        "description": f"Write a {language} program that implements {random_choice['topic']}.",
        "difficulty": difficulty,
        "sample_input": random_choice['si'],
        "sample_output": random_choice['so'],
        "hidden_input": random_choice['hi'],
        "hidden_output": random_choice['ho']
    }
