import re
code = '''num = input("Enter a number:")
if int(num)%2==0:
    print("Even")'''
print('BEFORE:')
print(code)
print('AFTER:')
code = re.sub(r'input\s*\([^)]*\)', 'input()', code)
print(code)
