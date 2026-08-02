import os
import sys
import django

# Add the project directory to the Python path
sys.path.insert(0, os.path.dirname(__file__))

# Set the Django settings module
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'karyathaloSummer.settings')

# Setup Django
django.setup()

# Import settings and check OPENAI_API_KEY
from django.conf import settings

openai_key = getattr(settings, 'OPENAI_API_KEY', None)
print(f"OPENAI_API_KEY is set: {bool(openai_key)}")
if openai_key:
    print(f"OPENAI_API_KEY value (first 10 chars): {openai_key[:10]}...")
else:
    print("OPENAI_API_KEY is not set or empty")
