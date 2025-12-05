# utils.py
import random
import string
import re
from datetime import datetime
import os

def generate_username(base="user"):
    """Random username generate करो"""
    adjectives = ["cool", "awesome", "smart", "creative", "happy", 
                  "bright", "shiny", "clever", "brave", "calm"]
    nouns = ["tiger", "eagle", "wolf", "lion", "panda", 
             "phoenix", "dragon", "unicorn", "fox", "bear"]
    
    adj = random.choice(adjectives)
    noun = random.choice(nouns)
    numbers = ''.join(random.choices(string.digits, k=4))
    
    return f"{adj}_{noun}_{numbers}"

def generate_password(length=12):
    """Strong password generate करो"""
    lower = string.ascii_lowercase
    upper = string.ascii_uppercase
    digits = string.digits
    symbols = "!@#$%^&*"
    
    # कम से कम एक-एक character from each category
    password = [
        random.choice(lower),
        random.choice(upper),
        random.choice(digits),
        random.choice(symbols)
    ]
    
    # बाकी random characters
    all_chars = lower + upper + digits + symbols
    password += random.choices(all_chars, k=length-4)
    
    # Shuffle करो
    random.shuffle(password)
    
    return ''.join(password)

def generate_full_name():
    """Random full name generate करो"""
    first_names = ["Aarav", "Vivaan", "Aditya", "Vihaan", "Arjun", 
                   "Sai", "Reyansh", "Ansh", "Dhruv", "Ishaan",
                   "Aaradhya", "Ananya", "Diya", "Sara", "Myra",
                   "Avni", "Tara", "Riya", "Ira", "Kiara"]
    
    last_names = ["Sharma", "Verma", "Patel", "Singh", "Kumar",
                  "Reddy", "Mehta", "Joshi", "Malhotra", "Chopra"]
    
    return f"{random.choice(first_names)} {random.choice(last_names)}"

def is_valid_email(email):
    """Email validate करो"""
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

def is_valid_phone(phone):
    """Phone number validate करो"""
    # Simple validation - +91 या country code के साथ
    pattern = r'^\+?[1-9]\d{1,14}$'
    return re.match(pattern, phone) is not None

def save_uploaded_photo(file_content, user_id):
    """Telegram se uploaded photo save करो"""
    if not os.path.exists("temp_files"):
        os.makedirs("temp_files")
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"temp_files/dp_{user_id}_{timestamp}.jpg"
    
    with open(filename, 'wb') as f:
        f.write(file_content)
    
    return filename

def cleanup_temp_files():
    """Purane temporary files delete करो"""
    import glob
    import time
    
    if os.path.exists("temp_files"):
        for file in glob.glob("temp_files/*"):
            # 1 घंटे से ज्यादा पुरानी files delete करो
            if os.path.getmtime(file) < (time.time() - 3600):
                os.remove(file)

def format_time(seconds):
    """Seconds ko readable format में convert करो"""
    if seconds < 60:
        return f"{seconds} seconds"
    elif seconds < 3600:
        return f"{seconds//60} minutes"
    else:
        return f"{seconds//3600} hours"