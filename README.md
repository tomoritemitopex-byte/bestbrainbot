# V. Infinity Bot - Upgraded Edition

**A Sophisticated Telegram Quiz Bot for Best Brain Academy JUPEB Preparation**

V. Infinity Bot is an advanced Telegram bot designed specifically for Best Brain Academy's JUPEB Med & Sci track students. It provides comprehensive quiz preparation, study tools, performance analytics, and class management features for Biology, Chemistry, Physics, and Mathematics.

## 🎓 Features Overview

### Core Quiz System

The bot maintains the original quiz functionality while adding significant enhancements:

- **Standard Quiz Mode** (`/quiz`): Start a standard quiz with random questions
- **Subject-Specific Drills** (`/subject`): Choose a subject and topic for focused practice
- **Rapid-Fire Drill** (`/drill`): 5-question rapid-fire drill on any subject
- **Timed Challenge** (`/challenge`): 10-question timed challenge with scoring
- **Lifelines**: 50:50, Ask Audience, and Phone a Friend lifelines (3 of each per user)

### JUPEB-Specific Subject System

The bot supports the four core JUPEB Med & Sci subjects with topic-level organization:

| Subject | Topics |
|---------|--------|
| **Biology** | Genetics, Ecology, Cell Biology, Evolution, Physiology |
| **Chemistry** | Organic Chemistry, Inorganic Chemistry, Physical Chemistry, Analytical Chemistry |
| **Physics** | Mechanics, Waves, Electricity, Magnetism, Thermodynamics |
| **Mathematics** | Calculus, Algebra, Trigonometry, Geometry, Statistics |

Users can select specific subjects and topics for targeted practice through the `/subject` command.

### Batch System

Students are organized into Batch A and Batch B, mirroring the school's real structure:

- **Registration** (`/register`): Register with name, batch, and preferred subjects
- **Batch Switching** (`/batch`): Switch between Batch A and Batch B
- **Batch Leaderboards**: Separate leaderboards for each batch
- **Batch Challenges**: Weekly quiz wars between batches with score tracking

### Practical Lab Features

- **Practical Schedule** (`/practical`): View upcoming practical sessions
- **Admin Scheduling** (`/setpractical`): Admin can schedule practicals with date, subject, and details
- **Auto-Reminders**: Automatic reminders sent 24 hours before scheduled practicals
- **Practical Tips**: AI-generated practical tips for each subject

### Study Tools

- **Topic Explanation** (`/explain <topic>`): AI-powered detailed explanations of any topic
- **Key Formulas** (`/formula`): Subject-specific formula sheets
- **Past Questions** (`/pastquestion`): Generate past-question-style problems
- **Daily Study Tips** (`/studytip`): AI-generated actionable study tips
- **Motivational Quotes** (`/motivation`): Daily motivational messages

### Student Engagement

- **Anonymous Questions** (`/anonymous <question>`): Ask questions anonymously in the group
- **Countdown Timer** (`/countdown`): Days remaining until JUPEB exam (June 15, 2026)
- **Daily Motivation**: Automatic motivation message at 7 AM WAT
- **Daily Study Tips**: Automatic study tip at 2 PM WAT

### Performance & Analytics

- **Performance Report** (`/report`): Breakdown of performance by subject
- **Weak Spot Analysis** (`/weakspot`): AI analysis of weak topics with personalized recommendations
- **Progress Tracker** (`/progress`): Visual text-based progress visualization
- **Quiz History**: Detailed tracking of all quiz attempts

### Class Management (Admin)

- **Class Scheduling** (`/setschedule`): Set class schedules with day, time, subject, and location
- **View Schedule** (`/schedule`): View all scheduled classes
- **Attendance Marking** (`/attendance`): Mark student attendance
- **Fee Reminders** (`/feereminder`): Send fee payment reminders to the group
- **Pin Messages** (`/pin`): Pin important information in the group

### Automated Features (APScheduler)

The bot runs automated tasks on a schedule (all times in WAT - Africa/Lagos timezone):

| Task | Schedule | Description |
|------|----------|-------------|
| Daily Motivation | 7:00 AM | Motivational message for the day |
| Daily Study Tip | 2:00 PM | Actionable study tip |
| Weekday Quiz | Mon-Fri 4:00 PM | Quiz session during weekdays |
| Saturday Quiz | Sat 12:00 PM, 2:00 PM, 4:00 PM | Multiple quiz sessions on Saturday |
| Sunday Quiz | Sun 9:00 PM, 11:00 PM | Quiz sessions on Sunday |
| Weekly Leaderboard | Sun 8:00 PM | Batch A vs Batch B leaderboard summary |
| Practical Reminders | Daily 9:00 AM | Reminders for practicals scheduled for tomorrow |

### Admin Commands

Admin-only commands (Admin ID: 6376988539):

| Command | Description |
|---------|-------------|
| `/setpractical <date> <subject> <details>` | Schedule a practical session |
| `/setschedule <day> <time> <subject> <location>` | Schedule a class |
| `/schedule` | View all scheduled classes |
| `/feereminder` | Send fee reminder to group |
| `/attendance` | Mark attendance (framework ready) |
| `/pin` | Pin a message in the group |
| `/stats` | View bot statistics |
| `/broadcast` | Send message to all users |

## 📊 Database Schema

The bot uses SQLite with the following tables:

### Core Tables

- **users**: User profiles with batch, subjects, scores, and lifelines
- **quizzes**: Quiz questions with options, answers, subject, and topic
- **leaderboard**: Global leaderboard tracking
- **quiz_history**: Detailed quiz attempt history for analytics

### Subject Management

- **subjects**: Available subjects (Biology, Chemistry, Physics, Mathematics)
- **topics**: Topics within each subject

### Class & Practical Management

- **class_schedule**: Regular class schedules
- **practical_schedule**: Practical session schedules
- **attendance**: Student attendance records

### Competition & Engagement

- **batch_scores**: Batch challenge scores
- **anonymous_questions**: Anonymous questions before forwarding to group

## 🚀 Getting Started

### Installation

1. Clone or download the bot files
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Ensure you have the following configured:
   - **Bot Token**: `your_telegram_bot_token_here`
   - **Groq API Key**: `your_groq_api_key_here`
   - **Admin ID**: `6376988539`
   - **Group Chat ID**: `-1003818334038`

### Running the Bot

```bash
python v_infinity_bot.py
```

The bot will:
1. Initialize the SQLite database with all required tables
2. Start the Flask keep-alive server on port 5000
3. Begin polling for Telegram messages
4. Start APScheduler for automated tasks

### First Time Setup

When the bot starts for the first time, it automatically:
- Creates all database tables
- Populates subjects (Biology, Chemistry, Physics, Mathematics)
- Populates default topics for each subject

## 📱 User Commands Reference

### Getting Started

| Command | Description |
|---------|-------------|
| `/start` | Welcome message with quick action buttons |
| `/register` | Register with name, batch, and subjects |
| `/help` | Show help menu with all commands |

### Quiz & Learning

| Command | Description |
|---------|-------------|
| `/quiz` | Start a standard quiz |
| `/subject` | Choose subject for drills |
| `/drill` | 5-question rapid-fire drill |
| `/challenge` | 10-question timed challenge |
| `/explain <topic>` | Get AI explanation of a topic |
| `/formula` | View key formulas for a subject |
| `/pastquestion` | Practice past-question-style problems |
| `/studytip` | Get daily study tip |

### Engagement & Motivation

| Command | Description |
|---------|-------------|
| `/motivation` | Get motivational quote |
| `/countdown` | Days to JUPEB exam |
| `/anonymous <question>` | Ask question anonymously |

### Performance & Progress

| Command | Description |
|---------|-------------|
| `/report` | Performance breakdown by subject |
| `/weakspot` | Analyze weak topics and get recommendations |
| `/progress` | Visual progress tracker |
| `/leaderboard` | View global leaderboard |

### Account Management

| Command | Description |
|---------|-------------|
| `/batch` | Switch between Batch A and B |
| `/practical` | View upcoming practicals |

## 🏗️ Architecture

### Technology Stack

- **Telegram Bot API**: `pyTelegramBotAPI` for bot communication
- **AI Integration**: Groq API with Llama 3 8B model for content generation
- **Scheduling**: APScheduler for automated tasks
- **Database**: SQLite for persistent data storage
- **Web Server**: Flask for keep-alive functionality
- **Timezone**: Africa/Lagos (WAT) for all scheduled tasks

### Key Components

1. **Bot Handler**: Manages all Telegram message and callback handlers
2. **Database Layer**: SQLite operations for user data, quizzes, and analytics
3. **AI Integration**: Groq API calls for quiz generation and explanations
4. **Scheduler**: APScheduler for automated messages and reminders
5. **Flask Server**: Keeps the bot alive on hosting platforms

## 🔐 Security & Privacy

- Admin-only commands are restricted to the configured Admin ID
- Anonymous questions are forwarded without revealing the sender's identity
- User data is stored locally in SQLite
- Lifelines are tracked per user to prevent abuse
- Attendance and fee reminders are sent to the group, not individual DMs

## 📈 Performance Metrics

The bot tracks:

- **User Scores**: Points earned from correct answers
- **Streaks**: Consecutive correct answers
- **Quiz History**: All quiz attempts with timestamps
- **Subject Performance**: Accuracy by subject
- **Weak Spots**: Topics with low accuracy
- **Batch Scores**: Competition between batches
- **Attendance**: Class attendance records

## 🔧 Configuration

Key configuration variables in `v_infinity_bot.py`:

```python
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
GROQ_API_KEY = "your_groq_api_key_here"
ADMIN_ID = 6376988539
GROUP_CHAT_ID = -1003818334038
JUPEB_EXAM_DATE = datetime(2026, 6, 15)
WAT = pytz.timezone('Africa/Lagos')
```

## 🐛 Troubleshooting

### Bot Not Responding

1. Check that the bot token is correct
2. Verify internet connection
3. Check Flask server is running on port 5000
4. Review logs for error messages

### Database Issues

1. Ensure `v_infinity.db` is writable
2. Check disk space availability
3. Restart the bot to reinitialize database

### Groq API Errors

1. Verify Groq API key is valid
2. Check API rate limits
3. Ensure internet connection is stable

## 📝 Logging

The bot logs all activities to console with timestamps. Log levels:

- **INFO**: Normal operations, scheduled tasks, user actions
- **ERROR**: API failures, database errors, message sending failures

## 🚀 Future Enhancements

Potential features for future versions:

- Video explanation support
- Voice message quizzes
- Collaborative study groups
- Real-time quiz competitions
- Mobile app integration
- Advanced analytics dashboard
- Spaced repetition algorithm
- Custom question creation by teachers

## 📞 Support

For issues or feature requests, contact the admin or review the bot logs for detailed error information.

## 📄 License

This bot is developed for Best Brain Academy JUPEB preparation. All rights reserved.

---

**Version**: 2.0 (Upgraded Edition)  
**Last Updated**: March 2026  
**Developed for**: Best Brain Academy, Lagos, Nigeria
