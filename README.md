# Expense Tracker Telegram Bot

A simple Telegram bot that helps you track your daily expenses, set a monthly budget, get spending summaries, and export your data to a CSV file.

Built with **Python**, **python-telegram-bot**, and **SQLite**.

## Features

- Log expenses in seconds, with a category picker (inline buttons)
- Daily, weekly, and monthly summaries grouped by category
- Monthly budget with automatic alerts at 80% and when exceeded
- Export all your expenses to a Excel file that opens in Excel
- Undo your last entry
- Each user's data is stored separately

## Commands

| Command | Description |
|---|---|
| `/start` | Show the help message |
| `/add 500` | Save an expense, then pick a category with buttons |
| `/add 500 food` | Save an expense directly with a category |
| `/today` | Today's summary |
| `/week` | Summary of the last 7 days |
| `/month` | Summary of the last 30 days |
| `/budget 30000` | Set your monthly budget |
| `/budget` | See how much of your budget you've used |
| `/export` | Receive all your expenses as a Excel file |
| `/undo` | Delete your last entry |

## Setup

### 1. Clone the project

```bash
git clone https://github.com/moundirbens11-design/expense-bot.git
cd expense-bot
```

### 2. Create a virtual environment and install dependencies

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # macOS / Linux
pip install -r requirements.txt
```

### 3. Create your bot on Telegram

1. Open Telegram and talk to [@BotFather](https://t.me/BotFather).
2. Send `/newbot` and follow the steps.
3. Copy the token BotFather gives you.

### 4. Add your token

Create a file named `.env` in the project folder (see `.env.example`):

```
BOT_TOKEN=your_token_here
```

Never share this token or commit it to GitHub.

### 5. Run the bot

```bash
python bot.py
```

When you see `Bot is running...`, open your bot in Telegram and send `/start`.

## Project structure

```
expense-bot/
├── bot.py             # The whole bot
├── requirements.txt   # Python dependencies
├── .env.example       # Example environment file
└── .gitignore         # Keeps secrets and local data out of Git
```

## Tech stack

- Python 3.10+
- [python-telegram-bot](https://python-telegram-bot.org/)
- SQLite (built into Python)
- python-dotenv

## Possible improvements

- Weekly report sent automatically
- Charts of spending by category
- Multi-currency support
- Deployment on a cloud host so the bot runs 24/7

## Contact

Available for freelance work on Telegram bots and Python automation.
Contact me on Upwork: https://www.upwork.com/freelancers/~01ab439e7814020deb
