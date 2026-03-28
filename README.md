# V. Infinity: Telegram Quiz Bot System

**By Tomori | For Nigerian Students | Powered by AI**

V. Infinity is a comprehensive Telegram quiz bot system designed to help Nigerian students prepare for various examinations like JAMB, Jupeb, WAEC/NECO, and Subject Masters. It leverages Groq API for dynamic question generation, offers interactive lifelines, tracks user performance, and includes administrative controls, all within a robust and scalable architecture.

## Features

### 1. ExamHero Bot Core Engine
- **AI-Powered Question Generation**: Utilizes Groq API to automatically generate JAMB, Jupeb, WAEC/NECO, and Subject Masters questions.
- **Interactive Lifelines**: Players can use 50:50, Ask Audience, and Phone a Friend lifelines during quizzes.
- **Player Progression**: Tracks streaks, levels, and maintains a global leaderboard.
- **Reward System**: Designed to reward top players with airtime, badges, and voice shoutouts (future integration).
- **24/7 Operation**: Built for continuous operation, ideal for deployment on platforms like Replit with UptimeRobot.

### 2. The Schedule
Quizzes run like a live show using `APScheduler`:
- **Monday–Friday**: 4 PM WAT — "Who Wants to Be a JAMB Millionaire?"
- **Saturday**: 12 PM – 4 PM WAT
- **Sunday**: 9 PM – 12 AM WAT

### 3. Best Brain Academy — Dual Mode
- **JAMB Mode**: For Unified Tertiary Matriculation Examination (UTME) preparation.
- **Jupeb Mode**: For advanced level examination preparation.
- **WAEC/NECO Mode**: For West African Examinations Council and National Examinations Council preparation.
- **Subject Masters Mode**: For specialized subject-focused quizzes.

### 4. V. Infinity Ecosystem
Supports multiple examination types from a single codebase:
- JAMB
- Jupeb
- WAEC/NECO
- Subject Masters

### 5. DevAI – Coding Sidekick
A built-in AI development assistant mode that can:
- Answer Python programming questions.
- Fix errors in provided code snippets.
- Generate new code snippets based on descriptions.

### 6. AI Studio – The Brain Center
Groq API powers several key functionalities:
- **Auto-Quiz Generation**: Creates diverse and relevant quiz questions.
- **Exam DNA (Future)**: Analyzes weak topics based on user performance.
- **Voice of the Day Scripts (Future)**: Generates motivational messages.
- **Study Tips (Future)**: Provides personalized study advice.

### 7. Admin Control Layer
Admin-only commands for bot management:
- `/announce`: Send a broadcast announcement to the main group chat.
- `/note`: Log an internal note for administrative purposes.
- `/stats`: View bot usage statistics (total users, total points awarded).
- `/broadcast`: Send a message to all registered users.

### 8. Future-Ready (V.6000)
The codebase is structured for future expansion, including:
- **Quiz Wars**: Player-vs-player quiz challenges.
- **Sponsorships**: Integration for sponsored content.
- **Data Dashboard**: A web-based interface for detailed analytics.
- **Franchise Capability**: Support for deploying multiple independent instances of the bot.

## Tech Stack
- **Python 3.x**
- **pyTelegramBotAPI (`telebot`)**: For Telegram Bot API interaction.
- **`groq`**: Python SDK for Groq API.
- **`APScheduler`**: For scheduling recurring tasks (e.g., daily quizzes).
- **`SQLite`**: Lightweight database for storing user data, scores, and quiz history.
- **`Flask`**: A micro-web framework used for keeping the bot alive on platforms like Replit.

## Installation and Setup

### Prerequisites
1.  **Python 3.x**: Ensure Python 3 is installed on your system.
2.  **Telegram Bot Token**: Obtain a bot token from BotFather on Telegram.
3.  **Groq API Key**: Get an API key from [Groq](https://console.groq.com/keys).

### Steps

1.  **Clone the repository (or create files manually)**:
    ```bash
    git clone <repository_url> # If applicable
    cd v_infinity_bot
    ```
    If you are setting up manually, ensure `v_infinity_bot.py`, `requirements.txt`, and `README.md` are in the same directory.

2.  **Install dependencies**:
    ```bash
    pip install -r requirements.txt
    ```
    Or, if using `uv`:
    ```bash
    uv pip install --system -r requirements.txt
    ```

3.  **Set Environment Variables**:
    The bot requires the following environment variables to be set:
    -   `TELEGRAM_BOT_TOKEN`: Your Telegram bot token.
    -   `GROQ_API_KEY`: Your Groq API key.
    -   `PORT`: (Optional, default 5000) The port for the Flask keep-alive server. Required for platforms like Replit.

    You can set these in your shell:
    ```bash
    export TELEGRAM_BOT_TOKEN="YOUR_TELEGRAM_BOT_TOKEN"
    export GROQ_API_KEY="YOUR_GROQ_API_KEY"
    export PORT=5000 # Optional
    ```
    For deployment platforms like Replit, you would typically set these in the platform's secrets management interface.

4.  **Configure Admin and Group Chat IDs**:
    Open `v_infinity_bot.py` and update the following global variables with your specific IDs:
    ```python
    ADMIN_ID = 6376988539  # Your Telegram User ID
    GROUP_CHAT_ID = -1003818334038 # The ID of your main Telegram group chat for announcements/scheduled quizzes
    ```
    To get your `ADMIN_ID`, forward any message from yourself to the `@userinfobot` on Telegram. To get `GROUP_CHAT_ID`, add `@userinfobot` to your group and it will display the chat ID.

5.  **Run the Bot**:
    ```bash
    python3 v_infinity_bot.py
    ```
    The bot will start polling for updates, and the Flask server will run in a separate thread to keep the application alive.

## Bot Commands

Users can interact with the V. Infinity bot using the following commands:

| Command           | Description                                                               |
| :---------------- | :------------------------------------------------------------------------ |
| `/start`          | Initiates the bot and displays a welcome message.                         |
| `/help`           | Shows a list of available commands and their descriptions.                |
| `/quiz`           | Starts a new quiz based on the user's selected exam mode.                 |
| `/leaderboard`    | Displays the top 10 players by score.                                     |
| `/streak`         | Shows the user's current correct answer streak.                           |
| `/lifeline`       | (Implicitly used via inline buttons during a quiz) Activates a lifeline. |
| `/mode`           | Allows the user to select their preferred exam mode (JAMB, Jupeb, etc.).  |
| `/devai`          | Enters DevAI mode, where users can ask coding questions.                  |
| `/examdna`        | Placeholder for future weak topic analysis feature.                       |

## Admin Commands

These commands are only accessible to the `ADMIN_ID` configured in the script:

| Command         | Description                                                               |
| :-------------- | :------------------------------------------------------------------------ |
| `/announce`     | Sends an announcement message to the configured `GROUP_CHAT_ID`.          |
| `/note`         | Logs an internal note to the bot's console/logs.                          |
| `/stats`        | Displays basic statistics about the bot's usage.                          |
| `/broadcast`    | Sends a message to all users registered with the bot.                     |

## Deployment on Replit (and similar platforms)

To ensure the bot runs 24/7 on platforms like Replit, the Flask server is included. Replit automatically detects and runs Flask applications. You can then use a service like UptimeRobot to ping the Flask app's URL periodically, preventing Replit from shutting down the application due to inactivity.

1.  **Create a new Replit project**: Choose a Python template.
2.  **Copy files**: Upload `v_infinity_bot.py`, `requirements.txt`, and `README.md`.
3.  **Set Secrets**: In Replit's "Secrets" tab, add `TELEGRAM_BOT_TOKEN`, `GROQ_API_KEY`, and `PORT` (e.g., `PORT=8080`).
4.  **Run**: Click the "Run" button. Replit will install dependencies and start the Flask server, which in turn starts the bot.
5.  **UptimeRobot**: Use the URL provided by Replit for your Flask app and configure UptimeRobot to ping it every 5 minutes to keep the bot alive.

## Contributing

Feel free to fork the repository, submit pull requests, or open issues for suggestions and bug reports. Your contributions are welcome!

## License

This project is open-source and available under the MIT License. (Consider adding a LICENSE file if distributing publicly).
