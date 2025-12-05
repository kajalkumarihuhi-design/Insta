# database.py
import sqlite3
import json
from datetime import datetime

class AccountDatabase:
    def __init__(self, db_path="instagram_accounts.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Database tables create करो"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Users table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                telegram_id INTEGER UNIQUE,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                status TEXT DEFAULT 'active'
            )
        ''')
        
        # Instagram accounts table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS instagram_accounts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                telegram_id INTEGER,
                username TEXT UNIQUE,
                password TEXT,
                email TEXT,
                phone TEXT,
                full_name TEXT,
                profile_pic_path TEXT,
                account_created BOOLEAN DEFAULT 0,
                dp_uploaded BOOLEAN DEFAULT 0,
                post_uploaded BOOLEAN DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                cookies TEXT,
                session_data TEXT,
                FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
            )
        ''')
        
        # Sessions table (OTP, temporary data)
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                session_id TEXT PRIMARY KEY,
                telegram_id INTEGER,
                step TEXT,
                data TEXT,
                expires_at TIMESTAMP,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_user(self, telegram_id):
        """नया user add करो"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                "INSERT OR IGNORE INTO users (telegram_id) VALUES (?)",
                (telegram_id,)
            )
            conn.commit()
            return True
        except:
            return False
        finally:
            conn.close()
    
    def create_session(self, telegram_id, step, data=None, expires_minutes=10):
        """User session create करो"""
        import uuid
        session_id = str(uuid.uuid4())
        
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # पुराने sessions delete करो
        cursor.execute(
            "DELETE FROM sessions WHERE telegram_id = ?",
            (telegram_id,)
        )
        
        # नया session create करो
        expires_at = datetime.now().timestamp() + (expires_minutes * 60)
        
        cursor.execute(
            '''INSERT INTO sessions 
               (session_id, telegram_id, step, data, expires_at) 
               VALUES (?, ?, ?, ?, ?)''',
            (session_id, telegram_id, step, json.dumps(data) if data else None, expires_at)
        )
        
        conn.commit()
        conn.close()
        return session_id
    
    def get_session(self, telegram_id):
        """User ka session get करो"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            '''SELECT session_id, step, data FROM sessions 
               WHERE telegram_id = ? AND expires_at > ?''',
            (telegram_id, datetime.now().timestamp())
        )
        
        result = cursor.fetchone()
        conn.close()
        
        if result:
            return {
                'session_id': result[0],
                'step': result[1],
                'data': json.loads(result[2]) if result[2] else {}
            }
        return None
    
    def update_session(self, telegram_id, step=None, data=None):
        """Session update करो"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        current_session = self.get_session(telegram_id)
        if not current_session:
            return False
        
        if data is not None:
            current_data = current_session.get('data', {})
            current_data.update(data)
            data_str = json.dumps(current_data)
        else:
            data_str = current_session.get('data', '{}')
        
        cursor.execute(
            '''UPDATE sessions SET step = ?, data = ? 
               WHERE telegram_id = ?''',
            (step or current_session['step'], data_str, telegram_id)
        )
        
        conn.commit()
        conn.close()
        return True
    
    def save_account(self, telegram_id, account_data):
        """Instagram account save करो database में"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            INSERT INTO instagram_accounts 
            (telegram_id, username, password, email, phone, full_name)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            telegram_id,
            account_data.get('username'),
            account_data.get('password'),
            account_data.get('email'),
            account_data.get('phone'),
            account_data.get('full_name')
        ))
        
        account_id = cursor.lastrowid
        conn.commit()
        conn.close()
        return account_id
    
    def update_account(self, account_id, updates):
        """Account update करो"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        set_clause = []
        values = []
        
        for key, value in updates.items():
            set_clause.append(f"{key} = ?")
            values.append(value)
        
        values.append(account_id)
        
        cursor.execute(
            f"UPDATE instagram_accounts SET {', '.join(set_clause)} WHERE id = ?",
            values
        )
        
        conn.commit()
        conn.close()
    
    def get_user_accounts(self, telegram_id):
        """User के सभी accounts get करो"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            '''SELECT id, username, email, account_created, dp_uploaded, post_uploaded
               FROM instagram_accounts 
               WHERE telegram_id = ? 
               ORDER BY created_at DESC''',
            (telegram_id,)
        )
        
        accounts = cursor.fetchall()
        conn.close()
        
        return [
            {
                'id': acc[0],
                'username': acc[1],
                'email': acc[2],
                'account_created': bool(acc[3]),
                'dp_uploaded': bool(acc[4]),
                'post_uploaded': bool(acc[5])
            }
            for acc in accounts
        ]
    
    def delete_session(self, telegram_id):
        """Session delete करो"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            "DELETE FROM sessions WHERE telegram_id = ?",
            (telegram_id,)
        )
        
        conn.commit()
        conn.close()