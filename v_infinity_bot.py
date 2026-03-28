#!/usr/bin/env python3
"""
V. Infinity Bot - Upgraded Edition for Best Brain Academy JUPEB
A sophisticated Telegram quiz bot with subject-specific drills, batch challenges,
practical lab features, study tools, and comprehensive performance analytics.

Features:
- JUPEB-specific subjects (Biology, Chemistry, Physics, Mathematics)
- Batch A vs Batch B challenge system
- Practical lab scheduling and reminders
- AI-powered study tools and explanations
- Student engagement features (anonymous questions, motivation, countdown)
- Performance analytics and weak spot analysis
- Class management and attendance tracking
- Automated scheduled messages and quiz sessions
"""

import os
import telebot
from telebot import types
from apscheduler.schedulers.background import BackgroundScheduler
from groq import Groq
import sqlite3
import logging
import threading
import time
import json
import random
from datetime import datetime, timedelta
from flask import Flask
import pytz

# --- Configuration --- #
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
ADMIN_ID = 6376988539
GROUP_CHAT_ID = -1003818334038
DATABASE_NAME = "v_infinity.db"
JUPEB_EXAM_DATE = datetime(2026, 6, 15)  # June 15, 2026
WAT = pytz.timezone('Africa/Lagos')

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# Initialize Bot
if TOKEN is None:
    logging.error("TELEGRAM_BOT_TOKEN environment variable not set.")
    exit(1)
bot = telebot.TeleBot(TOKEN)

# Initialize Groq
if GROQ_API_KEY is None:
    logging.error("GROQ_API_KEY environment variable not set.")
    exit(1)
groq_client = Groq(api_key=GROQ_API_KEY)
GROQ_MODEL = "llama3-8b-8192"

# Initialize APScheduler
scheduler = BackgroundScheduler(timezone=WAT)

# Initialize Flask for keep-alive
app = Flask(__name__)

@app.route("/")
def home():
    return "V. Infinity Bot is running!"

def run_flask():
    app.run(host="0.0.0.0", port=os.environ.get("PORT", 5000))

# --- Database Setup --- #
def init_db():
    """Initialize the SQLite database with all required tables."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    
    # Users table - modified to include batch, subjects, and registration date
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            name TEXT,
            batch TEXT,
            subjects TEXT,
            registration_date TEXT,
            score INTEGER DEFAULT 0,
            streak INTEGER DEFAULT 0,
            level INTEGER DEFAULT 1,
            lifeline_5050 INTEGER DEFAULT 3,
            lifeline_audience INTEGER DEFAULT 3,
            lifeline_phone INTEGER DEFAULT 3,
            current_mode TEXT DEFAULT 'JUPEB',
            exam_type TEXT DEFAULT 'JUPEB',
            last_quiz_time REAL DEFAULT 0
        )
    """)
    
    # Quizzes table - modified to include subject and topic
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quizzes (
            quiz_id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT,
            options TEXT,
            answer TEXT,
            exam_type TEXT,
            subject TEXT,
            topic TEXT,
            difficulty TEXT
        )
    """)
    
    # Leaderboard table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leaderboard (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            total_score INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)
    
    # Subjects table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subjects (
            subject_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL
        )
    """)
    
    # Topics table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS topics (
            topic_id INTEGER PRIMARY KEY AUTOINCREMENT,
            subject_id INTEGER NOT NULL,
            name TEXT UNIQUE NOT NULL,
            FOREIGN KEY (subject_id) REFERENCES subjects(subject_id)
        )
    """)
    
    # Practical schedule table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS practical_schedule (
            practical_id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL,
            time TEXT,
            subject TEXT NOT NULL,
            details TEXT,
            admin_id INTEGER
        )
    """)
    
    # Class schedule table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS class_schedule (
            schedule_id INTEGER PRIMARY KEY AUTOINCREMENT,
            day TEXT NOT NULL,
            time TEXT NOT NULL,
            subject TEXT NOT NULL,
            location TEXT,
            admin_id INTEGER
        )
    """)
    
    # Attendance table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS attendance (
            attendance_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            schedule_id INTEGER NOT NULL,
            date TEXT NOT NULL,
            status TEXT NOT NULL,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (schedule_id) REFERENCES class_schedule(schedule_id)
        )
    """)
    
    # Batch scores table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS batch_scores (
            batch_score_id INTEGER PRIMARY KEY AUTOINCREMENT,
            batch_name TEXT NOT NULL,
            score INTEGER DEFAULT 0,
            week_start_date TEXT NOT NULL
        )
    """)
    
    # Quiz history table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quiz_history (
            history_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            quiz_id INTEGER NOT NULL,
            selected_answer TEXT,
            is_correct INTEGER NOT NULL,
            timestamp TEXT NOT NULL,
            subject TEXT,
            topic TEXT,
            FOREIGN KEY (user_id) REFERENCES users(user_id),
            FOREIGN KEY (quiz_id) REFERENCES quizzes(quiz_id)
        )
    """)
    
    # Anonymous questions table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS anonymous_questions (
            question_id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            question_text TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            forwarded_message_id INTEGER
        )
    """)
    
    conn.commit()
    
    # Insert default subjects if not already present
    cursor.execute("SELECT COUNT(*) FROM subjects")
    if cursor.fetchone()[0] == 0:
        subjects = ['Biology', 'Chemistry', 'Physics', 'Mathematics']
        for subject in subjects:
            cursor.execute("INSERT INTO subjects (name) VALUES (?)", (subject,))
        conn.commit()
    
    # Insert default topics for each subject
    cursor.execute("SELECT subject_id, name FROM subjects")
    subjects_data = cursor.fetchall()
    
    topics_map = {
        'Biology': ['Genetics', 'Ecology', 'Cell Biology', 'Evolution', 'Physiology'],
        'Chemistry': ['Organic Chemistry', 'Inorganic Chemistry', 'Physical Chemistry', 'Analytical Chemistry'],
        'Physics': ['Mechanics', 'Waves', 'Electricity', 'Magnetism', 'Thermodynamics'],
        'Mathematics': ['Calculus', 'Algebra', 'Trigonometry', 'Geometry', 'Statistics']
    }
    
    for subject_id, subject_name in subjects_data:
        for topic_name in topics_map.get(subject_name, []):
            cursor.execute("SELECT COUNT(*) FROM topics WHERE name = ?", (topic_name,))
            if cursor.fetchone()[0] == 0:
                cursor.execute("INSERT INTO topics (subject_id, name) VALUES (?, ?)", (subject_id, topic_name))
    
    conn.commit()
    conn.close()

# Call database initialization
init_db()

# --- Global State and Utility Functions --- #
user_quiz_state = {}
user_registration_state = {}
user_challenge_state = {}

class QuizState:
    """Represents the state of an ongoing quiz."""
    def __init__(self, question, options, answer, exam_type, difficulty, subject=None, topic=None, quiz_id=None):
        self.question = question
        self.options = options
        self.answer = answer
        self.exam_type = exam_type
        self.difficulty = difficulty
        self.subject = subject
        self.topic = topic
        self.quiz_id = quiz_id
        self.used_lifelines = []

class ChallengeState:
    """Represents the state of a timed challenge."""
    def __init__(self, user_id, questions_count=10):
        self.user_id = user_id
        self.questions_count = questions_count
        self.current_question = 0
        self.correct_answers = 0
        self.start_time = time.time()
        self.questions = []

# --- Database Utility Functions --- #
def get_user(user_id):
    """Retrieve user data from the database."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user_data = cursor.fetchone()
    conn.close()
    return user_data

def create_user(user_id, username, name=None):
    """Create a new user in the database."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR IGNORE INTO users (user_id, username, name, registration_date) VALUES (?, ?, ?, ?)",
        (user_id, username, name, datetime.now().strftime("%Y-%m-%d"))
    )
    cursor.execute("INSERT OR IGNORE INTO leaderboard (user_id, username) VALUES (?, ?)", (user_id, username))
    conn.commit()
    conn.close()

def update_user_score(user_id, score_change):
    """Update user's score and leaderboard."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET score = score + ? WHERE user_id = ?", (score_change, user_id))
    cursor.execute("UPDATE leaderboard SET total_score = total_score + ? WHERE user_id = ?", (score_change, user_id))
    conn.commit()
    conn.close()

def update_user_batch(user_id, batch):
    """Update user's batch (A or B)."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET batch = ? WHERE user_id = ?", (batch, user_id))
    conn.commit()
    conn.close()

def update_user_subjects(user_id, subjects):
    """Update user's preferred subjects."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    subjects_json = json.dumps(subjects)
    cursor.execute("UPDATE users SET subjects = ? WHERE user_id = ?", (subjects_json, user_id))
    conn.commit()
    conn.close()

def get_user_subjects(user_id):
    """Retrieve user's preferred subjects."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT subjects FROM users WHERE user_id = ?", (user_id,))
    result = cursor.fetchone()
    conn.close()
    if result and result[0]:
        return json.loads(result[0])
    return []

def update_user_streak(user_id, reset=False):
    """Update user's quiz streak."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    if reset:
        cursor.execute("UPDATE users SET streak = 0 WHERE user_id = ?", (user_id,))
    else:
        cursor.execute("UPDATE users SET streak = streak + 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def get_leaderboard(limit=10):
    """Retrieve top users by score."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT username, total_score FROM leaderboard ORDER BY total_score DESC LIMIT ?", (limit,))
    leaderboard_data = cursor.fetchall()
    conn.close()
    return leaderboard_data

def get_batch_leaderboard(batch, limit=10):
    """Retrieve top users in a specific batch."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "SELECT u.username, u.score FROM users u WHERE u.batch = ? ORDER BY u.score DESC LIMIT ?",
        (batch, limit)
    )
    leaderboard_data = cursor.fetchall()
    conn.close()
    return leaderboard_data

def get_all_subjects():
    """Retrieve all available subjects."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT subject_id, name FROM subjects")
    subjects = cursor.fetchall()
    conn.close()
    return subjects

def get_topics_for_subject(subject_id):
    """Retrieve all topics for a given subject."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT topic_id, name FROM topics WHERE subject_id = ?", (subject_id,))
    topics = cursor.fetchall()
    conn.close()
    return topics

def record_quiz_history(user_id, quiz_id, selected_answer, is_correct, subject, topic):
    """Record a quiz attempt in the history."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO quiz_history (user_id, quiz_id, selected_answer, is_correct, timestamp, subject, topic) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (user_id, quiz_id, selected_answer, 1 if is_correct else 0, datetime.now().isoformat(), subject, topic)
    )
    conn.commit()
    conn.close()

def get_user_weak_spots(user_id):
    """Analyze user's weak spots based on quiz history."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        """SELECT topic, COUNT(*) as attempts, SUM(is_correct) as correct
           FROM quiz_history WHERE user_id = ? GROUP BY topic ORDER BY (SUM(is_correct) * 1.0 / COUNT(*)) ASC""",
        (user_id,)
    )
    weak_spots = cursor.fetchall()
    conn.close()
    return weak_spots

def get_user_performance_by_subject(user_id):
    """Get user's performance breakdown by subject."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        """SELECT subject, COUNT(*) as attempts, SUM(is_correct) as correct
           FROM quiz_history WHERE user_id = ? GROUP BY subject""",
        (user_id,)
    )
    performance = cursor.fetchall()
    conn.close()
    return performance

def is_admin(user_id):
    """Check if user is an admin."""
    return user_id == ADMIN_ID

# --- Groq AI Integration --- #
def generate_quiz_question(exam_type="JUPEB", difficulty="medium", subject=None, topic=None):
    """Generate a quiz question using Groq AI."""
    subject_context = f" in {subject}" if subject else ""
    topic_context = f" specifically about {topic}" if topic else ""
    
    prompt = f"""Generate a multiple-choice question suitable for a {exam_type} exam{subject_context}{topic_context}, difficulty: {difficulty}. 
Provide 4 options (A, B, C, D) and clearly indicate the correct answer. The question should be relevant to Nigerian students.

Example Format:
Question: What is the capital of Nigeria?
A. Lagos
B. Abuja
C. Kano
D. Ibadan
Answer: B
"""
    try:
        chat_completion = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": prompt}],
            model=GROQ_MODEL,
            temperature=0.7,
            max_tokens=1024,
            top_p=1,
            stop=None,
            stream=False,
        )
        text = chat_completion.choices[0].message.content
        
        # Parse the response
        question_line = next((line for line in text.split('\n') if line.startswith('Question:')), None)
        if not question_line:
            raise ValueError("Question line not found")
        question = question_line.replace('Question:', '').strip()
        
        options_lines = [line for line in text.split('\n') if line.startswith(('A.', 'B.', 'C.', 'D.'))]
        if len(options_lines) != 4:
            raise ValueError("Expected 4 options, got less.")
        options = {line.split('.')[0]: line.split('.', 1)[1].strip() for line in options_lines}
        
        answer_line = next((line for line in text.split('\n') if line.startswith('Answer:')), None)
        if not answer_line:
            raise ValueError("Answer line not found")
        answer = answer_line.replace('Answer:', '').strip()
        
        return {'question': question, 'options': options, 'answer': answer}
    except Exception as e:
        logging.error(f"Error generating quiz question with Groq: {e}")
        return None

def get_ai_response(prompt_text):
    """Get a general AI response from Groq."""
    try:
        chat_completion = groq_client.chat.completions.create(
            messages=[{"role": "user", "content": prompt_text}],
            model=GROQ_MODEL,
            temperature=0.7,
            max_tokens=1024,
            top_p=1,
            stop=None,
            stream=False,
        )
        return chat_completion.choices[0].message.content
    except Exception as e:
        logging.error(f"Error getting Groq response: {e}")
        return "Sorry, I couldn't process that request right now. Please try again later."

def generate_study_tip():
    """Generate a daily study tip."""
    prompt = "Generate a short, motivational study tip for JUPEB students preparing for their exams. Keep it under 100 words and make it actionable."
    return get_ai_response(prompt)

def generate_motivation():
    """Generate a motivational quote."""
    prompt = "Generate a short, inspiring motivational quote for Nigerian JUPEB students. Keep it under 50 words."
    return get_ai_response(prompt)

def explain_topic(topic_name):
    """Explain a topic using AI."""
    prompt = f"Explain the topic '{topic_name}' in a clear and concise manner suitable for JUPEB students. Keep it under 300 words."
    return get_ai_response(prompt)

def get_practical_tips(subject):
    """Generate practical tips for a specific subject."""
    prompt = f"Generate practical laboratory tips for {subject} practicals for JUPEB students. Include 3-4 key tips. Keep it under 200 words."
    return get_ai_response(prompt)

def analyze_weak_spots(user_id):
    """Analyze user's weak spots and provide recommendations."""
    weak_spots = get_user_weak_spots(user_id)
    if not weak_spots:
        return "You haven't taken enough quizzes yet for analysis. Keep practicing!"
    
    weak_topics = [spot[0] for spot in weak_spots[:3]]
    topics_str = ", ".join(weak_topics)
    
    prompt = f"A JUPEB student is struggling with these topics: {topics_str}. Provide personalized study recommendations for each topic. Keep it under 250 words."
    return get_ai_response(prompt)

# --- Telegram Bot Handlers --- #

@bot.message_handler(commands=['start'])
def send_welcome(message):
    """Enhanced welcome message with inline buttons."""
    user_id = message.from_user.id
    create_user(user_id, message.from_user.username)
    
    welcome_text = """
🎓 *Welcome to V. Infinity Bot* 🎓

Best Brain Academy - JUPEB Med & Sci Track

Your ultimate companion for Biology, Chemistry, Physics, and Mathematics preparation!

*Quick Actions:*
"""
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("🚀 Start Quiz", callback_data="start_quiz"))
    markup.add(types.InlineKeyboardButton("📚 Choose Subject", callback_data="choose_subject"))
    markup.add(types.InlineKeyboardButton("🏆 View Leaderboard", callback_data="view_leaderboard"))
    markup.add(types.InlineKeyboardButton("📊 My Stats", callback_data="my_stats"))
    markup.add(types.InlineKeyboardButton("❓ Help", callback_data="help_menu"))
    
    bot.send_message(message.chat.id, welcome_text, reply_markup=markup, parse_mode='Markdown')

@bot.message_handler(commands=['register'])
def start_registration(message):
    """Start the registration flow."""
    user_id = message.from_user.id
    user_registration_state[user_id] = {'step': 'name'}
    bot.send_message(message.chat.id, "Welcome! Let's get you registered. What's your full name?")

@bot.message_handler(func=lambda message: user_registration_state.get(message.from_user.id, {}).get('step') == 'name')
def register_name(message):
    """Register user's name."""
    user_id = message.from_user.id
    name = message.text
    user_registration_state[user_id]['name'] = name
    user_registration_state[user_id]['step'] = 'batch'
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton("Batch A", callback_data="batch_A"))
    markup.add(types.InlineKeyboardButton("Batch B", callback_data="batch_B"))
    
    bot.send_message(message.chat.id, f"Nice to meet you, {name}! Which batch are you in?", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('batch_'))
def register_batch(call):
    """Register user's batch."""
    user_id = call.from_user.id
    batch = call.data.split('_')[1]
    user_registration_state[user_id]['batch'] = batch
    user_registration_state[user_id]['step'] = 'subjects'
    
    update_user_batch(user_id, batch)
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    markup.add(
        types.InlineKeyboardButton("Biology", callback_data="subject_Biology"),
        types.InlineKeyboardButton("Chemistry", callback_data="subject_Chemistry"),
        types.InlineKeyboardButton("Physics", callback_data="subject_Physics"),
        types.InlineKeyboardButton("Mathematics", callback_data="subject_Mathematics"),
        types.InlineKeyboardButton("Done", callback_data="subjects_done")
    )
    
    bot.edit_message_text(
        "Great! Now select your preferred subjects (you can choose multiple):",
        call.message.chat.id,
        call.message.message_id,
        reply_markup=markup
    )

@bot.callback_query_handler(func=lambda call: call.data.startswith('subject_'))
def register_subjects(call):
    """Register user's subjects."""
    user_id = call.from_user.id
    subject = call.data.split('_')[1]
    
    if 'subjects' not in user_registration_state[user_id]:
        user_registration_state[user_id]['subjects'] = []
    
    if subject not in user_registration_state[user_id]['subjects']:
        user_registration_state[user_id]['subjects'].append(subject)
    
    bot.answer_callback_query(call.id, f"✓ {subject} added!")

@bot.callback_query_handler(func=lambda call: call.data == 'subjects_done')
def finish_registration(call):
    """Finish registration."""
    user_id = call.from_user.id
    name = user_registration_state[user_id].get('name', 'Student')
    batch = user_registration_state[user_id].get('batch', 'A')
    subjects = user_registration_state[user_id].get('subjects', [])
    
    update_user_subjects(user_id, subjects)
    
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET name = ? WHERE user_id = ?", (name, user_id))
    conn.commit()
    conn.close()
    
    subjects_str = ", ".join(subjects) if subjects else "All subjects"
    
    bot.edit_message_text(
        f"✅ Registration complete!\n\n*Name:* {name}\n*Batch:* {batch}\n*Subjects:* {subjects_str}",
        call.message.chat.id,
        call.message.message_id,
        parse_mode='Markdown'
    )
    
    del user_registration_state[user_id]

@bot.message_handler(commands=['quiz'])
def start_quiz(message):
    """Start a standard quiz."""
    user_id = message.from_user.id
    user_data = get_user(user_id)
    if not user_data:
        create_user(user_id, message.from_user.username)
        user_data = get_user(user_id)
    
    exam_type = user_data[12] if len(user_data) > 12 else 'JUPEB'
    
    quiz_data = generate_quiz_question(exam_type=exam_type)
    if quiz_data:
        question = quiz_data['question']
        options = quiz_data['options']
        answer = quiz_data['answer']
        
        user_quiz_state[user_id] = QuizState(question, options, answer, exam_type, 'medium')
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        buttons = []
        for key, value in options.items():
            buttons.append(types.InlineKeyboardButton(text=f"{key}. {value}", callback_data=f"answer_{key}"))
        
        if user_data[9] > 0 and '50:50' not in user_quiz_state[user_id].used_lifelines:
            buttons.append(types.InlineKeyboardButton(text=f"50:50 ({user_data[9]})", callback_data="lifeline_5050"))
        if user_data[10] > 0 and 'Ask Audience' not in user_quiz_state[user_id].used_lifelines:
            buttons.append(types.InlineKeyboardButton(text=f"Ask Audience ({user_data[10]})", callback_data="lifeline_audience"))
        if user_data[11] > 0 and 'Phone a Friend' not in user_quiz_state[user_id].used_lifelines:
            buttons.append(types.InlineKeyboardButton(text=f"Phone a Friend ({user_data[11]})", callback_data="lifeline_phone"))

        markup.add(*buttons)
        
        bot.send_message(message.chat.id, f"*Exam Type: {exam_type}*\n\n{question}", reply_markup=markup, parse_mode='Markdown')
    else:
        bot.send_message(message.chat.id, "Sorry, I couldn't generate a quiz question right now. Please try again later.")

@bot.message_handler(commands=['subject'])
def choose_subject(message):
    """Allow user to choose a subject for drills."""
    subjects = get_all_subjects()
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    for subject_id, subject_name in subjects:
        markup.add(types.InlineKeyboardButton(subject_name, callback_data=f"select_subject_{subject_id}"))
    
    bot.send_message(message.chat.id, "Choose a subject:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('select_subject_'))
def select_subject(call):
    """Select a subject and show topics."""
    subject_id = int(call.data.split('_')[2])
    topics = get_topics_for_subject(subject_id)
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    for topic_id, topic_name in topics:
        markup.add(types.InlineKeyboardButton(topic_name, callback_data=f"select_topic_{topic_id}_{subject_id}"))
    
    bot.edit_message_text("Choose a topic:", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('select_topic_'))
def select_topic(call):
    """Select a topic and start a subject-specific drill."""
    parts = call.data.split('_')
    topic_id = int(parts[2])
    subject_id = int(parts[3])
    
    # Get subject and topic names
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM subjects WHERE subject_id = ?", (subject_id,))
    subject_name = cursor.fetchone()[0]
    cursor.execute("SELECT name FROM topics WHERE topic_id = ?", (topic_id,))
    topic_name = cursor.fetchone()[0]
    conn.close()
    
    user_id = call.from_user.id
    quiz_data = generate_quiz_question(exam_type='JUPEB', subject=subject_name, topic=topic_name)
    
    if quiz_data:
        question = quiz_data['question']
        options = quiz_data['options']
        answer = quiz_data['answer']
        
        user_quiz_state[user_id] = QuizState(question, options, answer, 'JUPEB', 'medium', subject=subject_name, topic=topic_name)
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        for key, value in options.items():
            markup.add(types.InlineKeyboardButton(text=f"{key}. {value}", callback_data=f"answer_{key}"))
        
        bot.edit_message_text(
            f"*{subject_name} - {topic_name}*\n\n{question}",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )
    else:
        bot.answer_callback_query(call.id, "Error generating question. Try again.")

@bot.callback_query_handler(func=lambda call: call.data.startswith('answer_'))
def handle_answer_callback(call):
    """Handle quiz answer selection."""
    user_id = call.from_user.id
    if user_id not in user_quiz_state:
        bot.send_message(call.message.chat.id, "Please start a quiz first with /quiz.")
        bot.answer_callback_query(call.id, "No active quiz.")
        return
    
    selected_option_key = call.data.split('_')[1]
    quiz_state = user_quiz_state[user_id]
    
    is_correct = selected_option_key == quiz_state.answer
    
    # Record quiz history
    if quiz_state.quiz_id:
        record_quiz_history(user_id, quiz_state.quiz_id, selected_option_key, is_correct, quiz_state.subject, quiz_state.topic)
    
    if is_correct:
        update_user_score(user_id, 10)
        update_user_streak(user_id, reset=False)
        response = f"✅ Correct! The answer is {quiz_state.answer}. You earned 10 points!"
    else:
        update_user_streak(user_id, reset=True)
        response = f"❌ Incorrect. The correct answer is {quiz_state.answer}.\n\n*Explanation:* {quiz_state.options[quiz_state.answer]}"
    
    del user_quiz_state[user_id]
    bot.send_message(call.message.chat.id, response, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data.startswith('lifeline_'))
def handle_lifeline(call):
    """Handle lifeline usage."""
    user_id = call.from_user.id
    if user_id not in user_quiz_state:
        bot.answer_callback_query(call.id, "No active quiz.")
        return
    
    lifeline_type = call.data.split('_')[1]
    quiz_state = user_quiz_state[user_id]
    user_data = get_user(user_id)
    
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    
    if lifeline_type == '5050':
        if '50:50' in quiz_state.used_lifelines:
            bot.answer_callback_query(call.id, "You've already used this lifeline!")
            return
        
        quiz_state.used_lifelines.append('50:50')
        wrong_options = [k for k in quiz_state.options.keys() if k != quiz_state.answer]
        removed = random.sample(wrong_options, 2)
        
        remaining_options = {k: v for k, v in quiz_state.options.items() if k not in removed}
        
        cursor.execute("UPDATE users SET lifeline_5050 = lifeline_5050 - 1 WHERE user_id = ?", (user_id,))
        conn.commit()
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        for key, value in remaining_options.items():
            markup.add(types.InlineKeyboardButton(text=f"{key}. {value}", callback_data=f"answer_{key}"))
        
        bot.edit_message_text(
            f"*50:50 Used!*\n\n{quiz_state.question}",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )
    
    elif lifeline_type == 'audience':
        if 'Ask Audience' in quiz_state.used_lifelines:
            bot.answer_callback_query(call.id, "You've already used this lifeline!")
            return
        
        quiz_state.used_lifelines.append('Ask Audience')
        
        cursor.execute("UPDATE users SET lifeline_audience = lifeline_audience - 1 WHERE user_id = ?", (user_id,))
        conn.commit()
        
        audience_choice = quiz_state.answer
        confidence = random.randint(60, 95)
        response = f"👥 *Audience Says:* {confidence}% think the answer is {audience_choice}"
        bot.send_message(call.message.chat.id, response, parse_mode='Markdown')
    
    elif lifeline_type == 'phone':
        if 'Phone a Friend' in quiz_state.used_lifelines:
            bot.answer_callback_query(call.id, "You've already used this lifeline!")
            return
        
        quiz_state.used_lifelines.append('Phone a Friend')
        
        cursor.execute("UPDATE users SET lifeline_phone = lifeline_phone - 1 WHERE user_id = ?", (user_id,))
        conn.commit()
        
        phone_choice = quiz_state.answer
        response = f"☎️ *Friend Says:* I think it's {phone_choice}, but I'm not 100% sure!"
        bot.send_message(call.message.chat.id, response, parse_mode='Markdown')
    
    conn.close()
    bot.answer_callback_query(call.id, "Lifeline used!")

@bot.message_handler(commands=['drill'])
def start_drill(message):
    """Start a rapid-fire 5-question drill."""
    user_id = message.from_user.id
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    subjects = get_all_subjects()
    for subject_id, subject_name in subjects:
        markup.add(types.InlineKeyboardButton(subject_name, callback_data=f"drill_subject_{subject_id}"))
    
    bot.send_message(message.chat.id, "Choose a subject for your drill:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('drill_subject_'))
def start_drill_session(call):
    """Start a drill session for a subject."""
    user_id = call.from_user.id
    subject_id = int(call.data.split('_')[2])
    
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM subjects WHERE subject_id = ?", (subject_id,))
    subject_name = cursor.fetchone()[0]
    conn.close()
    
    user_challenge_state[user_id] = ChallengeState(user_id, questions_count=5)
    challenge = user_challenge_state[user_id]
    challenge.subject = subject_name
    
    # Generate first question
    quiz_data = generate_quiz_question(exam_type='JUPEB', subject=subject_name)
    if quiz_data:
        challenge.questions.append(quiz_data)
        question = quiz_data['question']
        options = quiz_data['options']
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        for key, value in options.items():
            markup.add(types.InlineKeyboardButton(text=f"{key}. {value}", callback_data=f"drill_answer_{key}"))
        
        bot.edit_message_text(
            f"*Drill Mode - {subject_name}*\n\nQuestion 1/5:\n\n{question}",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )

@bot.callback_query_handler(func=lambda call: call.data.startswith('drill_answer_'))
def handle_drill_answer(call):
    """Handle drill question answer."""
    user_id = call.from_user.id
    if user_id not in user_challenge_state:
        bot.answer_callback_query(call.id, "No active drill.")
        return
    
    selected_option = call.data.split('_')[2]
    challenge = user_challenge_state[user_id]
    current_question = challenge.questions[challenge.current_question]
    
    is_correct = selected_option == current_question['answer']
    if is_correct:
        challenge.correct_answers += 1
    
    challenge.current_question += 1
    
    if challenge.current_question < challenge.questions_count:
        # Generate next question
        quiz_data = generate_quiz_question(exam_type='JUPEB', subject=challenge.subject)
        if quiz_data:
            challenge.questions.append(quiz_data)
            question = quiz_data['question']
            options = quiz_data['options']
            
            markup = types.InlineKeyboardMarkup(row_width=2)
            for key, value in options.items():
                markup.add(types.InlineKeyboardButton(text=f"{key}. {value}", callback_data=f"drill_answer_{key}"))
            
            result_text = "✅ Correct!" if is_correct else "❌ Incorrect!"
            
            bot.edit_message_text(
                f"{result_text}\n\n*Drill Mode - {challenge.subject}*\n\nQuestion {challenge.current_question + 1}/5:\n\n{question}",
                call.message.chat.id,
                call.message.message_id,
                reply_markup=markup,
                parse_mode='Markdown'
            )
    else:
        # Drill completed
        score = (challenge.correct_answers / challenge.questions_count) * 100
        update_user_score(user_id, challenge.correct_answers * 10)
        
        bot.send_message(
            call.message.chat.id,
            f"*Drill Complete!*\n\nYou got {challenge.correct_answers}/{challenge.questions_count} correct!\n\nScore: {score:.0f}%",
            parse_mode='Markdown'
        )
        
        del user_challenge_state[user_id]

@bot.message_handler(commands=['explain'])
def explain_command(message):
    """Explain a topic."""
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        bot.send_message(message.chat.id, "Usage: /explain <topic>\n\nExample: /explain Photosynthesis")
        return
    
    topic = args[1]
    bot.send_message(message.chat.id, "🤔 Fetching explanation...")
    
    explanation = explain_topic(topic)
    bot.send_message(message.chat.id, f"*{topic}*\n\n{explanation}", parse_mode='Markdown')

@bot.message_handler(commands=['formula'])
def formula_command(message):
    """Show key formulas for a subject."""
    subjects = get_all_subjects()
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    for subject_id, subject_name in subjects:
        markup.add(types.InlineKeyboardButton(subject_name, callback_data=f"formula_{subject_id}"))
    
    bot.send_message(message.chat.id, "Choose a subject to see key formulas:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('formula_'))
def show_formulas(call):
    """Show formulas for a subject."""
    subject_id = int(call.data.split('_')[1])
    
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM subjects WHERE subject_id = ?", (subject_id,))
    subject_name = cursor.fetchone()[0]
    conn.close()
    
    prompt = f"List the 10 most important formulas for {subject_name} in JUPEB. Format each as: Formula Name: formula"
    formulas = get_ai_response(prompt)
    
    bot.edit_message_text(
        f"*{subject_name} - Key Formulas*\n\n{formulas}",
        call.message.chat.id,
        call.message.message_id,
        parse_mode='Markdown'
    )

@bot.message_handler(commands=['pastquestion'])
def past_question_command(message):
    """Generate a past-question-style problem."""
    subjects = get_all_subjects()
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    for subject_id, subject_name in subjects:
        markup.add(types.InlineKeyboardButton(subject_name, callback_data=f"pastq_{subject_id}"))
    
    bot.send_message(message.chat.id, "Choose a subject for a past question:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('pastq_'))
def generate_past_question(call):
    """Generate a past question for a subject."""
    subject_id = int(call.data.split('_')[1])
    
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM subjects WHERE subject_id = ?", (subject_id,))
    subject_name = cursor.fetchone()[0]
    conn.close()
    
    quiz_data = generate_quiz_question(exam_type='JUPEB', subject=subject_name, difficulty='hard')
    
    if quiz_data:
        question = quiz_data['question']
        options = quiz_data['options']
        answer = quiz_data['answer']
        
        user_id = call.from_user.id
        user_quiz_state[user_id] = QuizState(question, options, answer, 'JUPEB', 'hard', subject=subject_name)
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        for key, value in options.items():
            markup.add(types.InlineKeyboardButton(text=f"{key}. {value}", callback_data=f"answer_{key}"))
        
        bot.edit_message_text(
            f"*{subject_name} - Past Question*\n\n{question}",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )

@bot.message_handler(commands=['studytip'])
def study_tip_command(message):
    """Get a daily study tip."""
    bot.send_message(message.chat.id, "💡 Generating study tip...")
    tip = generate_study_tip()
    bot.send_message(message.chat.id, f"*Study Tip of the Day*\n\n{tip}", parse_mode='Markdown')

@bot.message_handler(commands=['motivation'])
def motivation_command(message):
    """Get a motivational quote."""
    bot.send_message(message.chat.id, "✨ Generating motivation...")
    quote = generate_motivation()
    bot.send_message(message.chat.id, f"*Motivation*\n\n{quote}", parse_mode='Markdown')

@bot.message_handler(commands=['countdown'])
def countdown_command(message):
    """Show countdown to JUPEB exam."""
    now = datetime.now(WAT)
    exam_date = JUPEB_EXAM_DATE.replace(tzinfo=WAT)
    days_left = (exam_date - now).days
    
    if days_left > 0:
        message_text = f"📅 *JUPEB Exam Countdown*\n\n{days_left} days remaining until June 15, 2026!\n\nKeep pushing! 💪"
    else:
        message_text = "🎓 The JUPEB exam has begun! Good luck! 🍀"
    
    bot.send_message(message.chat.id, message_text, parse_mode='Markdown')

@bot.message_handler(commands=['anonymous'])
def anonymous_command(message):
    """Ask an anonymous question."""
    args = message.text.split(maxsplit=1)
    if len(args) < 2:
        bot.send_message(message.chat.id, "Usage: /anonymous <your question>\n\nYour question will be forwarded to the group anonymously.")
        return
    
    question = args[1]
    user_id = message.from_user.id
    
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO anonymous_questions (user_id, question_text, timestamp) VALUES (?, ?, ?)",
        (user_id, question, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()
    
    # Forward to group
    group_message = f"❓ *Anonymous Question*\n\n{question}"
    bot.send_message(GROUP_CHAT_ID, group_message, parse_mode='Markdown')
    
    bot.send_message(message.chat.id, "✅ Your question has been posted anonymously to the group!")

@bot.message_handler(commands=['practical'])
def practical_command(message):
    """Show upcoming practical schedule."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT date, time, subject, details FROM practical_schedule ORDER BY date ASC LIMIT 5")
    practicals = cursor.fetchall()
    conn.close()
    
    if not practicals:
        bot.send_message(message.chat.id, "No upcoming practicals scheduled.")
        return
    
    practical_text = "*Upcoming Practicals*\n\n"
    for date, time, subject, details in practicals:
        practical_text += f"📅 {date} at {time}\n"
        practical_text += f"📚 {subject}\n"
        if details:
            practical_text += f"📝 {details}\n\n"
        else:
            practical_text += "\n"
    
    bot.send_message(message.chat.id, practical_text, parse_mode='Markdown')

@bot.message_handler(commands=['report'])
def report_command(message):
    """Show student's performance report."""
    user_id = message.from_user.id
    performance = get_user_performance_by_subject(user_id)
    
    if not performance:
        bot.send_message(message.chat.id, "You haven't taken any quizzes yet. Start with /quiz!")
        return
    
    report_text = "*Your Performance Report*\n\n"
    for subject, attempts, correct in performance:
        percentage = (correct / attempts * 100) if attempts > 0 else 0
        report_text += f"📚 {subject}\n"
        report_text += f"   Attempts: {attempts}\n"
        report_text += f"   Correct: {correct}/{attempts} ({percentage:.0f}%)\n\n"
    
    bot.send_message(message.chat.id, report_text, parse_mode='Markdown')

@bot.message_handler(commands=['weakspot'])
def weakspot_command(message):
    """Analyze weak spots and provide recommendations."""
    user_id = message.from_user.id
    bot.send_message(message.chat.id, "🔍 Analyzing your weak spots...")
    
    analysis = analyze_weak_spots(user_id)
    bot.send_message(message.chat.id, f"*Weak Spot Analysis*\n\n{analysis}", parse_mode='Markdown')

@bot.message_handler(commands=['progress'])
def progress_command(message):
    """Show visual progress tracker."""
    user_id = message.from_user.id
    user_data = get_user(user_id)
    
    if not user_data:
        bot.send_message(message.chat.id, "You haven't registered yet. Use /register!")
        return
    
    score = user_data[6]
    streak = user_data[7]
    level = user_data[8]
    
    # Create a simple text-based progress visualization
    progress_bar = "█" * (level) + "░" * (10 - level)
    
    progress_text = f"""*Your Progress*

📊 Level: {level}/10
{progress_bar}

🏆 Total Score: {score}
🔥 Current Streak: {streak}

Keep pushing! 💪"""
    
    bot.send_message(message.chat.id, progress_text, parse_mode='Markdown')

@bot.message_handler(commands=['batch'])
def batch_command(message):
    """Switch batch."""
    user_id = message.from_user.id
    user_data = get_user(user_id)
    
    if not user_data:
        bot.send_message(message.chat.id, "Please register first with /register!")
        return
    
    current_batch = user_data[3]
    new_batch = 'B' if current_batch == 'A' else 'A'
    
    markup = types.InlineKeyboardMarkup()
    markup.add(types.InlineKeyboardButton(f"Switch to Batch {new_batch}", callback_data=f"switch_batch_{new_batch}"))
    
    bot.send_message(message.chat.id, f"You are currently in Batch {current_batch}. Switch batch?", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('switch_batch_'))
def switch_batch(call):
    """Switch user's batch."""
    user_id = call.from_user.id
    new_batch = call.data.split('_')[2]
    
    update_user_batch(user_id, new_batch)
    bot.edit_message_text(f"✅ You've switched to Batch {new_batch}!", call.message.chat.id, call.message.message_id)

@bot.message_handler(commands=['leaderboard'])
def leaderboard_command(message):
    """Show global leaderboard."""
    leaderboard = get_leaderboard()
    
    if not leaderboard:
        bot.send_message(message.chat.id, "No users on the leaderboard yet.")
        return
    
    leaderboard_text = "*🏆 Global Leaderboard*\n\n"
    for i, (username, score) in enumerate(leaderboard, 1):
        leaderboard_text += f"{i}. {username} - {score} points\n"
    
    bot.send_message(message.chat.id, leaderboard_text, parse_mode='Markdown')

@bot.message_handler(commands=['challenge'])
def challenge_command(message):
    """Start a timed 10-question challenge."""
    user_id = message.from_user.id
    
    subjects = get_all_subjects()
    markup = types.InlineKeyboardMarkup(row_width=2)
    for subject_id, subject_name in subjects:
        markup.add(types.InlineKeyboardButton(subject_name, callback_data=f"challenge_{subject_id}"))
    
    bot.send_message(message.chat.id, "Choose a subject for your challenge:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('challenge_'))
def start_challenge(call):
    """Start a timed challenge."""
    user_id = call.from_user.id
    subject_id = int(call.data.split('_')[1])
    
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM subjects WHERE subject_id = ?", (subject_id,))
    subject_name = cursor.fetchone()[0]
    conn.close()
    
    user_challenge_state[user_id] = ChallengeState(user_id, questions_count=10)
    challenge = user_challenge_state[user_id]
    challenge.subject = subject_name
    
    # Generate first question
    quiz_data = generate_quiz_question(exam_type='JUPEB', subject=subject_name)
    if quiz_data:
        challenge.questions.append(quiz_data)
        question = quiz_data['question']
        options = quiz_data['options']
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        for key, value in options.items():
            markup.add(types.InlineKeyboardButton(text=f"{key}. {value}", callback_data=f"drill_answer_{key}"))
        
        bot.edit_message_text(
            f"*Challenge Mode - {subject_name}*\n\n⏱️ 10 Questions\n\nQuestion 1/10:\n\n{question}",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )

# --- Admin Commands --- #

@bot.message_handler(commands=['setpractical'], func=lambda message: is_admin(message.from_user.id))
def set_practical(message):
    """Admin command to set practical schedule."""
    args = message.text.split(maxsplit=4)
    if len(args) < 4:
        bot.send_message(message.chat.id, "Usage: /setpractical <date> <subject> <details>\n\nExample: /setpractical 2026-04-15 Biology Cell Structure Practical")
        return
    
    date = args[1]
    subject = args[2]
    details = " ".join(args[3:]) if len(args) > 3 else ""
    
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO practical_schedule (date, subject, details, admin_id) VALUES (?, ?, ?, ?)",
        (date, subject, details, message.from_user.id)
    )
    conn.commit()
    conn.close()
    
    bot.send_message(message.chat.id, f"✅ Practical scheduled for {date} - {subject}")

@bot.message_handler(commands=['setschedule'], func=lambda message: is_admin(message.from_user.id))
def set_schedule(message):
    """Admin command to set class schedule."""
    args = message.text.split(maxsplit=5)
    if len(args) < 5:
        bot.send_message(message.chat.id, "Usage: /setschedule <day> <time> <subject> <location>\n\nExample: /setschedule Monday 09:00 Biology Folagoro")
        return
    
    day = args[1]
    time = args[2]
    subject = args[3]
    location = " ".join(args[4:]) if len(args) > 4 else ""
    
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO class_schedule (day, time, subject, location, admin_id) VALUES (?, ?, ?, ?, ?)",
        (day, time, subject, location, message.from_user.id)
    )
    conn.commit()
    conn.close()
    
    bot.send_message(message.chat.id, f"✅ Class scheduled for {day} at {time} - {subject}")

@bot.message_handler(commands=['schedule'], func=lambda message: is_admin(message.from_user.id))
def view_schedule(message):
    """Admin command to view class schedule."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT day, time, subject, location FROM class_schedule ORDER BY day ASC")
    schedules = cursor.fetchall()
    conn.close()
    
    if not schedules:
        bot.send_message(message.chat.id, "No classes scheduled yet.")
        return
    
    schedule_text = "*Class Schedule*\n\n"
    for day, time, subject, location in schedules:
        schedule_text += f"📅 {day} at {time}\n"
        schedule_text += f"📚 {subject}\n"
        if location:
            schedule_text += f"📍 {location}\n\n"
        else:
            schedule_text += "\n"
    
    bot.send_message(message.chat.id, schedule_text, parse_mode='Markdown')

@bot.message_handler(commands=['feereminder'], func=lambda message: is_admin(message.from_user.id))
def fee_reminder(message):
    """Admin command to send fee reminder."""
    reminder_text = """
💰 *Fee Reminder*

Dear Students,

Please ensure all outstanding fees are paid before the exam period.

No clearance = No exam

Contact the director for any issues.

Thank you!
"""
    bot.send_message(GROUP_CHAT_ID, reminder_text, parse_mode='Markdown')
    bot.send_message(message.chat.id, "✅ Fee reminder sent to the group!")

@bot.message_handler(commands=['attendance'], func=lambda message: is_admin(message.from_user.id))
def mark_attendance(message):
    """Admin command to mark attendance."""
    bot.send_message(message.chat.id, "Attendance marking feature - to be implemented with full integration.")

@bot.message_handler(commands=['pin'], func=lambda message: is_admin(message.from_user.id))
def pin_message(message):
    """Admin command to pin a message."""
    if message.reply_to_message:
        try:
            bot.pin_chat_message(message.chat.id, message.reply_to_message.message_id)
            bot.send_message(message.chat.id, "✅ Message pinned!")
        except Exception as e:
            bot.send_message(message.chat.id, f"Error pinning message: {e}")
    else:
        bot.send_message(message.chat.id, "Reply to a message to pin it.")

@bot.message_handler(commands=['stats'], func=lambda message: is_admin(message.from_user.id))
def admin_stats(message):
    """Admin command to view bot statistics."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM users')
    total_users = cursor.fetchone()[0]
    cursor.execute('SELECT SUM(total_score) FROM leaderboard')
    total_score_sum = cursor.fetchone()[0] or 0
    cursor.execute('SELECT COUNT(*) FROM quiz_history')
    total_quizzes = cursor.fetchone()[0]
    conn.close()
    
    stats_message = f"""*Bot Statistics*

👥 Total Users: {total_users}
🏆 Total Points Awarded: {total_score_sum}
📊 Total Quizzes Taken: {total_quizzes}
"""
    bot.send_message(message.chat.id, stats_message, parse_mode='Markdown')

@bot.message_handler(commands=['broadcast'], func=lambda message: is_admin(message.from_user.id))
def admin_broadcast(message):
    """Admin command to broadcast a message."""
    bot.send_message(message.chat.id, "What message do you want to broadcast to all users?")
    bot.register_next_step_handler(message, process_broadcast)

def process_broadcast(message):
    """Process broadcast message."""
    broadcast_text = message.text
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT user_id FROM users')
    all_users = cursor.fetchall()
    conn.close()
    
    sent_count = 0
    failed_count = 0
    for user_tuple in all_users:
        user_id = user_tuple[0]
        try:
            bot.send_message(user_id, f"📢 *Broadcast from Admin:*\n\n{broadcast_text}", parse_mode='Markdown')
            sent_count += 1
            time.sleep(0.1)
        except Exception as e:
            logging.error(f"Failed to send broadcast to user {user_id}: {e}")
            failed_count += 1
    
    bot.send_message(message.chat.id, f"Broadcast complete. Sent to {sent_count} users, failed for {failed_count} users.")

# --- Callback Query Handlers for Menu Navigation --- #

@bot.callback_query_handler(func=lambda call: call.data == 'start_quiz')
def callback_start_quiz(call):
    """Callback for start quiz button."""
    user_id = call.from_user.id
    user_data = get_user(user_id)
    if not user_data:
        create_user(user_id, call.from_user.username)
        user_data = get_user(user_id)
    
    exam_type = user_data[12] if len(user_data) > 12 else 'JUPEB'
    
    quiz_data = generate_quiz_question(exam_type=exam_type)
    if quiz_data:
        question = quiz_data['question']
        options = quiz_data['options']
        answer = quiz_data['answer']
        
        user_quiz_state[user_id] = QuizState(question, options, answer, exam_type, 'medium')
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        for key, value in options.items():
            markup.add(types.InlineKeyboardButton(text=f"{key}. {value}", callback_data=f"answer_{key}"))
        
        bot.edit_message_text(
            f"*Exam Type: {exam_type}*\n\n{question}",
            call.message.chat.id,
            call.message.message_id,
            reply_markup=markup,
            parse_mode='Markdown'
        )

@bot.callback_query_handler(func=lambda call: call.data == 'choose_subject')
def callback_choose_subject(call):
    """Callback for choose subject button."""
    subjects = get_all_subjects()
    
    markup = types.InlineKeyboardMarkup(row_width=2)
    for subject_id, subject_name in subjects:
        markup.add(types.InlineKeyboardButton(subject_name, callback_data=f"select_subject_{subject_id}"))
    
    bot.edit_message_text("Choose a subject:", call.message.chat.id, call.message.message_id, reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data == 'view_leaderboard')
def callback_view_leaderboard(call):
    """Callback for view leaderboard button."""
    leaderboard = get_leaderboard()
    
    if not leaderboard:
        bot.answer_callback_query(call.id, "No users on the leaderboard yet.")
        return
    
    leaderboard_text = "*🏆 Global Leaderboard*\n\n"
    for i, (username, score) in enumerate(leaderboard, 1):
        leaderboard_text += f"{i}. {username} - {score} points\n"
    
    bot.edit_message_text(leaderboard_text, call.message.chat.id, call.message.message_id, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == 'my_stats')
def callback_my_stats(call):
    """Callback for my stats button."""
    user_id = call.from_user.id
    user_data = get_user(user_id)
    
    if not user_data:
        bot.answer_callback_query(call.id, "Please register first!")
        return
    
    name = user_data[2] or "Student"
    batch = user_data[3] or "Not set"
    score = user_data[6]
    streak = user_data[7]
    level = user_data[8]
    
    stats_text = f"""*Your Stats*

👤 Name: {name}
🎓 Batch: {batch}
🏆 Score: {score}
🔥 Streak: {streak}
📊 Level: {level}
"""
    
    bot.edit_message_text(stats_text, call.message.chat.id, call.message.message_id, parse_mode='Markdown')

@bot.callback_query_handler(func=lambda call: call.data == 'help_menu')
def callback_help(call):
    """Callback for help button."""
    help_text = """*Help Menu*

*Quiz Commands:*
/quiz - Start a standard quiz
/drill - Rapid-fire 5-question drill
/challenge - Timed 10-question challenge
/subject - Choose subject for drills

*Study Tools:*
/explain <topic> - Get AI explanation
/formula - View key formulas
/pastquestion - Practice past questions
/studytip - Daily study tip

*Engagement:*
/anonymous <question> - Ask anonymously
/motivation - Get motivated
/countdown - Days to JUPEB exam

*Performance:*
/report - Your performance report
/weakspot - Analyze weak areas
/progress - Visual progress tracker

*Account:*
/register - Register/update profile
/batch - Switch batch
/leaderboard - View rankings

*Admin Commands:*
/setpractical - Schedule practical
/setschedule - Schedule class
/feereminder - Send fee reminder
/stats - View bot statistics
"""
    
    bot.edit_message_text(help_text, call.message.chat.id, call.message.message_id, parse_mode='Markdown')

# --- APScheduler for Automated Features --- #

def send_daily_motivation():
    """Send daily motivation at 7 AM WAT."""
    motivation = generate_motivation()
    message_text = f"🌅 *Good Morning!*\n\n{motivation}\n\nHave a productive study day! 💪"
    try:
        bot.send_message(GROUP_CHAT_ID, message_text, parse_mode='Markdown')
        logging.info("Daily motivation sent.")
    except Exception as e:
        logging.error(f"Error sending daily motivation: {e}")

def send_daily_study_tip():
    """Send daily study tip at 2 PM WAT."""
    tip = generate_study_tip()
    message_text = f"💡 *Study Tip of the Day*\n\n{tip}"
    try:
        bot.send_message(GROUP_CHAT_ID, message_text, parse_mode='Markdown')
        logging.info("Daily study tip sent.")
    except Exception as e:
        logging.error(f"Error sending daily study tip: {e}")

def send_scheduled_quiz():
    """Send scheduled quiz to group."""
    logging.info("Sending scheduled quiz to group chat.")
    quiz_data = generate_quiz_question(exam_type='JUPEB')
    if quiz_data:
        question = quiz_data['question']
        options = quiz_data['options']
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        for key, value in options.items():
            markup.add(types.InlineKeyboardButton(text=f"{key}. {value}", callback_data=f"ignore_scheduled_answer"))
        
        message_text = f"*Who Wants to Be a JUPEB Scholar?*\n\n{question}\n\n_To answer, start a private quiz with /quiz!_"
        try:
            bot.send_message(GROUP_CHAT_ID, message_text, reply_markup=markup, parse_mode='Markdown')
        except Exception as e:
            logging.error(f"Error sending scheduled quiz: {e}")
    else:
        try:
            bot.send_message(GROUP_CHAT_ID, "Sorry, I couldn't generate a quiz question right now.")
        except Exception as e:
            logging.error(f"Error sending quiz error message: {e}")

def send_weekly_leaderboard():
    """Send weekly batch leaderboard at 8 PM WAT on Sundays."""
    leaderboard_a = get_batch_leaderboard('A', limit=5)
    leaderboard_b = get_batch_leaderboard('B', limit=5)
    
    message_text = "*Weekly Batch Challenge Leaderboard*\n\n"
    
    message_text += "*Batch A Top 5:*\n"
    for i, (username, score) in enumerate(leaderboard_a, 1):
        message_text += f"{i}. {username} - {score} points\n"
    
    message_text += "\n*Batch B Top 5:*\n"
    for i, (username, score) in enumerate(leaderboard_b, 1):
        message_text += f"{i}. {username} - {score} points\n"
    
    try:
        bot.send_message(GROUP_CHAT_ID, message_text, parse_mode='Markdown')
        logging.info("Weekly leaderboard sent.")
    except Exception as e:
        logging.error(f"Error sending weekly leaderboard: {e}")

def send_practical_reminders():
    """Send reminders for practicals 24 hours before."""
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    
    tomorrow = (datetime.now(WAT) + timedelta(days=1)).strftime("%Y-%m-%d")
    cursor.execute("SELECT subject, details FROM practical_schedule WHERE date = ?", (tomorrow,))
    practicals = cursor.fetchall()
    conn.close()
    
    if practicals:
        for subject, details in practicals:
            message_text = f"🔔 *Practical Reminder*\n\n📚 {subject} practical tomorrow!\n\n"
            if details:
                message_text += f"📝 {details}\n"
            message_text += "\nMake sure to prepare! 👨‍🔬"
            
            try:
                bot.send_message(GROUP_CHAT_ID, message_text, parse_mode='Markdown')
            except Exception as e:
                logging.error(f"Error sending practical reminder: {e}")

# Schedule the automated tasks
scheduler.add_job(send_daily_motivation, 'cron', hour=7, minute=0, timezone='Africa/Lagos', id='daily_motivation')
scheduler.add_job(send_daily_study_tip, 'cron', hour=14, minute=0, timezone='Africa/Lagos', id='daily_study_tip')
scheduler.add_job(send_scheduled_quiz, 'cron', day_of_week='mon-fri', hour=16, minute=0, timezone='Africa/Lagos', id='weekday_quiz')
scheduler.add_job(send_scheduled_quiz, 'cron', day_of_week='sat', hour=12, minute=0, timezone='Africa/Lagos', id='saturday_quiz_12')
scheduler.add_job(send_scheduled_quiz, 'cron', day_of_week='sat', hour=14, minute=0, timezone='Africa/Lagos', id='saturday_quiz_14')
scheduler.add_job(send_scheduled_quiz, 'cron', day_of_week='sat', hour=16, minute=0, timezone='Africa/Lagos', id='saturday_quiz_16')
scheduler.add_job(send_scheduled_quiz, 'cron', day_of_week='sun', hour=21, minute=0, timezone='Africa/Lagos', id='sunday_quiz_21')
scheduler.add_job(send_scheduled_quiz, 'cron', day_of_week='sun', hour=23, minute=0, timezone='Africa/Lagos', id='sunday_quiz_23')
scheduler.add_job(send_weekly_leaderboard, 'cron', day_of_week='sun', hour=20, minute=0, timezone='Africa/Lagos', id='weekly_leaderboard')
scheduler.add_job(send_practical_reminders, 'cron', hour=9, minute=0, timezone='Africa/Lagos', id='practical_reminders')

scheduler.start()

# --- Main Bot Polling --- #
def run_bot():
    """Start the bot polling."""
    logging.info("Bot polling started...")
    bot.infinity_polling()

if __name__ == '__main__':
    # Run Flask in a separate thread for keep-alive
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True
    flask_thread.start()
    
    # Run Telegram bot polling in the main thread
    run_bot()
