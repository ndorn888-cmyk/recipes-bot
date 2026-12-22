import sqlite3
import json
from datetime import datetime

class Database:
    def __init__(self, db_name='recipes.db'):
        self.conn = sqlite3.connect(db_name, check_same_thread=False)
        self.cursor = self.conn.cursor()
        self.create_tables()
    
    def create_tables(self):
        """Создание таблиц в базе данных"""
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                first_name TEXT,
                last_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        self.cursor.execute('''
            CREATE TABLE IF NOT EXISTS favorite_recipes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                recipe_id TEXT,
                recipe_data TEXT,
                rating INTEGER DEFAULT 0,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users (user_id),
                UNIQUE(user_id, recipe_id)
            )
        ''')
        self.conn.commit()
    
    def add_user(self, user_id, username, first_name, last_name):
        self.cursor.execute('''
            INSERT OR IGNORE INTO users (user_id, username, first_name, last_name)
            VALUES (?, ?, ?, ?)
        ''', (user_id, username, first_name, last_name))
        self.conn.commit()
    
    def add_to_favorites(self, user_id, recipe_id, recipe_data):
        try:
            self.cursor.execute('''
                INSERT OR REPLACE INTO favorite_recipes 
                (user_id, recipe_id, recipe_data, rating)
                VALUES (?, ?, ?, COALESCE(
                    (SELECT rating FROM favorite_recipes 
                     WHERE user_id = ? AND recipe_id = ?), 0))
            ''', (user_id, recipe_id, json.dumps(recipe_data), 
                  user_id, recipe_id))
            self.conn.commit()
            return True
        except Exception as e:
            print(f"Error adding to favorites: {e}")
            return False
    
    def remove_from_favorites(self, user_id, recipe_id):
        self.cursor.execute('''
            DELETE FROM favorite_recipes 
            WHERE user_id = ? AND recipe_id = ?
        ''', (user_id, recipe_id))
        self.conn.commit()
    
    def update_rating(self, user_id, recipe_id, rating):
        self.cursor.execute('''
            UPDATE favorite_recipes 
            SET rating = ?
            WHERE user_id = ? AND recipe_id = ?
        ''', (rating, user_id, recipe_id))
        self.conn.commit()
    
    def get_favorites(self, user_id):
        self.cursor.execute('''
            SELECT recipe_data, rating 
            FROM favorite_recipes 
            WHERE user_id = ? 
            ORDER BY rating DESC, created_at DESC
        ''', (user_id,))
        results = []
        for row in self.cursor.fetchall():
            recipe_data = json.loads(row[0])
            recipe_data['user_rating'] = row[1]
            results.append(recipe_data)
        return results
    
    def is_favorite(self, user_id, recipe_id):
        self.cursor.execute('''
            SELECT 1 FROM favorite_recipes 
            WHERE user_id = ? AND recipe_id = ?
        ''', (user_id, recipe_id))
        return self.cursor.fetchone() is not None
    
    def close(self):
        self.conn.close()