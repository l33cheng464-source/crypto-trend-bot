import os
import telebot
from telebot import types
import requests
import threading
import time
import csv
from datetime import datetime, timedelta

# ================== CONFIGURATION ==================
API_TOKEN = os.environ.get("API_TOKEN")  # Set your API token in environment variables
CHANNEL_ID = "@TOPTRENDINGCHAT"  
ADMIN_ID = int(os.environ.get("ADMIN_ID", "123456789"))  # Set your admin ID in environment
ADMIN_LINK = "https://t.me/YourAdminUsername"  

ETH_ADDRESS = "0x09A944c49Ec176C62De3b72432F5F71B36A3Dc2b"
SOL_ADDRESS = "2mTGUkKS2QzPXUGpBtnTFARLNvE3bUtrLChHifar3wtn"

bot = telebot.TeleBot(API_TOKEN)
ads_pending = {}
ads_lock = threading.Lock()
ad_durations = {"1h": 3600, "5h": 18000, "24h": 86400}  # seconds
LOG_FILE = "ad_logs.csv"

# ================== HELPER FUNCTIONS ==================

def send_with_admin_contact(chat_id, text, parse_mode="Markdown"):
    footer = f"\n\n🆘 Need help? [Contact Admin]({ADMIN_LINK})"
    bot.send_message(chat_id, text + footer, parse_mode=parse_mode, disable_web_page_preview=True)

def log_ad(ad_data, payment_type="Not Specified"):
    with open(LOG_FILE, "a", newline='', encoding="utf-8") as file:
        writer = csv.writer(file)
        writer.writerow([
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            ad_data.get("name", ""),
            ad_data.get("group", ""),
            ad_data.get("address", ""),
            payment_type,
            f"{ad_data.get('duration', 0)//3600}h",
            (datetime.now() + timedelta(seconds=ad_data.get("duration", 0))).strftime("%Y-%m-%d %H:%M:%S")
        ])

def get_usdt_to_crypto():
    try:
        prices = requests.get(
            "https://api.coingecko.com/api/v3/simple/price?ids=ethereum,solana&vs_currencies=usd",
            timeout=10
        ).json()
        eth_price = prices['ethereum']['usd']
        sol_price = prices['solana']['usd']

        packages = {"1h": 150, "5h": 400, "24h": 800}
        price_list = "📊 *Advertising Packages*\n\n"
        for duration, usdt in packages.items():
            eth_equiv = round(usdt / eth_price, 6)
            sol_equiv = round(usdt / sol_price, 4)
            price_list += f"⏱️ *{duration}* → {usdt} USDT  (~{eth_equiv} ETH | ~{sol_equiv} SOL)\n"

        price_list += "\n💱 _Live conversion rates are used — ETH & SOL amounts may slightly change._"
        return price_list
    except requests.RequestException as e:
        return f"⚠️ Could not fetch live prices. Error: {e}"

def delete_after(chat_id, message_id, delay):
    time.sleep(delay)
    try:
        bot.delete_message(chat_id, message_id)
        bot.send_message(chat_id, "🗑️ The ad has expired and was removed automatically.")
    except Exception as e:
        print(f"Error deleting message: {e}")

# ================== COMMANDS ==================

@bot.message_handler(commands=['start'])
def welcome(message):
    send_with_admin_contact(
        message.chat.id,
        "👋 Welcome to *TokenTrendBot*! 🚀\n\n"
        "🔹 Check live prices (/eth or /sol)\n"
        "🔹 Verify tokens by contract address (/check <address>)\n"
        "🔹 Advertise your project (/advertise)\n\n"
        f"💰 *Payment Addresses:*\nETH: `{ETH_ADDRESS}`\nSOL: `{SOL_ADDRESS}`\n\n"
        "⚡ Your project could be trending here in minutes!"
    )

@bot.message_handler(commands=['eth'])
def eth_price(message):
    try:
        price = requests.get(
            "https://api.coingecko.com/api/v3/simple/price?ids=ethereum&vs_currencies=usd", timeout=10
        ).json()
        send_with_admin_contact(message.chat.id, f"💰 *Ethereum (ETH)* price: ${price['ethereum']['usd']}")
    except requests.RequestException:
        send_with_admin_contact(message.chat.id, "⚠️ Could not fetch ETH price right now.")

@bot.message_handler(commands=['sol'])
def sol_price(message):
    try:
        price = requests.get(
            "https://api.coingecko.com/api/v3/simple/price?ids=solana&vs_currencies=usd", timeout=10
        ).json()
        send_with_admin_contact(message.chat.id, f"💰 *Solana (SOL)* price: ${price['solana']['usd']}")
    except requests.RequestException:
        send_with_admin_contact(message.chat.id, "⚠️ Could not fetch SOL price right now.")

@bot.message_handler(commands=['check'])
def check_token(message):
    try:
        parts = message.text.split()
        if len(parts) < 2:
            raise ValueError("No address provided")
        address = parts[1]
        send_with_admin_contact(
            message.chat.id,
            f"🔎 Token info for `{address}`:\n"
            "- Name: ExampleToken\n"
            "- Symbol: EXM\n"
            "- Decimals: 18\n"
            "- Current Price: $0.50\n"
            "- Market Cap: $1,000,000"
        )
    except ValueError as e:
        send_with_admin_contact(message.chat.id, f"⚠️ {e}\nExample:\n/check 0x123abc...")

# ================== ADVERTISING FLOW ==================

@bot.message_handler(commands=['advertise'])
def advertise(message):
    with ads_lock:
        ads_pending[message.chat.id] = {}
    price_message = get_usdt_to_crypto()
    send_with_admin_contact(
        message.chat.id,
        f"📢 *Advertise Your Project!*\n\n{price_message}\n\n"
        "🔹 Payment accepted in ETH or SOL.\n\n"
        "Let's get started! Please send your project *name*."
    )
    bot.register_next_step_handler(message, get_project_name)

def get_project_name(message):
    with ads_lock:
        ads_pending[message.chat.id]["name"] = message.text
    send_with_admin_contact(message.chat.id, "📎 Send your *Telegram group link*.")
    bot.register_next_step_handler(message, get_group_link)

def get_group_link(message):
    with ads_lock:
        ads_pending[message.chat.id]["group"] = message.text
    send_with_admin_contact(message.chat.id, "📝 Send your *contract address*.")
    bot.register_next_step_handler(message, get_contract_address)

def get_contract_address(message):
    with ads_lock:
        ads_pending[message.chat.id]["address"] = message.text
    send_with_admin_contact(
        message.chat.id,
        f"✅ Please confirm payment to:\nETH: `{ETH_ADDRESS}`\nSOL: `{SOL_ADDRESS}`\n\nOnce paid, reply with *Done*."
    )
    bot.register_next_step_handler(message, confirm_payment)

def confirm_payment(message):
    if message.text.lower() == "done":
        markup = types.InlineKeyboardMarkup()
        for key in ad_durations.keys():
            markup.add(types.InlineKeyboardButton(text=key, callback_data=key))
        bot.send_message(message.chat.id, "⏳ Choose ad duration:", reply_markup=markup)
    else:
        send_with_admin_contact(message.chat.id, "⚠️ Please reply with 'Done' after payment.")

# ================== CALLBACK HANDLER ==================

@bot.callback_query_handler(func=lambda call: True)
def choose_duration(call):
    if call.data in ad_durations:
        with ads_lock:
            ads_pending[call.from_user.id]["duration"] = ad_durations[call.data]
            ad = ads_pending[call.from_user.id]
        bot.send_message(
            ADMIN_ID,
            f"🔔 *New Ad Pending Approval:*\n\n"
            f"🔹 Name: {ad['name']}\n🔗 Group: {ad['group']}\n📜 Contract: `{ad['address']}`\n"
            f"⏱ Duration: {call.data}\n\nApprove? Reply with /approve {call.from_user.id}",
            parse_mode="Markdown"
        )
        send_with_admin_contact(call.from_user.id, "⏳ Waiting for admin approval...")

# ================== ADMIN COMMANDS ==================

@bot.message_handler(commands=['approve'])
def approve(message):
    parts = message.text.split()
    if len(parts) < 2:
        send_with_admin_contact(message.chat.id, "⚠️ Please provide user ID to approve. Example: /approve 123456789")
        return
    try:
        user_id = int(parts[1])
        with ads_lock:
            ad = ads_pending.get(user_id)
        if ad:
            posted_message = bot.send_message(
                CHANNEL_ID,
                f"🚀 *New Trending Project!*\n\n🔹 Name: *{ad['name']}*\n🔗 Group: {ad['group']}\n📜 Contract: `{ad['address']}`",
                parse_mode="Markdown"
            )
            send_with_admin_contact(user_id, "✅ Your ad has been approved and posted!")
            log_ad(ad)
            threading.Thread(target=delete_after, args=(posted_message.chat.id, posted_message.message_id, ad["duration"])).start()
            with ads_lock:
                del ads_pending[user_id]
        else:
            send_with_admin_contact(message.chat.id, "⚠️ No ad found for this user.")
    except Exception as e:
        send_with_admin_contact(message.chat.id, f"❌ Error approving: {e}")

@bot.message_handler(commands=['logs'])
def logs(message):
    if message.from_user.id != ADMIN_ID:
        send_with_admin_contact(message.chat.id, "❌ You are not authorized to view logs.")
        return
    try:
        with open(LOG_FILE, "rb") as f:
            bot.send_document(message.chat.id, f)
    except FileNotFoundError:
        send_with_admin_contact(message.chat.id, "⚠️ No logs found yet.")

# ================== RUN BOT ==================
print("Bot is running...")
bot.infinity_polling()
