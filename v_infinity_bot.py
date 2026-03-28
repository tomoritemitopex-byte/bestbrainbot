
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
from flask import Flask

# --- Configuration --- #
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
ADMIN_ID = 6376988539  # Tomori's Telegram User ID
GROUP_CHAT_ID = -1003818334038 # Example group chat ID for announcements and scheduled quizzes
DATABASE_NAME = "v_infinity.db"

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
GROQ_MODEL = "llama3-8b-8192" # Using llama3-8b-8192 for text generation

# Initialize APScheduler
scheduler = BackgroundScheduler()

# Initialize Flask for keep-alive (for Replit/UptimeRobot)
app = Flask(__name__)

@app.route("/")
def home():
    return "V. Infinity Bot is running!"

def run_flask():
    app.run(host="0.0.0.0", port=os.environ.get("PORT", 5000))

# --- Database Setup --- #
def init_db():
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            score INTEGER DEFAULT 0,
            streak INTEGER DEFAULT 0,
            level INTEGER DEFAULT 1,
            lifeline_5050 INTEGER DEFAULT 3,
            lifeline_audience INTEGER DEFAULT 3,
            lifeline_phone INTEGER DEFAULT 3,
            current_mode TEXT DEFAULT 'JAMB',
            exam_type TEXT DEFAULT 'JAMB',
            last_quiz_time REAL DEFAULT 0
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS quizzes (
            quiz_id INTEGER PRIMARY KEY AUTOINCREMENT,
            question TEXT,
            options TEXT, -- JSON string of options
            answer TEXT,
            exam_type TEXT,
            difficulty TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS leaderboard (
            user_id INTEGER PRIMARY KEY,
            username TEXT,
            total_score INTEGER DEFAULT 0,
            FOREIGN KEY (user_id) REFERENCES users(user_id)
        )
    """)
    conn.commit()
    conn.close()

# Call database initialization
init_db()

# --- Global State and Utility Functions --- #
user_quiz_state = {}

class QuizState:
    def __init__(self, question, options, answer, exam_type, difficulty):
        self.question = question
        self.options = options # Dictionary of options {key: value}
        self.answer = answer   # Key of the correct answer (e.g., 'B')
        self.exam_type = exam_type
        self.difficulty = difficulty
        self.used_lifelines = [] # List to track lifelines used in the current quiz

def get_user(user_id):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE user_id = ?", (user_id,))
    user_data = cursor.fetchone()
    conn.close()
    return user_data

def create_user(user_id, username):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("INSERT OR IGNORE INTO users (user_id, username) VALUES (?, ?)", (user_id, username))
    cursor.execute("INSERT OR IGNORE INTO leaderboard (user_id, username) VALUES (?, ?)", (user_id, username))
    conn.commit()
    conn.close()

def update_user_score(user_id, score_change):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET score = score + ? WHERE user_id = ?", (score_change, user_id))
    cursor.execute("UPDATE leaderboard SET total_score = total_score + ? WHERE user_id = ?", (score_change, user_id))
    conn.commit()
    conn.close()

def update_user_streak(user_id, reset=False):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    if reset:
        cursor.execute("UPDATE users SET streak = 0 WHERE user_id = ?", (user_id,))
    else:
        cursor.execute("UPDATE users SET streak = streak + 1 WHERE user_id = ?", (user_id,))
    conn.commit()
    conn.close()

def get_leaderboard():
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute("SELECT username, total_score FROM leaderboard ORDER BY total_score DESC LIMIT 10")
    leaderboard_data = cursor.fetchall()
    conn.close()
    return leaderboard_data

# --- Gemini AI Integration for Quiz Generation and DevAI def generate_quiz_question(exam_type="JAMB", difficulty="medium"):
    prompt = f"""Generate a multiple-choice question suitable for a {exam_type} exam, difficulty: {difficulty}. Provide 4 options (A, B, C, D) and clearly indicate the correct answer. The question should be relevant to Nigerian students.\n\nExample Format:\nQuestion: What is the capital of Nigeria?\nA. Lagos\nB. Abuja\nC. Kano\nD. Ibadan\nAnswer: B\n"""
    try:
        chat_completion = groq_client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": prompt,
                }
            ],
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
        if not question_line: raise ValueError("Question line not found")
        question = question_line.replace('Question:', '').strip()
        
        options_lines = [line for line in text.split('\n') if line.startswith(('A.', 'B.', 'C.', 'D.'))]
        if len(options_lines) != 4: raise ValueError("Expected 4 options, got less.")
        options = {line.split('.')[0]: line.split('.', 1)[1].strip() for line in options_lines}
        
        answer_line = next((line for line in text.split('\n') if line.startswith('Answer:')), None)
        if not answer_line: raise ValueError("Answer line not found")
        answer = answer_line.replace('Answer:', '').strip()
        
        return {'question': question, 'options': options, 'answer': answer}
    except Exception as e:
        logging.error(f"Error generating quiz question with Groq: {e}")
        return None

def get_ai_response(prompt_text):
    try:
                chat_completion = groq_client.chat.completions.create(
            messages=[
                {
                    "role": "user",
                    "content": prompt_text,
                }
            ],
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

# --- Telegram Bot Handlers --- #

@bot.message_handler(commands=['start', 'help'])
def send_welcome(message):
    create_user(message.from_user.id, message.from_user.username)
    bot.reply_to(message, """
Welcome to V. Infinity, your ultimate JAMB/Jupeb quiz companion!\n\nHere are the commands:\n
/quiz - Start a new quiz\n
/leaderboard - View top players\n
/streak - Check your current streak\n
/mode - Change your exam mode (JAMB/Jupeb/WAEC/NECO/Subject Masters)\n
/devai - Ask the AI coding assistant\n
/examdna - Analyze your weak topics (coming soon)\n
/help - Show this help message
""")

@bot.message_handler(commands=['quiz'])
def start_quiz(message):
    user_id = message.from_user.id
    user_data = get_user(user_id)
    if not user_data:
        create_user(user_id, message.from_user.username)
        user_data = get_user(user_id)
    
    # user_data is a tuple, current_mode is at index 8
    exam_type = user_data[8] 
    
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
        
        # Add lifeline buttons dynamically based on availability and usage
        # user_data indices: 50:50 (5), audience (6), phone (7)
        if user_data[5] > 0 and '50:50' not in user_quiz_state[user_id].used_lifelines:
            buttons.append(types.InlineKeyboardButton(text=f"50:50 ({user_data[5]})", callback_data="lifeline_5050"))
        if user_data[6] > 0 and 'Ask Audience' not in user_quiz_state[user_id].used_lifelines:
            buttons.append(types.InlineKeyboardButton(text=f"Ask Audience ({user_data[6]})", callback_data="lifeline_audience"))
        if user_data[7] > 0 and 'Phone a Friend' not in user_quiz_state[user_id].used_lifelines:
            buttons.append(types.InlineKeyboardButton(text=f"Phone a Friend ({user_data[7]})", callback_data="lifeline_phone"))

        markup.add(*buttons)
        
        bot.send_message(message.chat.id, f"*Exam Type: {exam_type}*\n\n{question}", reply_markup=markup, parse_mode='Markdown')
    else:
        bot.send_message(message.chat.id, "Sorry, I couldn't generate a quiz question right now. Please try again later.")

@bot.callback_query_handler(func=lambda call: call.data.startswith('answer_'))
def handle_answer_callback(call):
    user_id = call.from_user.id
    if user_id not in user_quiz_state:
        bot.send_message(call.message.chat.id, "Please start a quiz first with /quiz.")
        bot.answer_callback_query(call.id, "No active quiz.")
        return
    
    selected_option_key = call.data.split('_')[1]
    quiz_state = user_quiz_state[user_id]
    
    # Remove lifeline buttons from the message after an answer is given
    bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=None)

    if selected_option_key == quiz_state.answer:
        bot.send_message(call.message.chat.id, "Correct! 🎉")
        update_user_score(user_id, 10) # Award 10 points for correct answer
        update_user_streak(user_id)
    else:
        bot.send_message(call.message.chat.id, f"Wrong! The correct answer was *{quiz_state.answer}. {quiz_state.options[quiz_state.answer]}*. 😔", parse_mode='Markdown')
        update_user_streak(user_id, reset=True)
    
    del user_quiz_state[user_id] # Clear quiz state after answer
    bot.answer_callback_query(call.id, "Answer submitted.")

@bot.callback_query_handler(func=lambda call: call.data.startswith('lifeline_'))
def handle_lifeline_callback(call):
    user_id = call.from_user.id
    if user_id not in user_quiz_state:
        bot.send_message(call.message.chat.id, "Please start a quiz first with /quiz.")
        bot.answer_callback_query(call.id, "No active quiz.")
        return
    
    lifeline_type = call.data.split('_')[1]
    user_data = get_user(user_id)
    quiz_state = user_quiz_state[user_id]

    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()

    response_message = ""
    updated_markup = types.InlineKeyboardMarkup(row_width=2)
    current_buttons = call.message.reply_markup.keyboard if call.message.reply_markup else []
    
    # Flatten the list of lists to get individual buttons
    flat_buttons = [item for sublist in current_buttons for item in sublist]

    if lifeline_type == '5050':
        if user_data[5] > 0 and '50:50' not in quiz_state.used_lifelines:
            cursor.execute('UPDATE users SET lifeline_5050 = lifeline_5050 - 1 WHERE user_id = ?', (user_id,))
            quiz_state.used_lifelines.append('50:50')
            
            incorrect_options = [k for k in quiz_state.options if k != quiz_state.answer]
            options_to_remove = random.sample(incorrect_options, min(2, len(incorrect_options))) # Ensure not to remove more than available
            
            remaining_options_keys = [k for k in quiz_state.options if k not in options_to_remove]
            
            new_buttons = []
            for btn in flat_buttons:
                if btn.callback_data.startswith('answer_'):
                    option_key = btn.callback_data.split('_')[1]
                    if option_key in remaining_options_keys:
                        new_buttons.append(btn)
                elif btn.callback_data != 'lifeline_5050': # Keep other lifelines if not used
                    new_buttons.append(btn)
            
            updated_markup.add(*new_buttons)
            
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=updated_markup)
            response_message = "Two incorrect options have been removed!"
            bot.answer_callback_query(call.id, "50:50 lifeline used!")
        else:
            response_message = "You don't have any 50:50 lifelines left or have already used it for this quiz."
            bot.answer_callback_query(call.id, response_message)
    elif lifeline_type == 'audience':
        if user_data[6] > 0 and 'Ask Audience' not in quiz_state.used_lifelines:
            cursor.execute('UPDATE users SET lifeline_audience = lifeline_audience - 1 WHERE user_id = ?', (user_id,))
            quiz_state.used_lifelines.append('Ask Audience')
            
            # Simulate audience poll
            audience_votes = {k: 0 for k in quiz_state.options}
            total_votes = 100
            
            # Give more weight to the correct answer
            audience_votes[quiz_state.answer] = random.randint(44, 60) # Higher chance for correct answer
            remaining_votes = total_votes - audience_votes[quiz_state.answer]
            
            other_options = [k for k in quiz_state.options if k != quiz_state.answer]
            if other_options:
                # Distribute remaining votes among other options, ensuring sum is 100
                votes_distribution = [random.randint(1, remaining_votes) for _ in range(len(other_options))]
                total_dist_votes = sum(votes_distribution)
                
                for i, opt in enumerate(other_options):
                    audience_votes[opt] = int(remaining_votes * (votes_distribution[i] / total_dist_votes))
                
                # Adjust for any rounding errors to make total exactly 100
                current_total = sum(audience_votes.values())
                diff = total_votes - current_total
                if diff != 0:
                    # Add/subtract difference to a random option
                    audience_votes[random.choice(list(audience_votes.keys()))] += diff

            poll_results = "Audience Poll Results:\n"
            for opt_key in sorted(audience_votes.keys()): # Sort for consistent display
                poll_results += f"{opt_key}. {quiz_state.options[opt_key]}: {audience_votes[opt_key]}%\n"
            response_message = poll_results

            # Remove the used lifeline button
            new_buttons = [btn for btn in flat_buttons if btn.callback_data != 'lifeline_audience']
            updated_markup.add(*new_buttons)
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=updated_markup)
            bot.answer_callback_query(call.id, "Ask Audience lifeline used!")
        else:
            response_message = "You don't have any Ask Audience lifelines left or have already used it for this quiz."
            bot.answer_callback_query(call.id, response_message)
    elif lifeline_type == 'phone':
        if user_data[7] > 0 and 'Phone a Friend' not in quiz_state.used_lifelines:
            cursor.execute('UPDATE users SET lifeline_phone = lifeline_phone - 1 WHERE user_id = ?', (user_id,))
            quiz_state.used_lifelines.append('Phone a Friend')
            
            # Simulate phone a friend - give a hint or the answer
            if random.random() < 0.75: # 75% chance to give correct answer
                response_message = f"Your friend thinks the answer is *{quiz_state.answer}. {quiz_state.options[quiz_state.answer]}*."
            else:
                # 25% chance to give a wrong but plausible answer or be unsure
                incorrect_options = [k for k in quiz_state.options if k != quiz_state.answer]
                if incorrect_options:
                    hint_option = random.choice(incorrect_options)
                    response_message = f"Your friend is unsure, but suggests *{hint_option}. {quiz_state.options[hint_option]}*."
                else:
                    response_message = "Your friend is stumped!"
            
            # Remove the used lifeline button
            new_buttons = [btn for btn in flat_buttons if btn.callback_data != 'lifeline_phone']
            updated_markup.add(*new_buttons)
            bot.edit_message_reply_markup(call.message.chat.id, call.message.message_id, reply_markup=updated_markup)
            bot.answer_callback_query(call.id, "Phone a Friend lifeline used!")
        else:
            response_message = "You don't have any Phone a Friend lifelines left or have already used it for this quiz."
            bot.answer_callback_query(call.id, response_message)
    
    conn.commit()
    conn.close()
    bot.send_message(call.message.chat.id, response_message, parse_mode='Markdown')

@bot.message_handler(commands=['leaderboard'])
def show_leaderboard(message):
    leaderboard_data = get_leaderboard()
    if leaderboard_data:
        response = "🏆 *Leaderboard* 🏆\n"
        for i, (username, score) in enumerate(leaderboard_data):
            response += f"{i+1}. {username} - {score} points\n"
    else:
        response = "No one is on the leaderboard yet. Start playing!"
    bot.send_message(message.chat.id, response, parse_mode='Markdown')

@bot.message_handler(commands=['streak'])
def show_streak(message):
    user_id = message.from_user.id
    user_data = get_user(user_id)
    if user_data:
        streak = user_data[3] # streak column
        bot.send_message(message.chat.id, f"Your current streak is: *{streak}* 🔥", parse_mode='Markdown')
    else:
        bot.send_message(message.chat.id, "You haven't started playing yet. Use /start to begin!")

@bot.message_handler(commands=['mode'])
def set_mode(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    btn_jamb = types.InlineKeyboardButton("JAMB Mode", callback_data="setmode_JAMB")
    btn_jupeb = types.InlineKeyboardButton("Jupeb Mode", callback_data="setmode_Jupeb")
    btn_waec = types.InlineKeyboardButton("WAEC/NECO Mode", callback_data="setmode_WAEC/NECO")
    btn_subject = types.InlineKeyboardButton("Subject Masters Mode", callback_data="setmode_Subject Masters")
    markup.add(btn_jamb, btn_jupeb, btn_waec, btn_subject)
    bot.send_message(message.chat.id, "Choose your exam mode:", reply_markup=markup)

@bot.callback_query_handler(func=lambda call: call.data.startswith('setmode_'))
def handle_setmode_callback(call):
    user_id = call.from_user.id
    new_mode = call.data.split('_')[1]
    
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute('UPDATE users SET current_mode = ?, exam_type = ? WHERE user_id = ?', (new_mode, new_mode, user_id))
    conn.commit()
    conn.close()
    
    bot.send_message(call.message.chat.id, f"Your exam mode has been set to *{new_mode}*!", parse_mode='Markdown')
    bot.answer_callback_query(call.id, f"Mode set to {new_mode}.")

# State for DevAI mode
devai_active_users = set()

@bot.message_handler(commands=['devai'])
def dev_ai_mode(message):
    user_id = message.from_user.id
    devai_active_users.add(user_id)
    bot.send_message(message.chat.id, "Hello! I'm your DevAI coding assistant. Ask me any Python question, or send me code to fix/generate. Type 'exit' to leave DevAI mode.")

@bot.message_handler(func=lambda message: message.from_user.id in devai_active_users and message.text.lower() != 'exit')
def handle_dev_ai_query(message):
    user_id = message.from_user.id
    query = message.text
    
    prompt = f"As a Python coding assistant, answer the following question or provide code: {query}"
    response_text = get_gemini_response(prompt)
    bot.send_message(user_id, response_text)

@bot.message_handler(func=lambda message: message.from_user.id in devai_active_users and message.text.lower() == 'exit')
def exit_dev_ai_mode(message):
    user_id = message.from_user.id
    devai_active_users.remove(user_id)
    bot.send_message(user_id, "Exiting DevAI mode. Type /devai to re-enter.")

@bot.message_handler(commands=['examdna'])
def exam_dna(message):
    bot.send_message(message.chat.id, "Exam DNA (weak topic analysis) is under development and will be available soon! This feature will use AI to analyze your quiz performance and suggest areas for improvement.")

# --- Admin Commands --- #
def is_admin(user_id):
    return user_id == ADMIN_ID

@bot.message_handler(commands=['announce'], func=lambda message: is_admin(message.from_user.id))
def admin_announce(message):
    bot.send_message(message.chat.id, "Admin: What is your announcement? (This will be sent to the group chat)")
    bot.register_next_step_handler(message, process_announcement)

def process_announcement(message):
    announcement_text = message.text
    try:
        bot.send_message(GROUP_CHAT_ID, f"📢 *Announcement from Admin:*\n\n{announcement_text}", parse_mode='Markdown')
        bot.send_message(message.chat.id, "Announcement sent to the group chat.")
    except Exception as e:
        logging.error(f"Error sending announcement: {e}")
        bot.send_message(message.chat.id, "Failed to send announcement. Check logs for details.")

@bot.message_handler(commands=['note'], func=lambda message: is_admin(message.from_user.id))
def admin_note(message):
    bot.send_message(message.chat.id, "Admin: What note do you want to save? (This will be logged internally)")
    bot.register_next_step_handler(message, process_note)

def process_note(message):
    note_text = message.text
    logging.info(f"Admin Note from {message.from_user.username} ({message.from_user.id}): {note_text}")
    bot.send_message(message.chat.id, "Note saved internally.")

@bot.message_handler(commands=['stats'], func=lambda message: is_admin(message.from_user.id))
def admin_stats(message):
    conn = sqlite3.connect(DATABASE_NAME)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM users')
    total_users = cursor.fetchone()[0]
    cursor.execute('SELECT SUM(total_score) FROM leaderboard')
    total_score_sum = cursor.fetchone()[0] or 0
    conn.close()
    
    stats_message = f"*Bot Statistics:*\n"
    stats_message += f"Total Registered Users: {total_users}\n"
    stats_message += f"Total Points Awarded: {total_score_sum}\n"
    # Future: Add more stats like active quizzes, lifeline usage, etc.
    bot.send_message(message.chat.id, stats_message, parse_mode='Markdown')

@bot.message_handler(commands=['broadcast'], func=lambda message: is_admin(message.from_user.id))
def admin_broadcast(message):
    bot.send_message(message.chat.id, "Admin: What message do you want to broadcast to all users?")
    bot.register_next_step_handler(message, process_broadcast)

def process_broadcast(message):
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
            time.sleep(0.1) # Avoid hitting Telegram API limits
        except Exception as e:
            logging.error(f"Failed to send broadcast to user {user_id}: {e}")
            failed_count += 1
    
    bot.send_message(message.chat.id, f"Broadcast complete. Sent to {sent_count} users, failed for {failed_count} users.")

# --- APScheduler for Quiz Schedule --- #
def send_scheduled_quiz():
    logging.info("Sending scheduled quiz to group chat.")
    quiz_data = generate_quiz_question(exam_type='JAMB') # Default to JAMB for scheduled quizzes
    if quiz_data:
        question = quiz_data['question']
        options = quiz_data['options']
        answer = quiz_data['answer']
        
        # For scheduled quizzes in a group, we'll send the question and options.
        # Users can then use /quiz in private chat or a dedicated command to answer.
        # A more advanced implementation would involve tracking group quiz state and answers.
        
        markup = types.InlineKeyboardMarkup(row_width=2)
        buttons = []
        for key, value in options.items():
            # For scheduled quizzes, answers are not directly handled via callback_query on the group message
            # This is a simplified approach. A full implementation would need to store the quiz_id
            # and allow users to submit answers via a separate command or private message.
            buttons.append(types.InlineKeyboardButton(text=f"{key}. {value}", callback_data=f"ignore_scheduled_answer"))
        markup.add(*buttons)

        bot.send_message(GROUP_CHAT_ID, f"*Time for 'Who Wants to Be a JAMB Millionaire?'!*\n\n{question}\n\n_To answer, start a private quiz with /quiz!_", reply_markup=markup, parse_mode='Markdown')
    else:
        bot.send_message(GROUP_CHAT_ID, "Sorry, I couldn't generate a scheduled quiz question right now.")

# Schedule the quizzes (times are in Africa/Lagos timezone)
scheduler.add_job(send_scheduled_quiz, 'cron', day_of_week='mon-fri', hour=16, minute=0, timezone='Africa/Lagos', id='weekday_quiz') # 4 PM Mon-Fri
scheduler.add_job(send_scheduled_quiz, 'cron', day_of_week='sat', hour=12, minute=0, end_hour=16, timezone='Africa/Lagos', id='saturday_quiz') # 12 PM - 4 PM Sat
scheduler.add_job(send_scheduled_quiz, 'cron', day_of_week='sun', hour=21, minute=0, end_hour=24, timezone='Africa/Lagos', id='sunday_quiz') # 9 PM - 12 AM Sun

scheduler.start()

# --- Main Bot Polling --- #
def run_bot():
    logging.info("Bot polling started...")
    bot.infinity_polling()

if __name__ == '__main__':
    # Run Flask in a separate thread for keep-alive
    flask_thread = threading.Thread(target=run_flask)
    flask_thread.daemon = True # Allow main program to exit even if thread is running
    flask_thread.start()
    
    # Run Telegram bot polling in the main thread
    run_bot()

# --- Future-Ready (V.6000) Considerations --- #
# Quiz Wars: Implement a separate game mode where users can challenge each other.
# Sponsorships: Integrate a system for displaying sponsored messages or questions.
# Data Dashboard: Develop a web interface to visualize user statistics and quiz performance.
# Franchise Capability: Design the database and bot logic to support multiple independent instances or 'franchises'.
# Rewards System: Further develop the rewards system for airtime, badges, and voice shoutouts, potentially integrating with external APIs.
# Exam DNA: Enhance weak topic analysis by storing user performance on specific topics/subjects and providing tailored study recommendations.
# Voice of the Day/Study Tips: Use Gemini to generate daily motivational messages or study tips and schedule their delivery.

