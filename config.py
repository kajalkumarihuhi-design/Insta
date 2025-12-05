# config.py
import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Bot Token (BotFather से लेना)
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "7760948822:AAEDx9gOTV86Dsy_yVYh8BR-BZvF9mfqG_o")

# Instagram Credentials (अगर किसी मास्टर account से manage करना है)
INSTAGRAM_USERNAME = os.getenv("INSTAGRAM_USERNAME", "")
INSTAGRAM_PASSWORD = os.getenv("INSTAGRAM_PASSWORD", "")

# Database path
DATABASE_PATH = "instagram_accounts.db"

# Logging
LOG_FILE = "bot_logs.log"

# Temporary files
TEMP_DIR = "temp_files"

# Bot Admin (तेरा Telegram ID)
ADMIN_ID = 5879359815  # अपना ID डालना यहाँ

# API Keys (अगर SMS/Email services use करने हैं)
# SMS_API_KEY = "your_sms_api_key"
# EMAIL_API_KEY = "your_email_api_key"

# Bot Messages
BOT_MESSAGES = {
    "welcome": "🤖 *Welcome to Instagram World!* 🤖\n\n"
               "मैं तेरा Instagram Assistant हूँ!\n"
               "मैं तेरे लिए Instagram accounts बना सकता हूँ।\n\n"
               "नीचे दिए गए buttons से command चुनो:",
    
    "account_created": "✅ *Account Successfully Created!*\n\n"
                      "ये है तेरा account details:\n"
                      "Username: `{username}`\n"
                      "Password: `{password}`\n"
                      "Email: `{email}`\n\n"
                      "⚠️ इसे safe रखना!",
    
    "ask_email_phone": "📧 *Email or Phone Number दो:*\n\n"
                      "मुझे तेरा Email या Phone Number चाहिए\n"
                      "(जिससे account बनेगा और verification होगा)\n\n"
                      "Format:\n"
                      "Email: example@gmail.com\n"
                      "Phone: +919876543210",
    
    "ask_otp": "🔐 *Verification Code चाहिए!*\n\n"
               "Instagram ने तेरे {method} पर code भेजा है\n"
               "वो 6-digit code यहाँ भेजो:",
    
    "ask_dp": "📸 *Profile Picture चाहिए!*\n\n"
              "अब मुझे एक profile picture चाहिए\n"
              "कोई भी photo Telegram पर upload करो\n"
              "(JPEG/PNG format में)",
    
    "dp_uploaded": "✅ *Profile Picture Uploaded!*\n\n"
                   "तेरी DP Instagram पर upload हो गई!\n"
                   "अब वही photo post भी कर रहा हूँ...",
    
    "post_uploaded": "✅ *Post Uploaded Successfully!*\n\n"
                     "तेरा पहला post भी live हो गया!\n\n"
                     "🎉 *Congratulations!* 🎉\n"
                     "तेरा Instagram account पूरा तैयार है!"
}