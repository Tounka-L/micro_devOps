import os
import re

def replace_in_file(path):
    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    orig_content = content

    if path.endswith('.py'):
        content = re.sub(r"'loan':\s*loan", "'pret': loan", content)
        content = re.sub(r"'loan':\s*payment\.loan", "'pret': payment.loan", content)
    elif path.endswith('.html'):
        content = re.sub(r'\{\%\s*for\s+loan\s+in', '{% for pret in', content)
        content = re.sub(r'(?<!\.)\bloan\.', 'pret.', content)
        content = re.sub(r'(?<!\.)\bloan\b(?!\s*:|_)', 'pret', content)

    if content != orig_content:
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f'Updated {path}')

files = [
    'loans/views.py',
    'payments/views.py',
    'templates/dashboard/dashboard.html',
    'templates/clients/client_detail.html',
    'templates/loans/loan_list.html',
    'templates/loans/loan_form.html',
    'templates/loans/loan_detail.html',
    'templates/loans/loan_confirm_delete.html',
    'templates/payments/payment_detail.html',
    'templates/payments/loan_payments.html',
    'templates/payments/payment_receipt.html',
    'templates/payments/payment_confirm_delete.html',
]

for f in files:
    if os.path.exists(f):
        replace_in_file(f)
    else:
        print(f'Not found: {f}')
