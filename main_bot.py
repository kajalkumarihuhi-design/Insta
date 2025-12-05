# main_bot.py - MAIN TELEGRAM BOT
import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
import asyncio
import threading
import os
import time
from datetime import datetime

# Import our modules
from config import TELEGRAM_BOT_TOKEN, BOT_MESSAGES, ADMIN_ID
from database import AccountDatabase
from instagram_manager import InstagramAccountCreator
from utils import (
    generate_username, generate_password, generate_full_name,
    is_valid_email, is_valid_phone, save_uploaded_photo,
    cleanup_temp_files
)

# Setup logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('bot_logs.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize database
db = AccountDatabase()

# Instagram manager instances (per user)
instagram_sessions = {}

class InstagramBot:
    def __init__(self):
        self.application = None
    
    async def start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Bot start command"""
        user = update.effective_user
        user_id = user.id
        
        logger.info(f"User {user_id} ({user.first_name}) started the bot")
        
        # Add user to database
        db.add_user(user_id)
        
        # Welcome message with inline buttons
        keyboard = [
            [
                InlineKeyboardButton("📱 Create Account", callback_data="create_account"),
                InlineKeyboardButton("📊 My Accounts", callback_data="my_accounts")
            ],
            [
                InlineKeyboardButton("ℹ️ Help", callback_data="help"),
                InlineKeyboardButton("⚙️ Settings", callback_data="settings")
            ]
        ]
        
        reply_markup = InlineKeyboardMarkup(keyboard)
        
        await update.message.reply_text(
            BOT_MESSAGES["welcome"],
            reply_markup=reply_markup,
            parse_mode="Markdown"
        )
    
    async def button_handler(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Inline button handler"""
        query = update.callback_query
        await query.answer()
        
        user_id = query.from_user.id
        data = query.data
        
        logger.info(f"Button pressed: {data} by user {user_id}")
        
        if data == "create_account":
            # Start account creation process
            db.create_session(user_id, "ask_email_phone")
            
            await query.edit_message_text(
                BOT_MESSAGES["ask_email_phone"],
                parse_mode="Markdown"
            )
            
        elif data == "my_accounts":
            # Show user's accounts
            accounts = db.get_user_accounts(user_id)
            
            if not accounts:
                await query.edit_message_text(
                    "📭 *No Accounts Found*\n\n"
                    "You haven't created any Instagram accounts yet.\n"
                    "Click 'Create Account' to get started!",
                    parse_mode="Markdown"
                )
                return
            
            accounts_text = "📊 *Your Instagram Accounts:*\n\n"
            for acc in accounts:
                status_icons = ""
                if acc['account_created']:
                    status_icons += "✅ "
                if acc['dp_uploaded']:
                    status_icons += "📸 "
                if acc['post_uploaded']:
                    status_icons += "🖼 "
                
                accounts_text += f"• `{acc['username']}` {status_icons}\n"
                accounts_text += f"  Email: `{acc['email']}`\n\n"
            
            await query.edit_message_text(
                accounts_text,
                parse_mode="Markdown"
            )
            
        elif data == "help":
            await query.edit_message_text(
                "🤖 *Instagram Bot Help*\n\n"
                "*Available Commands:*\n"
                "/start - Start the bot\n"
                "/create - Create new account\n"
                "/accounts - View your accounts\n"
                "/help - Show this help\n\n"
                "*How to create account:*\n"
                "1. Click 'Create Account'\n"
                "2. Provide email or phone\n"
                "3. Enter OTP sent by Instagram\n"
                "4. Bot will create account\n"
                "5. Upload profile picture\n"
                "6. First post uploaded\n\n"
                "⚠️ *Note:* Instagram may require additional verification.",
                parse_mode="Markdown"
            )
            
        elif data == "settings":
            await query.edit_message_text(
                "⚙️ *Bot Settings*\n\n"
                "*Current Settings:*\n"
                "• Auto-generate usernames: ✅ Enabled\n"
                "• Auto-generate passwords: ✅ Enabled\n"
                "• Auto-upload profile pic: ✅ Enabled\n"
                "• Auto-create first post: ✅ Enabled\n\n"
                "Settings cannot be changed currently.",
                parse_mode="Markdown"
            )
    
    async def handle_message(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle text messages"""
        user_id = update.effective_user.id
        message_text = update.message.text
        
        logger.info(f"Message from {user_id}: {message_text}")
        
        # Get current session
        session = db.get_session(user_id)
        
        if not session:
            await update.message.reply_text(
                "Please use the buttons or /start to begin!",
                parse_mode="Markdown"
            )
            return
        
        current_step = session.get('step')
        session_data = session.get('data', {})
        
        if current_step == "ask_email_phone":
            # Validate email/phone
            if "@" in message_text:
                if not is_valid_email(message_text):
                    await update.message.reply_text(
                        "❌ Invalid email format!\n"
                        "Please provide a valid email address.",
                        parse_mode="Markdown"
                    )
                    return
                contact_type = "email"
            else:
                if not is_valid_phone(message_text):
                    await update.message.reply_text(
                        "❌ Invalid phone number!\n"
                        "Please provide valid phone with country code.\n"
                        "Example: +919876543210",
                        parse_mode="Markdown"
                    )
                    return
                contact_type = "phone"
            
            # Save contact info
            session_data['contact'] = message_text
            session_data['contact_type'] = contact_type
            
            # Update session
            db.update_session(user_id, "ask_otp", session_data)
            
            # Start Instagram creation in background
            await update.message.reply_text(
                f"✅ Got it! Starting account creation...\n\n"
                f"Please wait while I set things up...",
                parse_mode="Markdown"
            )
            
            # Run in background thread
            threading.Thread(
                target=self.create_account_background,
                args=(user_id, update, context, message_text)
            ).start()
            
        elif current_step == "ask_otp":
            # Handle OTP input
            otp_code = message_text.strip()
            
            if len(otp_code) != 6 or not otp_code.isdigit():
                await update.message.reply_text(
                    "❌ Invalid OTP!\n"
                    "Please enter the 6-digit code sent by Instagram.",
                    parse_mode="Markdown"
                )
                return
            
            # Save OTP and continue
            session_data['otp'] = otp_code
            
            # Update user
            await update.message.reply_text(
                "✅ OTP received! Verifying and completing account creation...",
                parse_mode="Markdown"
            )
            
            # Continue account creation with OTP
            threading.Thread(
                target=self.complete_account_creation,
                args=(user_id, update, context, otp_code)
            ).start()
    
    def create_account_background(self, user_id, update, context, contact_info):
        """Background में account creation start करो"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            async def run():
                # Send initial message
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="🔄 *Starting Instagram Account Creation...*\n\n"
                         "Step 1: Setting up browser...",
                    parse_mode="Markdown"
                )
                
                # Initialize Instagram creator
                insta_creator = InstagramAccountCreator(headless=True)
                
                if not insta_creator.start_browser():
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text="❌ *Failed to start browser!*\n"
                             "Please try again later.",
                        parse_mode="Markdown"
                    )
                    return
                
                # Store creator in sessions
                instagram_sessions[user_id] = insta_creator
                
                # Generate full name
                full_name = generate_full_name()
                
                # Start account creation (without OTP first)
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="🔄 *Creating account...*\n\n"
                         "Step 2: Filling details...",
                    parse_mode="Markdown"
                )
                
                result = insta_creator.create_account(
                    email_or_phone=contact_info,
                    full_name=full_name
                )
                
                if not result:
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text="❌ *Account creation failed!*\n"
                             "Instagram may have blocked the request.",
                        parse_mode="Markdown"
                    )
                    return
                
                if result.get("status") == "otp_required":
                    # Save temporary data
                    session = db.get_session(user_id)
                    if session:
                        data = session.get('data', {})
                        data.update({
                            'temp_account_data': result,
                            'full_name': full_name
                        })
                        db.update_session(user_id, "ask_otp", data)
                    
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text=BOT_MESSAGES["ask_otp"].format(
                            method="email" if "@" in contact_info else "phone"
                        ),
                        parse_mode="Markdown"
                    )
                else:
                    # Account created without OTP
                    await self.finalize_account(
                        user_id, update, context, result, insta_creator
                    )
            
            loop.run_until_complete(run())
            loop.close()
            
        except Exception as e:
            logger.error(f"Error in background creation: {str(e)}")
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                async def send_error():
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text=f"❌ *Error occurred!*\n\n{str(e)[:200]}",
                        parse_mode="Markdown"
                    )
                
                loop.run_until_complete(send_error())
                loop.close()
            except:
                pass
    
    def complete_account_creation(self, user_id, update, context, otp_code):
        """OTP के साथ account creation complete करो"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            async def run():
                # Get session data
                session = db.get_session(user_id)
                if not session:
                    return
                
                data = session.get('data', {})
                temp_data = data.get('temp_account_data', {})
                contact_info = data.get('contact')
                full_name = data.get('full_name')
                
                # Get Instagram creator
                insta_creator = instagram_sessions.get(user_id)
                if not insta_creator:
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text="❌ *Session expired!*\n"
                             "Please start over with /start",
                        parse_mode="Markdown"
                    )
                    return
                
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="🔄 *Verifying OTP and completing account...*",
                    parse_mode="Markdown"
                )
                
                # Restart browser if needed
                if not insta_creator.driver:
                    insta_creator.start_browser()
                
                # Complete account creation with OTP
                result = insta_creator.create_account(
                    email_or_phone=contact_info,
                    full_name=full_name,
                    otp_code=otp_code
                )
                
                if result and result.get("status") == "success":
                    await self.finalize_account(
                        user_id, update, context, result, insta_creator
                    )
                else:
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text="❌ *Account creation failed!*\n"
                             "OTP may be incorrect or expired.",
                        parse_mode="Markdown"
                    )
            
            loop.run_until_complete(run())
            loop.close()
            
        except Exception as e:
            logger.error(f"Error completing account: {str(e)}")
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                async def send_error():
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text=f"❌ *Error completing account!*\n\n{str(e)[:200]}",
                        parse_mode="Markdown"
                    )
                
                loop.run_until_complete(send_error())
                loop.close()
            except:
                pass
    
    async def finalize_account(self, user_id, update, context, account_data, insta_creator):
        """Account creation complete करो और details भेजो"""
        try:
            # Save account to database
            account_id = db.save_account(user_id, {
                'username': account_data['username'],
                'password': account_data['password'],
                'email': account_data.get('email'),
                'phone': account_data.get('phone'),
                'full_name': account_data.get('full_name', 'User')
            })
            
            # Mark as created
            db.update_account(account_id, {'account_created': 1})
            
            # Send account details to user
            details_text = (
                f"✅ *Instagram Account Created Successfully!*\n\n"
                f"📋 *Account Details:*\n"
                f"• Username: `{account_data['username']}`\n"
                f"• Password: `{account_data['password']}`\n"
            )
            
            if account_data.get('email'):
                details_text += f"• Email: `{account_data['email']}`\n"
            if account_data.get('phone'):
                details_text += f"• Phone: `{account_data['phone']}`\n"
            
            details_text += f"• Full Name: `{account_data.get('full_name', 'User')}`\n\n"
            details_text += "⚠️ *Save these credentials securely!*\n\n"
            details_text += "Now, send me a profile picture (photo) to upload:"
            
            # Update session for DP upload
            db.update_session(user_id, "ask_dp", {
                'account_id': account_id,
                'username': account_data['username']
            })
            
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=details_text,
                parse_mode="Markdown"
            )
            
            # Also send to admin (you)
            if user_id != ADMIN_ID:
                admin_text = (
                    f"📱 *New Account Created*\n\n"
                    f"User: {update.effective_user.first_name} (ID: {user_id})\n"
                    f"Username: `{account_data['username']}`\n"
                    f"Password: `{account_data['password']}`\n"
                    f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
                )
                
                try:
                    await context.bot.send_message(
                        chat_id=ADMIN_ID,
                        text=admin_text,
                        parse_mode="Markdown"
                    )
                except:
                    pass
                
        except Exception as e:
            logger.error(f"Error finalizing account: {str(e)}")
            await context.bot.send_message(
                chat_id=update.effective_chat.id,
                text=f"❌ *Error saving account details!*\n\n{str(e)[:200]}",
                parse_mode="Markdown"
            )
    
    async def handle_photo(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Handle photo uploads for DP"""
        user_id = update.effective_user.id
        
        # Get current session
        session = db.get_session(user_id)
        if not session or session.get('step') != 'ask_dp':
            await update.message.reply_text(
                "Please start account creation first using /create",
                parse_mode="Markdown"
            )
            return
        
        session_data = session.get('data', {})
        account_id = session_data.get('account_id')
        username = session_data.get('username')
        
        if not account_id:
            await update.message.reply_text(
                "❌ Session error! Please start over with /start",
                parse_mode="Markdown"
            )
            return
        
        await update.message.reply_text(
            "📸 *Photo received! Downloading and uploading...*",
            parse_mode="Markdown"
        )
        
        # Download photo
        photo_file = await update.message.photo[-1].get_file()
        photo_bytes = await photo_file.download_as_bytearray()
        
        # Save photo temporarily
        photo_path = save_uploaded_photo(photo_bytes, user_id)
        
        # Get Instagram creator
        insta_creator = instagram_sessions.get(user_id)
        
        if not insta_creator:
            await update.message.reply_text(
                "❌ Instagram session expired! Please restart.",
                parse_mode="Markdown"
            )
            return
        
        # Upload DP in background
        threading.Thread(
            target=self.upload_dp_background,
            args=(user_id, update, context, account_id, photo_path, insta_creator)
        ).start()
    
    def upload_dp_background(self, user_id, update, context, account_id, photo_path, insta_creator):
        """Background में DP upload करो"""
        try:
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            
            async def run():
                await context.bot.send_message(
                    chat_id=update.effective_chat.id,
                    text="🔄 *Uploading Profile Picture to Instagram...*",
                    parse_mode="Markdown"
                )
                
                # Upload profile picture
                success = insta_creator.upload_profile_pic(photo_path)
                
                if success:
                    # Update database
                    db.update_account(account_id, {
                        'dp_uploaded': 1,
                        'profile_pic_path': photo_path
                    })
                    
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text=BOT_MESSAGES["dp_uploaded"],
                        parse_mode="Markdown"
                    )
                    
                    # Now create post with same photo
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text="🔄 *Creating first post with your picture...*",
                        parse_mode="Markdown"
                    )
                    
                    # Create post
                    post_success = insta_creator.create_post(
                        photo_path,
                        caption="My first post! 😊"
                    )
                    
                    if post_success:
                        db.update_account(account_id, {'post_uploaded': 1})
                        
                        await context.bot.send_message(
                            chat_id=update.effective_chat.id,
                            text=BOT_MESSAGES["post_uploaded"],
                            parse_mode="Markdown"
                        )
                        
                        # Send completion message
                        keyboard = [[
                            InlineKeyboardButton("🎉 Done!", callback_data="done"),
                            InlineKeyboardButton("🔄 Create Another", callback_data="create_account")
                        ]]
                        
                        reply_markup = InlineKeyboardMarkup(keyboard)
                        
                        await context.bot.send_message(
                            chat_id=update.effective_chat.id,
                            text="✨ *Account Setup Complete!* ✨\n\n"
                                 "Your Instagram account is now fully set up with:\n"
                                 "✅ Account created\n"
                                 "✅ Profile picture uploaded\n"
                                 "✅ First post published\n\n"
                                 "You can now login and start using your account!",
                            reply_markup=reply_markup,
                            parse_mode="Markdown"
                        )
                        
                        # Cleanup
                        try:
                            if photo_path and os.path.exists(photo_path):
                                os.remove(photo_path)
                        except:
                            pass
                        
                        # Close Instagram session
                        if user_id in instagram_sessions:
                            instagram_sessions[user_id].close()
                            del instagram_sessions[user_id]
                        
                        # Clear session
                        db.delete_session(user_id)
                        
                    else:
                        await context.bot.send_message(
                            chat_id=update.effective_chat.id,
                            text="❌ *Failed to create post!*\n"
                                 "But profile picture was uploaded successfully.",
                            parse_mode="Markdown"
                        )
                else:
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text="❌ *Failed to upload profile picture!*\n"
                             "Please try again or skip to post.",
                        parse_mode="Markdown"
                    )
            
            loop.run_until_complete(run())
            loop.close()
            
        except Exception as e:
            logger.error(f"Error uploading DP: {str(e)}")
            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                
                async def send_error():
                    await context.bot.send_message(
                        chat_id=update.effective_chat.id,
                        text=f"❌ *Upload error!*\n\n{str(e)[:200]}",
                        parse_mode="Markdown"
                    )
                
                loop.run_until_complete(send_error())
                loop.close()
            except:
                pass
    
    async def accounts_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Show user's accounts"""
        user_id = update.effective_user.id
        accounts = db.get_user_accounts(user_id)
        
        if not accounts:
            await update.message.reply_text(
                "📭 *No Accounts Found*\n\n"
                "You haven't created any Instagram accounts yet.\n"
                "Use /create to get started!",
                parse_mode="Markdown"
            )
            return
        
        accounts_text = "📊 *Your Instagram Accounts:*\n\n"
        
        for i, acc in enumerate(accounts, 1):
            status = []
            if acc['account_created']:
                status.append("✅ Account")
            if acc['dp_uploaded']:
                status.append("📸 DP")
            if acc['post_uploaded']:
                status.append("🖼 Post")
            
            status_str = " | ".join(status) if status else "❌ Not Started"
            
            accounts_text += f"*{i}. {acc['username']}*\n"
            accounts_text += f"   Email: `{acc['email']}`\n"
            accounts_text += f"   Status: {status_str}\n\n"
        
        await update.message.reply_text(
            accounts_text,
            parse_mode="Markdown"
        )
    
    async def help_command(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Help command"""
        help_text = (
            "🤖 *Instagram Account Creator Bot*\n\n"
            "*How It Works:*\n"
            "1. Start with /start\n"
            "2. Click 'Create Account'\n"
            "3. Provide email/phone\n"
            "4. Enter OTP from Instagram\n"
            "5. Bot creates account\n"
            "6. Upload profile picture\n"
            "7. First post created\n\n"
            "*Commands:*\n"
            "/start - Start the bot\n"
            "/create - Create new account\n"
            "/accounts - View your accounts\n"
            "/help - Show this help\n\n"
            "*Important:*\n"
            "• Save your credentials securely\n"
            "• Instagram may require extra verification\n"
            "• Use responsibly\n\n"
            "*Support:* Contact admin for issues"
        )
        
        await update.message.reply_text(
            help_text,
            parse_mode="Markdown"
        )
    
    async def cleanup(self):
        """Cleanup resources"""
        logger.info("Cleaning up resources...")
        cleanup_temp_files()
        
        # Close all Instagram sessions
        for user_id, session in list(instagram_sessions.items()):
            try:
                session.close()
            except:
                pass
        
        instagram_sessions.clear()
    
    def run(self):
        """Run the bot"""
        try:
            # Create application
            self.application = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
            
            # Add handlers
            self.application.add_handler(CommandHandler("start", self.start))
            self.application.add_handler(CommandHandler("accounts", self.accounts_command))
            self.application.add_handler(CommandHandler("help", self.help_command))
            self.application.add_handler(CommandHandler("create", self.start))
            
            self.application.add_handler(CallbackQueryHandler(self.button_handler))
            self.application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, self.handle_message))
            self.application.add_handler(MessageHandler(filters.PHOTO, self.handle_photo))
            
            # Add cleanup on shutdown
            import atexit
            atexit.register(lambda: asyncio.run(self.cleanup()))
            
            # Start bot
            logger.info("🤖 Instagram Bot is starting...")
            print("=" * 50)
            print("Instagram Account Creator Bot")
            print(f"Admin ID: {ADMIN_ID}")
            print("=" * 50)
            print("Bot is running... Press Ctrl+C to stop")
            
            self.application.run_polling(allowed_updates=Update.ALL_UPDATES)
            
        except Exception as e:
            logger.error(f"Bot error: {str(e)}")
            print(f"Error: {str(e)}")
        finally:
            self.cleanup()

# Run the bot
if __name__ == "__main__":
    # Create temp directory
    if not os.path.exists("temp_files"):
        os.makedirs("temp_files")
    
    # Create logs directory
    if not os.path.exists("logs"):
        os.makedirs("logs")
    
    # Replace with your actual Telegram ID
    print("⚠️  IMPORTANT: Update ADMIN_ID in config.py with your Telegram ID!")
    
    bot = InstagramBot()
    bot.run()