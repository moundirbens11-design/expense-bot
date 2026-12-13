import io
import os
import sqlite3
from datetime import datetime, timedelta

from dotenv import load_dotenv
from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
)

load_dotenv()
TOKEN = os.getenv("BOT_TOKEN")

CATEGORIES = [
    ("🍔 Food", "food"),
    ("🚌 Transport", "transport"),
    ("💡 Bills", "bills"),
    ("🏥 Health", "health"),
    ("🛍 Shopping", "shopping"),
    ("📦 Other", "other"),
]

db = sqlite3.connect("expenses.db", check_same_thread=False)
db.execute(
    """CREATE TABLE IF NOT EXISTS expenses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER,
        amount REAL,
        category TEXT,
        created_at TEXT
    )"""
)
db.execute(
    """CREATE TABLE IF NOT EXISTS budgets (
        user_id INTEGER PRIMARY KEY,
        amount REAL
    )"""
)
db.commit()


# ---------- helpers ----------

def category_keyboard(amount: float) -> InlineKeyboardMarkup:
    buttons = [
        InlineKeyboardButton(label, callback_data=f"cat:{amount}:{key}")
        for label, key in CATEGORIES
    ]
    rows = [buttons[i : i + 2] for i in range(0, len(buttons), 2)]
    rows.append([InlineKeyboardButton("❌ Cancel", callback_data="cancel")])
    return InlineKeyboardMarkup(rows)


def month_total(user_id: int) -> float:
    start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    row = db.execute(
        "SELECT COALESCE(SUM(amount), 0) FROM expenses WHERE user_id = ? AND created_at >= ?",
        (user_id, start.isoformat()),
    ).fetchone()
    return row[0]


def budget_alert(user_id: int) -> str:
    row = db.execute("SELECT amount FROM budgets WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        return ""
    budget = row[0]
    total = month_total(user_id)
    if total > budget:
        return f"\n\n🚨 Over budget! {total:g} / {budget:g} this month"
    if total >= 0.8 * budget:
        return f"\n\n⚠️ You've used {total / budget * 100:.0f}% of your monthly budget ({total:g} / {budget:g})"
    return ""


def save_expense(user_id: int, amount: float, category: str) -> str:
    db.execute(
        "INSERT INTO expenses (user_id, amount, category, created_at) VALUES (?, ?, ?, ?)",
        (user_id, amount, category, datetime.now().isoformat()),
    )
    db.commit()
    return f"Saved: {amount:g} on {category}" + budget_alert(user_id)


def style_header(ws, columns: int):
    fill = PatternFill("solid", start_color="1F4E78")
    for col in range(1, columns + 1):
        cell = ws.cell(row=1, column=col)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = fill
        cell.alignment = Alignment(horizontal="center", vertical="center")
    ws.row_dimensions[1].height = 22


def build_workbook(rows, summary) -> io.BytesIO:
    wb = Workbook()

    # Sheet 1: all expenses
    ws = wb.active
    ws.title = "Expenses"
    ws.append(["Date", "Category", "Amount"])
    total = 0
    for created_at, category, amount in rows:
        date = datetime.fromisoformat(created_at).replace(microsecond=0)
        ws.append([date, category.title(), amount])
        total += amount
    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        row[0].number_format = "yyyy-mm-dd hh:mm"
        row[2].number_format = "#,##0.00"
    ws.append(["", "Total", total])
    last = ws.max_row
    ws.cell(row=last, column=2).font = Font(bold=True)
    ws.cell(row=last, column=3).font = Font(bold=True)
    ws.cell(row=last, column=3).number_format = "#,##0.00"
    style_header(ws, 3)
    ws.column_dimensions["A"].width = 20
    ws.column_dimensions["B"].width = 18
    ws.column_dimensions["C"].width = 14
    ws.freeze_panes = "A2"
    ws.auto_filter.ref = f"A1:C{last - 1}"

    # Sheet 2: summary by category with a chart
    ws2 = wb.create_sheet("Summary")
    ws2.append(["Category", "Total"])
    for category, amount in summary:
        ws2.append([category.title(), amount])
    for row in ws2.iter_rows(min_row=2, max_row=ws2.max_row):
        row[1].number_format = "#,##0.00"
    style_header(ws2, 2)
    ws2.column_dimensions["A"].width = 20
    ws2.column_dimensions["B"].width = 14

    chart = BarChart()
    chart.type = "col"
    chart.title = "Spending by category"
    chart.legend = None
    chart.height = 8
    chart.width = 14
    data = Reference(ws2, min_col=2, min_row=1, max_row=ws2.max_row)
    cats = Reference(ws2, min_col=1, min_row=2, max_row=ws2.max_row)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    ws2.add_chart(chart, "D2")

    file = io.BytesIO()
    wb.save(file)
    file.seek(0)
    file.name = "expenses.xlsx"
    return file


# ---------- commands ----------

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Hi! I track your expenses.\n\n"
        "/add 500 - save an expense (then pick a category)\n"
        "/add 500 food - save it directly\n"
        "/today - today's summary\n"
        "/week - last 7 days\n"
        "/month - last 30 days\n"
        "/budget 30000 - set your monthly budget\n"
        "/budget - see your budget status\n"
        "/export - get an Excel file\n"
        "/undo - delete your last entry"
    )


async def add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        amount = float(context.args[0])
        if amount <= 0:
            raise ValueError
    except (IndexError, ValueError):
        await update.message.reply_text("Usage: /add 500  or  /add 500 food")
        return

    category = " ".join(context.args[1:]).lower()
    if category:
        await update.message.reply_text(save_expense(update.effective_user.id, amount, category))
    else:
        await update.message.reply_text(
            f"Amount: {amount:g}\nChoose a category:",
            reply_markup=category_keyboard(amount),
        )


async def category_chosen(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    try:
        _, amount, category = query.data.split(":")
        amount = float(amount)
    except ValueError:
        await query.edit_message_text("Something went wrong, please try /add again.")
        return
    text = save_expense(query.from_user.id, amount, category)
    await query.edit_message_text(text)


async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    await query.edit_message_text("Cancelled.")


async def budget(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if context.args:
        try:
            amount = float(context.args[0])
            if amount <= 0:
                raise ValueError
        except ValueError:
            await update.message.reply_text("Usage: /budget 30000")
            return
        db.execute(
            "INSERT OR REPLACE INTO budgets (user_id, amount) VALUES (?, ?)",
            (user_id, amount),
        )
        db.commit()
        await update.message.reply_text(f"Monthly budget set to {amount:g}")
        return

    row = db.execute("SELECT amount FROM budgets WHERE user_id = ?", (user_id,)).fetchone()
    if not row:
        await update.message.reply_text("No budget set yet. Use /budget 30000")
        return
    total = month_total(user_id)
    left = row[0] - total
    status = f"Left: {left:g}" if left >= 0 else f"Over by: {-left:g}"
    await update.message.reply_text(
        f"This month: {total:g} / {row[0]:g}\n{status}"
    )


def make_report(days_back: int, title: str):
    async def handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
        since = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        since -= timedelta(days=days_back)
        rows = db.execute(
            """SELECT category, SUM(amount) FROM expenses
               WHERE user_id = ? AND created_at >= ?
               GROUP BY category ORDER BY SUM(amount) DESC""",
            (update.effective_user.id, since.isoformat()),
        ).fetchall()

        if not rows:
            await update.message.reply_text("No expenses yet for this period.")
            return

        total = sum(amount for _, amount in rows)
        lines = [f"{category}: {amount:g}" for category, amount in rows]
        await update.message.reply_text(f"{title}\n" + "\n".join(lines) + f"\n\nTotal: {total:g}")

    return handler


async def undo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    row = db.execute(
        "SELECT id, amount, category FROM expenses WHERE user_id = ? ORDER BY id DESC LIMIT 1",
        (update.effective_user.id,),
    ).fetchone()
    if not row:
        await update.message.reply_text("Nothing to undo.")
        return
    db.execute("DELETE FROM expenses WHERE id = ?", (row[0],))
    db.commit()
    await update.message.reply_text(f"Deleted: {row[1]:g} on {row[2]}")


async def export(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    rows = db.execute(
        "SELECT created_at, category, amount FROM expenses WHERE user_id = ? ORDER BY created_at",
        (user_id,),
    ).fetchall()
    if not rows:
        await update.message.reply_text("Nothing to export yet.")
        return

    summary = db.execute(
        """SELECT category, SUM(amount) FROM expenses
           WHERE user_id = ? GROUP BY category ORDER BY SUM(amount) DESC""",
        (user_id,),
    ).fetchall()

    await update.message.reply_document(document=build_workbook(rows, summary))


def main():
    app = (
        ApplicationBuilder()
        .token(TOKEN)
        .connect_timeout(30)
        .read_timeout(30)
        .write_timeout(30)
        .pool_timeout(30)
        .build()
    )
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("add", add))
    app.add_handler(CommandHandler("budget", budget))
    app.add_handler(CommandHandler("today", make_report(0, "Today")))
    app.add_handler(CommandHandler("week", make_report(6, "Last 7 days")))
    app.add_handler(CommandHandler("month", make_report(29, "Last 30 days")))
    app.add_handler(CommandHandler("undo", undo))
    app.add_handler(CommandHandler("export", export))
    app.add_handler(CallbackQueryHandler(category_chosen, pattern="^cat:"))
    app.add_handler(CallbackQueryHandler(cancel, pattern="^cancel$"))
    print("Bot is running...")
    app.run_polling(bootstrap_retries=-1)


if __name__ == "__main__":
    main()