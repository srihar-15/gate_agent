import sqlite3
import json
import os
from datetime import date

DB_NAME = "study_agent.db"
SYLLABUS_FILE = "syllabus.json"
MEMORY_FILE = "memory.json"

def get_db_connection():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db_connection()
    c = conn.cursor()
    
    # 1. Topics Table (Syllabus)
    c.execute('''
        CREATE TABLE IF NOT EXISTS topics (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            weight INTEGER,
            frequency TEXT
        )
    ''')
    
    # 2. Memory Table (State)
    c.execute('''
        CREATE TABLE IF NOT EXISTS study_state (
            topic_id TEXT PRIMARY KEY,
            confidence INTEGER DEFAULT 0,
            last_studied TEXT,
            FOREIGN KEY(topic_id) REFERENCES topics(id)
        )
    ''')
    
    # 3. Logs Table
    c.execute('''
        CREATE TABLE IF NOT EXISTS logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT,
            topic_primary TEXT,
            topic_revision TEXT,
            topic_problem TEXT,
            status TEXT,
            evaluation TEXT
        )
    ''')
    
    conn.commit()
    conn.close()
    print("Database initialized.")

def migrate_from_json():
    conn = get_db_connection()
    c = conn.cursor()
    
    # Import Syllabus
    if os.path.exists(SYLLABUS_FILE):
        with open(SYLLABUS_FILE, 'r') as f:
            data = json.load(f)
            for t in data.get("topics", []):
                c.execute('INSERT OR IGNORE INTO topics (id, name, weight, frequency) VALUES (?, ?, ?, ?)',
                          (t['id'], t['name'], t['weight'], t['frequency']))
    
    # Import Memory
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, 'r') as f:
            data = json.load(f)
            for tid, mem in data.items():
                c.execute('INSERT OR REPLACE INTO study_state (topic_id, confidence, last_studied) VALUES (?, ?, ?)',
                          (tid, mem.get('confidence', 0), mem.get('last_studied')))
                
    conn.commit()
    conn.close()
    print("Migrated JSON data to SQLite.")

if __name__ == "__main__":
    init_db()
    migrate_from_json()
