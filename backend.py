import json
import os
import datetime
from datetime import date
from google import genai

# ----------------- CONFIGURATION -----------------
SYLLABUS_FILE = "syllabus.json"
MEMORY_FILE = "memory.json"
LOG_FILE = "logs/daily_log.json"
PROMPT_DIR = "prompts"

# ----------------- CONFIGURATION LOAD -----------------
env_path = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(env_path):
    with open(env_path, 'r') as f:
        for line in f:
            if '=' in line:
                key, value = line.strip().split('=', 1)
                os.environ[key] = value

from database import get_db_connection

# ----------------- HELPERS -----------------
def read_prompt(filename):
    path = os.path.join(PROMPT_DIR, filename)
    if not os.path.exists(path):
        return ""
    with open(path, 'r', encoding='utf-8') as f:
        return f.read()

def call_llm(system_prompt, user_message):
    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        return "[MOCK] No API Key. Simulating response..."
    
    try:
        client = genai.Client(api_key=api_key)
        combined_prompt = f"System Instruction: {system_prompt}\n\nUser Task: {user_message}"
        response = client.models.generate_content(
            model='gemini-2.0-flash-exp',
            contents=combined_prompt
        )
        return response.text
    except Exception as e:
        return f"Error calling LLM: {str(e)}"

# ----------------- CORE LOGIC CLASS -----------------
class StudyEngine:
    def get_syllabus(self):
        conn = get_db_connection()
        topics = conn.execute('SELECT * FROM topics').fetchall()
        conn.close()
        return [dict(t) for t in topics]

    def select_topics(self):
        conn = get_db_connection()
        # Join topics with state
        query = '''
            SELECT t.id, t.name, t.weight, t.frequency, 
                   COALESCE(s.confidence, 0) as confidence
            FROM topics t
            LEFT JOIN study_state s ON t.id = s.topic_id
        '''
        rows = conn.execute(query).fetchall()
        
        scored_topics = []
        for row in rows:
            urgency = row['weight'] * (100 - row['confidence'])
            if row['frequency'] == 'High':
                urgency *= 1.5
            scored_topics.append((urgency, dict(row)))
            
        conn.close()
        
        scored_topics.sort(key=lambda x: x[0], reverse=True)
        
        if not scored_topics:
            return {}

        primary = scored_topics[0][1]
        revision = scored_topics[1][1] if len(scored_topics) > 1 else primary
        problem = scored_topics[2][1] if len(scored_topics) > 2 else primary

        return {
            "primary": primary,
            "revision": revision,
            "problem_solving": problem
        }

    def generate_plan(self, minutes, selection):
        base_prompt = read_prompt("planner.txt")
        context = f"""
        Available Time: {minutes} minutes
        Primary Topic: {selection['primary']['name']} (Weight: {selection['primary']['weight']})
        Revision Topic: {selection['revision']['name']}
        Problem Solving Topic: {selection['problem_solving']['name']}
        """
        return call_llm(base_prompt, context)

    def generate_test(self, selection):
        base_prompt = read_prompt("tester.txt")
        context = f"Topics studied: {selection['primary']['name']}, {selection['revision']['name']}"
        return call_llm(base_prompt, context)

    def evaluate_test(self, questions, user_answers, selection):
        base_prompt = read_prompt("evaluator.txt")
        context = f"""
        Questions Triggered:
        {questions}
        
        User Answers:
        {user_answers}
        
        Topics involved: {selection['primary']['id']}, {selection['revision']['id']}
        """
        evaluation = call_llm(base_prompt, context)
        
        status = "STABLE"
        if "UNSTABLE" in evaluation.upper() or "FAIL" in evaluation.upper():
            status = "UNSTABLE"

        # Update DB State
        conn = get_db_connection()
        tid = selection['primary']['id']
        
        # Get current confidence
        cur = conn.execute('SELECT confidence FROM study_state WHERE topic_id = ?', (tid,)).fetchone()
        current_conf = cur['confidence'] if cur else 0
        
        if status == "STABLE":
            new_conf = min(100, current_conf + 10)
        else:
            new_conf = max(0, current_conf - 20)
            
        conn.execute('''
            INSERT INTO study_state (topic_id, confidence, last_studied) 
            VALUES (?, ?, ?)
            ON CONFLICT(topic_id) DO UPDATE SET
            confidence=excluded.confidence,
            last_studied=excluded.last_studied
        ''', (tid, new_conf, str(date.today())))
        
        # Log to DB
        conn.execute('''
            INSERT INTO logs (date, topic_primary, topic_revision, topic_problem, status, evaluation)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            str(date.today()),
            selection['primary']['name'],
            selection['revision']['name'],
            selection['problem_solving']['name'],
            status,
            evaluation
        ))
        
        conn.commit()
        conn.close()
            
        return {"status": status, "evaluation": evaluation}
