import os
import re
import time
import asyncio
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)
from telegram.error import Forbidden, TelegramError
import database
import reader
import matcher
import vision

load_dotenv()
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

# ---------------------------------------------------------------
# Settings from .env
# ---------------------------------------------------------------
raw_ids = os.getenv("ALLOWED_USER_IDS", "")

ALLOWED_IDS = set()
for part in raw_ids.split(","):
    part = part.strip()
    if part.isdigit():
        ALLOWED_IDS.add(int(part))

PUBLIC_MODE = os.getenv("PUBLIC_MODE", "false").strip().lower() == "true"

MAX_BONDS_PER_CHECK = 100

# Photo reading limits (protects the free Gemini quota)
PHOTO_LIMIT_PER_USER = int(os.getenv("PHOTO_LIMIT_PER_USER", "5"))
PHOTO_LIMIT_GLOBAL_PER_DAY = int(os.getenv("PHOTO_LIMIT_GLOBAL_PER_DAY", "200"))

# Kept in memory only. Cleared whenever the bot restarts.
photo_times = {}
global_photo_times = []

RESULT_PATH = "data/result.pdf"
TEMP_PATH = "data/new_result.pdf"
LABEL_PATH = "data/result_info.txt"

NOTICE_TEXT = (
    "A new prize bond draw result has been published.\n"
    "Check your bonds: /check 1234567 7654321\n"
    "or send me a photo of your bond(s).\n"
    "Send /unsubscribe to stop these messages."
)

HELP_PUBLIC = (
    "Prize Bond bot commands:\n"
    "Just type or paste your 7-digit bond numbers - no command needed\n"
    "Send a photo of your bond(s) - I will read the numbers and check them\n"
    "/check 1234567 7654321 - same as typing the numbers (nothing is saved)\n"
    "/result - show which draw result I am using\n"
    "/subscribe - get a message when a new draw result is published\n"
    "/unsubscribe - stop those messages and delete your chat ID\n"
    "/privacy - what I store and what I do not\n"
    "/help - show this message"
)

HELP_ADMIN_EXTRA = (
    "\n\nAdmin commands:\n"
    "/add 1234567 7654321 - save bond number(s)\n"
    "/list - show saved bonds\n"
    "/delete 1234567 - delete bond number(s)\n"
    "/clear - delete ALL saved bonds\n"
    "/check - check the saved bonds\n"
    "/subscribers - show how many people are subscribed\n"
    "/announce - send the new-result notice to subscribers\n"
    "/myid - show your Telegram ID\n"
    "To update the draw result, send the result PDF as a file "
    "with a caption naming the draw."
)

PRIVACY_TEXT = (
    "Privacy:\n"
    "- Bond numbers you send with /check are used only to answer you. I do not save them.\n"
    "- Photos you send are held in memory only while I read them. I do not save them. "
    "To read the numbers, the photo is sent to Google's Gemini service, "
    "which handles it under Google's own terms that I do not control.\n"
    "- To prevent abuse, I count how many photos each person sent recently. "
    "This counter lives in memory only and is cleared whenever the bot restarts.\n"
    "- If you use /subscribe, I store only your Telegram chat ID so I can message you "
    "about new draw results. /unsubscribe deletes it.\n"
    "- Telegram keeps your chat history. The person who runs this bot can technically "
    "see messages sent to it, but the bot does not log or save them.\n"
    "- This bot is unofficial and can make mistakes. Always confirm a win with Bangladesh Bank."
)

BOND_PROMPT = (
    "This image shows one or more Bangladesh prize bonds. "
    "Each bond has a 7-digit number. "
    "List every 7-digit bond number you can see, one per line, with no other text. "
    "Write them using English digits 0-9. "
    "If you cannot read a number clearly, skip it. Do not guess."
)


# ---------------------------------------------------------------
# Errors
# ---------------------------------------------------------------
async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    error = context.error
    print("Bot error:", type(error).__name__, error)

    cause = error.__cause__
    while cause is not None:
        print("  caused by:", type(cause).__name__, cause)
        cause = cause.__cause__


# ---------------------------------------------------------------
# Help text depends on who is asking
# ---------------------------------------------------------------
def help_text_for(update: Update):
    if update.effective_user.id in ALLOWED_IDS:
        return HELP_PUBLIC + HELP_ADMIN_EXTRA

    return HELP_PUBLIC


# ---------------------------------------------------------------
# Permission checks
# ---------------------------------------------------------------
async def is_allowed(update: Update):
    user_id = update.effective_user.id

    if PUBLIC_MODE or user_id in ALLOWED_IDS:
        return True

    await update.message.reply_text(
        "Sorry, this bot is private right now. Send /myid to see your ID."
    )
    return False


async def is_admin(update: Update):
    user_id = update.effective_user.id

    if user_id in ALLOWED_IDS:
        return True

    await update.message.reply_text("This command is only for the bot admin.")
    return False


# ---------------------------------------------------------------
# Photo limits
# ---------------------------------------------------------------
def check_photo_limits(user_id):
    now = time.time()

    global_photo_times[:] = [t for t in global_photo_times if now - t < 86400]
    if len(global_photo_times) >= PHOTO_LIMIT_GLOBAL_PER_DAY:
        return (
            "Photo reading is very busy today. "
            "Please type your numbers instead, for example: /check 1234567 7654321"
        )

    if user_id not in ALLOWED_IDS:
        recent = [t for t in photo_times.get(user_id, []) if now - t < 3600]
        if len(recent) >= PHOTO_LIMIT_PER_USER:
            photo_times[user_id] = recent
            return (
                "You have sent many photos recently. Please wait a while, "
                "or type your numbers, for example: /check 1234567 7654321"
            )
        recent.append(now)
        photo_times[user_id] = recent

    global_photo_times.append(now)
    return None


# ---------------------------------------------------------------
# Helper: which draw is the saved result?
# ---------------------------------------------------------------
def get_result_label():
    try:
        with open(LABEL_PATH, "r", encoding="utf-8") as f:
            label = f.read().strip()
    except FileNotFoundError:
        return "unknown draw (the admin has not set a label)"

    return label or "unknown draw (the admin has not set a label)"


# ---------------------------------------------------------------
# Helper: check a list of bond numbers against the saved result
# ---------------------------------------------------------------
def check_numbers(bonds):
    try:
        numbers = reader.get_prize_numbers(RESULT_PATH)
        prize_map = matcher.build_prize_map(numbers)
    except FileNotFoundError:
        return None, "Result file was not found."
    except ValueError as e:
        return None, f"Could not read the result: {e}"

    results = matcher.check_bonds(bonds, prize_map)
    return [matcher.format_result(r) for r in results], None


# ---------------------------------------------------------------
# Helpers: find numbers in text, send long replies, reply with results
# ---------------------------------------------------------------
def find_bond_numbers(text):
    text = database.to_english_digits(text)
    found = re.findall(r"(?<![0-9])[0-9]{7}(?![0-9])", text)

    numbers = []
    for number in found:
        if number not in numbers:
            numbers.append(number)

    return numbers


async def reply_long(message, text):
    parts = []
    current = ""

    for line in text.split("\n"):
        if len(current) + len(line) + 1 > 4000:
            parts.append(current)
            current = ""
        current += line + "\n"

    if current.strip():
        parts.append(current)

    for part in parts:
        await message.reply_text(part)


async def reply_with_results(update: Update, bonds, invalid=None):
    extra = len(bonds) - MAX_BONDS_PER_CHECK
    if extra > 0:
        bonds = bonds[:MAX_BONDS_PER_CHECK]

    result_lines, problem = await asyncio.to_thread(check_numbers, bonds)

    if problem:
        await update.message.reply_text(problem)
        return

    lines = [f"Checked against: {get_result_label()}", ""]
    lines.extend(result_lines)

    if extra > 0:
        lines.append("")
        lines.append(
            f"Only the first {MAX_BONDS_PER_CHECK} numbers were checked. "
            f"Please send the other {extra} in a new message."
        )

    if invalid:
        lines.append("")
        lines.append("Skipped (not 7 digits): " + ", ".join(invalid))

    lines.append("")
    lines.append(
        "Please confirm any win with Bangladesh Bank. "
        "Prize amounts are before the 25% tax."
    )

    await reply_long(update.message, "\n".join(lines))


# ---------------------------------------------------------------
# Commands for everyone (when PUBLIC_MODE is on)
# ---------------------------------------------------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_allowed(update):
        return

    await update.message.reply_text(
        "Hello! I am the Prize Bond bot. I check your prize bond numbers "
        "against the latest draw result.\n\n"
        + help_text_for(update)
        + "\n\nI do not save the numbers or photos you send. Send /privacy for details. "
        "This bot is unofficial, so always confirm a win with Bangladesh Bank."
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_allowed(update):
        return

    await update.message.reply_text(help_text_for(update))


async def check_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_allowed(update):
        return

    invalid = []

    if context.args:
        bonds = []
        for number in context.args:
            try:
                clean = database.clean_bond(number)
            except ValueError:
                invalid.append(number)
                continue

            if clean not in bonds:
                bonds.append(clean)
    else:
        if update.effective_user.id not in ALLOWED_IDS:
            await update.message.reply_text(
                "Send your bond numbers, for example: /check 1234567 7654321\n"
                "Or just type or paste the numbers without any command."
            )
            return
        bonds = database.list_bonds()

    if not bonds:
        await update.message.reply_text(
            "No bonds to check. Send for example: /check 1234567 7654321"
        )
        return

    await reply_with_results(update, bonds, invalid)


async def text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_allowed(update):
        return

    bonds = find_bond_numbers(update.message.text)

    if not bonds:
        await update.message.reply_text(
            "I did not find any 7-digit bond numbers in your message.\n\n"
            + help_text_for(update)
        )
        return

    await reply_with_results(update, bonds)


async def myid_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    await update.message.reply_text(f"Your Telegram ID: {user_id}")


async def result_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_allowed(update):
        return

    await update.message.reply_text(f"I am using this result: {get_result_label()}")


async def privacy_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_allowed(update):
        return

    await update.message.reply_text(PRIVACY_TEXT)


async def subscribe_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_allowed(update):
        return

    if update.effective_chat.type != "private":
        await update.message.reply_text("Please use this command in a private chat with me.")
        return

    chat_id = update.effective_chat.id

    if database.add_subscriber(chat_id):
        text = "You are subscribed. "
    else:
        text = "You are already subscribed. "

    text += (
        "I will message you when a new draw result is published. "
        "For this I store only your Telegram chat ID, not your bond numbers. "
        "Send /unsubscribe any time to delete it."
    )
    await update.message.reply_text(text)


async def unsubscribe_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_allowed(update):
        return

    chat_id = update.effective_chat.id

    if database.remove_subscriber(chat_id):
        await update.message.reply_text("You are unsubscribed and your chat ID was deleted.")
    else:
        await update.message.reply_text("You were not subscribed.")


async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_allowed(update):
        return

    limit_message = check_photo_limits(update.effective_user.id)
    if limit_message:
        await update.message.reply_text(limit_message)
        return

    await update.message.reply_text("Reading the photo, please wait...")

    photo = update.message.photo[-1]
    tg_file = await photo.get_file()
    image_bytes = bytes(await tg_file.download_as_bytearray())

    try:
        text = await asyncio.to_thread(
            vision.ask_about_image, image_bytes, "image/jpeg", BOND_PROMPT
        )
    except Exception as e:
        print("Photo reading failed:", e)
        await update.message.reply_text(
            "Sorry, I could not read the photo right now. Please try again later, "
            "or type your numbers, for example: /check 1234567 7654321"
        )
        return

    numbers = find_bond_numbers(text)

    if not numbers:
        await update.message.reply_text(
            "I could not find any 7-digit numbers in this photo. "
            "Please send a clearer photo."
        )
        return

    result_lines, problem = await asyncio.to_thread(check_numbers, numbers)

    lines = []
    if problem:
        lines.append(problem)
    else:
        lines.append(f"Checked against: {get_result_label()}")
        lines.append("")
        lines.append("Result for the numbers I read from the photo:")
        lines.extend(result_lines[:MAX_BONDS_PER_CHECK])

    lines.append("")
    lines.append(
        "Photo reading can make mistakes, especially with similar-looking digits "
        "like 4 and 8. Compare each number above with your bond before trusting the result."
    )
    if update.effective_user.id in ALLOWED_IDS:
        lines.append("")
        lines.append("To save these numbers: /add " + " ".join(numbers))

    await reply_long(update.message, "\n".join(lines))


# ---------------------------------------------------------------
# Admin-only commands
# ---------------------------------------------------------------
async def add_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update):
        return

    if not context.args:
        await update.message.reply_text("Usage: /add 1234567 7654321")
        return

    lines = []
    for number in context.args:
        try:
            added = database.add_bond(number)
        except ValueError:
            lines.append(f"{number}: invalid (must be 7 digits)")
            continue

        if added:
            lines.append(f"{number}: added")
        else:
            lines.append(f"{number}: already saved")

    await update.message.reply_text("\n".join(lines))


async def list_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update):
        return

    bonds = database.list_bonds()

    if not bonds:
        await update.message.reply_text("No bonds saved yet.")
        return

    text = f"Total {len(bonds)} bond(s):\n"
    for i, bond in enumerate(bonds, start=1):
        text += f"{i}. {bond}\n"

    await update.message.reply_text(text)


async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update):
        return

    if not context.args:
        await update.message.reply_text("Usage: /delete 1234567 7654321")
        return

    lines = []
    for number in context.args:
        if database.delete_bond(number):
            lines.append(f"{number}: deleted")
        else:
            lines.append(f"{number}: not found")

    await update.message.reply_text("\n".join(lines))


async def clear_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update):
        return

    bonds = database.list_bonds()

    if not bonds:
        await update.message.reply_text("No bonds saved yet.")
        return

    if context.args != ["yes"]:
        await update.message.reply_text(
            f"This will delete ALL {len(bonds)} saved bonds and cannot be undone.\n"
            "To continue, send: /clear yes"
        )
        return

    deleted = database.delete_all_bonds()
    await update.message.reply_text(f"Deleted {deleted} bond(s).")


async def subscribers_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update):
        return

    count = len(database.list_subscribers())
    await update.message.reply_text(f"Subscribers: {count}")


async def announce_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update):
        return

    subscribers = database.list_subscribers()

    if not subscribers:
        await update.message.reply_text("No subscribers yet.")
        return

    if context.args != ["yes"]:
        await update.message.reply_text(
            f"This will send the notice below to {len(subscribers)} subscriber(s):\n\n"
            f"{NOTICE_TEXT}\n\n"
            "To send it, use: /announce yes"
        )
        return

    sent = 0
    failed = 0
    removed = 0

    for chat_id in subscribers:
        try:
            await context.bot.send_message(chat_id=chat_id, text=NOTICE_TEXT)
            sent += 1
        except Forbidden:
            database.remove_subscriber(chat_id)
            removed += 1
        except TelegramError as e:
            print("Notice failed:", type(e).__name__)
            failed += 1

        await asyncio.sleep(0.1)

    await update.message.reply_text(
        f"Notice sent: {sent}. Failed: {failed}. Removed (blocked the bot): {removed}."
    )


async def pdf_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not await is_admin(update):
        return

    caption = (update.message.caption or "").strip()
    if not caption:
        await update.message.reply_text(
            "Please send the PDF again with a caption that names the draw, "
            "for example: 126th draw, 31 Jan 2027"
        )
        return

    label = caption[:100]

    document = update.message.document
    tg_file = await document.get_file()
    await tg_file.download_to_drive(TEMP_PATH)

    try:
        numbers = reader.get_prize_numbers(TEMP_PATH)
        matcher.build_prize_map(numbers)
    except Exception as e:
        os.remove(TEMP_PATH)
        await update.message.reply_text(f"This PDF was not accepted: {e}")
        return

    os.replace(TEMP_PATH, RESULT_PATH)

    with open(LABEL_PATH, "w", encoding="utf-8") as f:
        f.write(label)

    await update.message.reply_text(
        f"New result saved: {label}\n"
        f"Found {len(numbers)} prize numbers. Use /check.\n"
        "To notify subscribers, use /announce."
    )


# ---------------------------------------------------------------
# Catch-all: anything the handlers above did not take
# ---------------------------------------------------------------
async def fallback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message is None:
        return

    if not await is_allowed(update):
        return

    message = update.message

    if message.document:
        text = "I can only read PDF files. Please send the result as a PDF."
    else:
        text = "I did not understand that."

    await message.reply_text(text + "\n\n" + help_text_for(update))


# ---------------------------------------------------------------
# Start the bot
# ---------------------------------------------------------------
def main():
    if not TOKEN:
        print("TELEGRAM_BOT_TOKEN was not found in .env")
        return

    database.create_table()

    app = (
        Application.builder()
        .token(TOKEN)
        .concurrent_updates(True)
        .connect_timeout(30)
        .read_timeout(30)
        .write_timeout(30)
        .pool_timeout(30)
        .get_updates_connect_timeout(30)
        .get_updates_read_timeout(30)
        .build()
    )

    app.add_error_handler(error_handler)

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("add", add_command))
    app.add_handler(CommandHandler("list", list_command))
    app.add_handler(CommandHandler("delete", delete_command))
    app.add_handler(CommandHandler("clear", clear_command))
    app.add_handler(CommandHandler("check", check_command))
    app.add_handler(CommandHandler("myid", myid_command))
    app.add_handler(CommandHandler("result", result_command))
    app.add_handler(CommandHandler("privacy", privacy_command))
    app.add_handler(CommandHandler("subscribe", subscribe_command))
    app.add_handler(CommandHandler("unsubscribe", unsubscribe_command))
    app.add_handler(CommandHandler("subscribers", subscribers_command))
    app.add_handler(CommandHandler("announce", announce_command))
    app.add_handler(MessageHandler(filters.Document.PDF, pdf_handler))
    app.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, text_handler))
    app.add_handler(MessageHandler(filters.ALL, fallback_handler))

    print("Bot is running. Press Ctrl+C to stop.")
    app.run_polling()


if __name__ == "__main__":
    main()