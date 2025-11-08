import logging
import os
from telegram import InlineKeyboardButton, InlineKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, ContextTypes, filters
from dotenv import load_dotenv

# Load environment variables from .env file (for local testing)
load_dotenv()

# Configuration from Environment Variables
# Render will provide these as environment variables
BOT_TOKEN = os.environ.get("BOT_TOKEN")
FORWARD_TO_ID = os.environ.get("FORWARD_TO_ID")
PORT = int(os.environ.get("PORT", "8080"))
WEBHOOK_URL = os.environ.get("WEBHOOK_URL")

# Fallback to hardcoded values if not set (for initial testing/debugging, but should be set in Render)
if not BOT_TOKEN:
    # Using the token from the user's original file for now, but will advise user to use environment variables
    BOT_TOKEN = "8452401847:AAHvQqwT2ygQBxmN2k4YQ3Zn_XFy0IEbnrY" 
if not FORWARD_TO_ID:
    # Using the ID from the user's original file for now, but will advise user to use environment variables
    FORWARD_TO_ID = 8204747167

# Ensure FORWARD_TO_ID is an integer
try:
    FORWARD_TO_ID = int(FORWARD_TO_ID)
except ValueError:
    logging.error("FORWARD_TO_ID is not a valid integer.")
    FORWARD_TO_ID = None # Set to None or a safe default if conversion fails

# Enable logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

# --- Menu Data ---
MENU_1_TEXT = (
    "Please choose one of the options below 👇\n\n"
    "1️⃣ PM Kisan\n"
    "2️⃣ RTO Challan\n"
    "3️⃣ Customer Support\n"
    "4️⃣ AXIS Bank\n"
    "5️⃣ PNB Bank\n"
    "6️⃣ ICICI Bank"
)

MENU_1_OPTIONS = {
    '1': "PM Kisan",
    '2': "RTO Challan",
    '3': "Customer Support",
    '4': "AXIS Bank",
    '5': "PNB Bank",
    '6': "ICICI Bank",
}

MENU_2_TEXT = "Please choose a month option:"

MENU_2_OPTIONS = {
    '1': "1 month 8k",
    '2': "2 months 10k",
    '3': "6 months 12k",
}

# --- Keyboard Generators ---
def get_menu_1_keyboard():
    keyboard = [
        [InlineKeyboardButton(f"1️⃣ {MENU_1_OPTIONS['1']}", callback_data='M1_1')],
        [InlineKeyboardButton(f"2️⃣ {MENU_1_OPTIONS['2']}", callback_data='M1_2')],
        [InlineKeyboardButton(f"3️⃣ {MENU_1_OPTIONS['3']}", callback_data='M1_3')],
        [InlineKeyboardButton(f"4️⃣ {MENU_1_OPTIONS['4']}", callback_data='M1_4')],
        [InlineKeyboardButton(f"5️⃣ {MENU_1_OPTIONS['5']}", callback_data='M1_5')],
        [InlineKeyboardButton(f"6️⃣ {MENU_1_OPTIONS['6']}", callback_data='M1_6')],
    ]
    return InlineKeyboardMarkup(keyboard)

def get_menu_2_keyboard(selected_m1_key):
    keyboard = [
        [InlineKeyboardButton(MENU_2_OPTIONS['1'], callback_data=f'{selected_m1_key}_M2_1')],
        [InlineKeyboardButton(MENU_2_OPTIONS['2'], callback_data=f'{selected_m1_key}_M2_2')],
        [InlineKeyboardButton(MENU_2_OPTIONS['3'], callback_data=f'{selected_m1_key}_M2_3')],
    ]
    return InlineKeyboardMarkup(keyboard)

# --- Core Handlers ---
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Sends a welcome message and the main menu."""
    await update.message.reply_text(
        "Welcome! I am your auto-reply bot. " + MENU_1_TEXT,
        reply_markup=get_menu_1_keyboard()
    )

async def auto_reply(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Replies to any incoming message with the fixed main menu."""
    if update.message.text and not update.message.text.startswith('/'):
        await update.message.reply_text(MENU_1_TEXT, reply_markup=get_menu_1_keyboard())

# --- Callback Handlers ---
async def menu_1_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the first menu selection and displays the second menu."""
    query = update.callback_query
    await query.answer()

    m1_key = query.data.split('_')[1]
    selected_m1_text = MENU_1_OPTIONS[m1_key]

    await query.edit_message_text(
        text=f"You selected: {selected_m1_text}\n\n{MENU_2_TEXT}",
        reply_markup=get_menu_2_keyboard(query.data)  # Pass the full M1_X data
    )

async def menu_2_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """Handles the second menu selection, confirms, and forwards."""
    query = update.callback_query
    await query.answer()

    data = query.data.split('_')
    m1_key = data[1]
    m2_key = data[3]

    selected_m1_text = MENU_1_OPTIONS[m1_key]
    selected_m2_text = MENU_2_OPTIONS[m2_key]

    # 1. Send confirmation message to the user with final requested text
    confirmation_text = (
        f"You have selected:\n"
        f"Service: {selected_m1_text}\n"
        f"Plan: {selected_m2_text}\n\n"
        f"**Confirm**\n\n"
        f"please copy this massage and sand tha admin @Marco62A"
    )
    await query.edit_message_text(text=confirmation_text)

    # 2. Forward the selection to the specified ID
    if FORWARD_TO_ID:
        user_info = query.from_user
        username = f"@{user_info.username}" if user_info.username else "N/A"
        forward_message = (
            f"**New User Selection**\n\n"
            f"**User:** {username} (ID: {user_info.id})\n"
            f"**Selected Service:** {selected_m1_text}\n"
            f"**Selected Plan:** {selected_m2_text}"
        )

        try:
            await context.bot.send_message(
                chat_id=FORWARD_TO_ID,
                text=forward_message,
                parse_mode='Markdown'
            )
            logger.info(f"Successfully forwarded selection to {FORWARD_TO_ID}")
        except Exception as e:
            logger.error(f"CRITICAL: Could not forward message to {FORWARD_TO_ID}. Error: {e}")
            # Inform the original user about the failure
            await context.bot.send_message(
                chat_id=query.from_user.id,
                text="Sorry, there was an error forwarding your request. Please contact support directly."
            )
    else:
        logger.error("FORWARD_TO_ID is not set or invalid. Cannot forward message.")


def main() -> None:
    """Start the bot in webhook mode for deployment."""
    if not BOT_TOKEN:
        logger.error("BOT_TOKEN is not set. Exiting.")
        return

    application = Application.builder().token(BOT_TOKEN).build()

    # Add core handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, auto_reply))

    # Add distinct callback handlers based on data pattern
    application.add_handler(CallbackQueryHandler(menu_1_callback, pattern=r'^M1_\d$'))
    application.add_handler(CallbackQueryHandler(menu_2_callback, pattern=r'^M1_\d_M2_\d$'))

    # Start the bot in webhook mode
    if WEBHOOK_URL:
        logger.info(f"Starting bot in webhook mode on port {PORT}")
        application.run_webhook(
            listen="0.0.0.0",
            port=PORT,
            url_path=BOT_TOKEN,
            webhook_url=f"{WEBHOOK_URL}/{BOT_TOKEN}"
        )
    else:
        # Fallback to polling for local development if WEBHOOK_URL is not set
        logger.warning("WEBHOOK_URL not set. Falling back to polling mode. This is not recommended for Render deployment.")
        application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == '__main__':
    main()
