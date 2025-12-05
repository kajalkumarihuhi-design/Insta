# instagram_manager.py
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.action_chains import ActionChains
import time
import random
import os
import json
import logging
from urllib.parse import quote

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class InstagramAccountCreator:
    def __init__(self, headless=False):
        """Instagram automation setup"""
        self.headless = headless
        self.driver = None
        self.wait = None
        self.current_account = None
        self.session_cookies = None
        
        # Browser options
        self.options = uc.ChromeOptions()
        
        if headless:
            self.options.add_argument("--headless=new")
        
        # Anti-detection settings
        self.options.add_argument("--disable-blink-features=AutomationControlled")
        self.options.add_argument("--disable-dev-shm-usage")
        self.options.add_argument("--no-sandbox")
        self.options.add_argument("--disable-gpu")
        self.options.add_argument("--disable-extensions")
        self.options.add_experimental_option("excludeSwitches", ["enable-automation"])
        self.options.add_experimental_option('useAutomationExtension', False)
        
        # Random user agent
        user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        ]
        self.options.add_argument(f'user-agent={random.choice(user_agents)}')
        
        # Window size
        self.options.add_argument("--window-size=1920,1080")
        
        # Disable notifications
        self.options.add_argument("--disable-notifications")
        
        logger.info("Instagram Creator initialized")
    
    def start_browser(self):
        """Browser start करो"""
        try:
            logger.info("Starting browser...")
            self.driver = uc.Chrome(options=self.options)
            self.wait = WebDriverWait(self.driver, 30)
            self.actions = ActionChains(self.driver)
            
            # Stealth mode
            self.driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            
            logger.info("Browser started successfully")
            return True
        except Exception as e:
            logger.error(f"Failed to start browser: {str(e)}")
            return False
    
    def human_delay(self, min_sec=1, max_sec=3):
        """Human-like delay"""
        delay = random.uniform(min_sec, max_sec)
        time.sleep(delay)
    
    def type_human(self, element, text):
        """Human-like typing"""
        for char in text:
            element.send_keys(char)
            time.sleep(random.uniform(0.05, 0.2))
    
    def click_human(self, element):
        """Human-like click"""
        # Move to element
        self.actions.move_to_element(element).perform()
        self.human_delay(0.1, 0.3)
        
        # Click
        element.click()
    
    def create_account(self, email_or_phone, full_name, otp_code=None):
        """Instagram account create करो"""
        try:
            if not self.driver:
                self.start_browser()
            
            logger.info(f"Creating account for: {email_or_phone}")
            
            # Step 1: Signup page
            self.driver.get("https://www.instagram.com/accounts/emailsignup/")
            self.human_delay(3, 5)
            
            # Check if already logged in
            try:
                if "accounts/emailsignup" not in self.driver.current_url:
                    logger.warning("Already logged in or redirected")
                    self.driver.get("https://www.instagram.com/accounts/logout/")
                    self.human_delay(2, 3)
                    self.driver.get("https://www.instagram.com/accounts/emailsignup/")
                    self.human_delay(3, 5)
            except:
                pass
            
            # Step 2: Enter email/phone
            logger.info("Entering email/phone...")
            email_field = self.wait.until(
                EC.presence_of_element_located((By.NAME, "emailOrPhone"))
            )
            self.click_human(email_field)
            self.type_human(email_field, email_or_phone)
            
            # Step 3: Generate and enter full name
            self.human_delay()
            fullname_field = self.driver.find_element(By.NAME, "fullName")
            self.click_human(fullname_field)
            self.type_human(fullname_field, full_name)
            
            # Step 4: Generate username
            from utils import generate_username, generate_password
            
            username = generate_username()
            self.human_delay()
            username_field = self.driver.find_element(By.NAME, "username")
            self.click_human(username_field)
            self.type_human(username_field, username)
            
            # Step 5: Generate password
            password = generate_password()
            self.human_delay()
            password_field = self.driver.find_element(By.NAME, "password")
            self.click_human(password_field)
            self.type_human(password_field, password)
            
            # Step 6: Click signup
            logger.info("Clicking sign up button...")
            signup_btn = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[text()='Sign up']"))
            )
            self.click_human(signup_btn)
            
            # Wait for next page
            self.human_delay(4, 6)
            
            # Step 7: Check for birthday page
            if "birthday" in self.driver.page_source.lower():
                logger.info("Selecting birthday...")
                self.select_birthday()
            
            # Step 8: Check for OTP page
            if otp_code:
                logger.info(f"Entering OTP: {otp_code}")
                success = self.enter_otp(otp_code)
                if not success:
                    return None
            else:
                # OTP page wait करो
                logger.info("Waiting for OTP page...")
                self.human_delay(5, 7)
                
                # Screenshot save करो
                self.driver.save_screenshot("otp_page.png")
                
                # Return data for OTP input
                return {
                    "status": "otp_required",
                    "username": username,
                    "password": password,
                    "email": email_or_phone if "@" in email_or_phone else None,
                    "phone": email_or_phone if "@" not in email_or_phone else None,
                    "full_name": full_name,
                    "driver_session": self.get_session_data()
                }
            
            # Step 9: Check if account created
            self.human_delay(5, 7)
            
            if "confirm" not in self.driver.current_url and "signup" not in self.driver.current_url:
                logger.info("Account created successfully!")
                
                # Save cookies
                self.save_cookies()
                
                return {
                    "status": "success",
                    "username": username,
                    "password": password,
                    "email": email_or_phone if "@" in email_or_phone else None,
                    "phone": email_or_phone if "@" not in email_or_phone else None,
                    "full_name": full_name,
                    "cookies": self.get_cookies()
                }
            else:
                logger.warning("Account creation may have failed")
                return None
            
        except Exception as e:
            logger.error(f"Error creating account: {str(e)}")
            # Screenshot for debugging
            try:
                self.driver.save_screenshot(f"error_{int(time.time())}.png")
            except:
                pass
            return None
    
    def select_birthday(self):
        """Birthday select करो"""
        try:
            # Month select
            month_select = self.wait.until(
                EC.presence_of_element_located((By.XPATH, "//select[@title='Month:']"))
            )
            month_select.click()
            self.human_delay(0.5, 1)
            
            # Select January
            jan_option = self.driver.find_element(By.XPATH, "//option[@value='1']")
            jan_option.click()
            self.human_delay()
            
            # Day select
            day_select = self.driver.find_element(By.XPATH, "//select[@title='Day:']")
            day_select.click()
            self.human_delay(0.5, 1)
            
            # Select day 10
            day_option = self.driver.find_element(By.XPATH, "//option[@value='10']")
            day_option.click()
            self.human_delay()
            
            # Year select
            year_select = self.driver.find_element(By.XPATH, "//select[@title='Year:']")
            year_select.click()
            self.human_delay(0.5, 1)
            
            # Select year 1995
            year_option = self.driver.find_element(By.XPATH, "//option[@value='1995']")
            year_option.click()
            self.human_delay()
            
            # Next button
            next_btn = self.driver.find_element(By.XPATH, "//button[text()='Next']")
            self.click_human(next_btn)
            
            self.human_delay(2, 3)
            return True
            
        except Exception as e:
            logger.error(f"Error selecting birthday: {str(e)}")
            return False
    
    def enter_otp(self, otp_code):
        """OTP enter करो"""
        try:
            # Find OTP input field
            otp_input = self.wait.until(
                EC.presence_of_element_located((By.NAME, "email_confirmation_code"))
            )
            self.click_human(otp_input)
            self.type_human(otp_input, otp_code)
            
            # Submit button
            self.human_delay(1, 2)
            
            # Try to find confirm button
            confirm_buttons = self.driver.find_elements(By.XPATH, "//button[contains(text(), 'Confirm')]")
            if confirm_buttons:
                self.click_human(confirm_buttons[0])
            else:
                # Press Enter
                otp_input.send_keys(Keys.RETURN)
            
            self.human_delay(5, 7)
            return True
            
        except Exception as e:
            logger.error(f"Error entering OTP: {str(e)}")
            return False
    
    def upload_profile_pic(self, image_path):
        """Profile picture upload करो"""
        try:
            if not self.driver:
                return False
            
            logger.info(f"Uploading profile picture: {image_path}")
            
            # Go to profile page
            self.driver.get("https://www.instagram.com/accounts/edit/")
            self.human_delay(3, 5)
            
            # Click change photo button
            try:
                change_btn = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//span[text()='Change Profile Photo']"))
                )
                self.click_human(change_btn)
            except:
                # Try alternative selector
                change_btn = self.driver.find_element(By.XPATH, "//button[contains(text(), 'Change Photo')]")
                self.click_human(change_btn)
            
            self.human_delay(1, 2)
            
            # Find file input
            file_input = self.driver.find_element(By.XPATH, "//input[@type='file']")
            file_input.send_keys(os.path.abspath(image_path))
            
            logger.info("Profile picture uploaded, waiting for processing...")
            self.human_delay(5, 7)
            
            # Check if save button appears
            save_buttons = self.driver.find_elements(By.XPATH, "//button[text()='Save']")
            if save_buttons:
                self.click_human(save_buttons[0])
                self.human_delay(2, 3)
            
            logger.info("Profile picture updated successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error uploading profile picture: {str(e)}")
            return False
    
    def create_post(self, image_path, caption=""):
        """Instagram post create करो"""
        try:
            if not self.driver:
                return False
            
            logger.info(f"Creating post with image: {image_path}")
            
            # Go to Instagram home
            self.driver.get("https://www.instagram.com/")
            self.human_delay(3, 5)
            
            # Find create button
            try:
                create_btn = self.wait.until(
                    EC.element_to_be_clickable((By.XPATH, "//div[text()='Create']"))
                )
                self.click_human(create_btn)
            except:
                # Alternative: Direct post URL
                self.driver.get("https://www.instagram.com/create/select/")
                self.human_delay(3, 5)
            
            self.human_delay(1, 2)
            
            # Upload image
            file_input = self.driver.find_element(By.XPATH, "//input[@type='file']")
            file_input.send_keys(os.path.abspath(image_path))
            
            logger.info("Image uploaded, waiting...")
            self.human_delay(5, 7)
            
            # Click next
            next_btn = self.wait.until(
                EC.element_to_be_clickable((By.XPATH, "//button[text()='Next']"))
            )
            self.click_human(next_btn)
            self.human_delay(2, 3)
            
            # Add caption if provided
            if caption:
                try:
                    caption_field = self.wait.until(
                        EC.presence_of_element_located((By.XPATH, "//div[@aria-label='Write a caption...']"))
                    )
                    self.click_human(caption_field)
                    self.type_human(caption_field, caption)
                except:
                    logger.warning("Could not add caption")
            
            # Click next again
            next_btn2 = self.driver.find_element(By.XPATH, "//button[text()='Next']")
            self.click_human(next_btn2)
            self.human_delay(2, 3)
            
            # Share post
            share_btn = self.driver.find_element(By.XPATH, "//button[text()='Share']")
            self.click_human(share_btn)
            
            logger.info("Post shared successfully")
            self.human_delay(5, 7)
            
            return True
            
        except Exception as e:
            logger.error(f"Error creating post: {str(e)}")
            return False
    
    def save_cookies(self):
        """Cookies save करो"""
        if self.driver:
            self.session_cookies = self.driver.get_cookies()
    
    def get_cookies(self):
        """Cookies get करो"""
        return self.session_cookies
    
    def get_session_data(self):
        """Current session data save करो"""
        if self.driver:
            return {
                "current_url": self.driver.current_url,
                "page_source_length": len(self.driver.page_source),
                "window_handles": len(self.driver.window_handles)
            }
        return None
    
    def load_session(self, session_data):
        """Session restore करो"""
        # This is complex - would need to save/restore cookies properly
        pass
    
    def close(self):
        """Browser close करो"""
        try:
            if self.driver:
                self.driver.quit()
                logger.info("Browser closed")
        except:
            pass