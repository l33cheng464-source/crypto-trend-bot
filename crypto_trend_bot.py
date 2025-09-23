import telebot
from telebot import types

# === BOT SETUP ===
API_TOKEN = "YOUR_TELEGRAM_BOT_API_TOKEN"
ADMIN_ID = "7198866899"
bot = telebot.TeleBot(API_TOKEN)

# === PRICE STRUCTURE ===
PRICES = {
    "ETH": {
        "Top 15": {"15 mins": "0.01", "1 hr": "0.04", "5 hr": "0.08", "24 hr": "0.15"},
        "Top 7": {"15 mins": "0.02", "1 hr": "0.08", "5 hr": "0.16", "24 hr": "0.30"}
    },
    "SOL": {
        "Top 15": {"15 mins": "1.0", "1 hr": "4.0", "5 hr": "8.0", "24 hr": "15.0"},
        "Top 7": {"15 mins": "2.0", "1 hr": "8.0", "5 hr": "16.0", "24 hr": "30.0"}
    }
}

# === START / WELCOME ===
@bot.message_handler(commands=['start'])
def send_welcome(message):
    markup = types.ReplyKeyboardMarkup(row_width=1, resize_keyboard=True)
    markup.add("🚀 Boost Your Token", "🔍 Snipe Tokens", "📞 Contact Admin")
    welcome_text = (
        "👋 Welcome to *Top Trending Bot*!\n\n"
        "🚀 *Boost Your Token* – Get your token featured on trending lists.\n"
        "🔍 *Snipe Tokens* – Instantly fetch details of any token using its contract address.\n"
        "📞 *Contact Admin* – Reach out if you need help."
    )
    bot.send_message(message.chat.id, welcome_text, reply_markup=markup, parse_mode="Markdown")

# === MAIN MENU HANDLER ===
@bot.message_handler(func=lambda message: True)
def handle_menu(message):
    if message.text == "🚀 Boost Your Token":
        choose_chain(message)
    elif message.text == "🔍 Snipe Tokens":
        bot.send_message(message.chat.id, "🔎 Send me a contract address to fetch token details.")
    elif message.text == "📞 Contact Admin":
        bot.send_message(message.chat.id, f"📩 Contact admin: [Click here](https://t.me/{ADMIN_ID})", parse_mode="Markdown")
    else:
        bot.send_message(message.chat.id, "Please use the menu buttons.")

# === CHOOSE CHAIN ===
def choose_chain(message):
    markup = types.InlineKeyboardMarkup(row_width=2)
    eth_btn = types.InlineKeyboardButton("🌐 Ethereum (ETH)", callback_data="choose_ETH")
    sol_btn = types.InlineKeyboardButton("🟢 Solana (SOL)", callback_data="choose_SOL")
    markup.add(eth_btn, sol_btn)
    bot.send_message(message.chat.id, "Select blockchain to boost your token:", reply_markup=markup)

# === CALLBACK HANDLER FOR CHAINS ===
@bot.callback_query_handler(func=lambda call: call.data.startswith("choose_"))
def show_boost_options(call):
    chain = call.data.split("_")[1]
    top15 = PRICES[chain]["Top 15"]
    top7 = PRICES[chain]["Top 7"]

    text = f"🔥 *{chain} Boosting Options*\n\n"
    text += f"💎 *TOP 15*\n"
    for k, v in top15.items():
        text += f"{k} — {v} {chain}\n"
    text += "\n"
    text += f"🚀 *TOP 7*\n"
    for k, v in top7.items():
        text += f"{k} — {v} {chain}\n"

    markup = types.InlineKeyboardMarkup(row_width=2)
    for category in ["Top 15", "Top 7"]:
        for duration, price in PRICES[chain][category].items():
            btn_text = f"{category} • {duration} • {price} {chain}"
            markup.add(types.InlineKeyboardButton(btn_text, callback_data=f"pay_{chain}_{category}_{duration}"))

    bot.edit_message_text(text, call.message.chat.id, call.message.message_id, reply_markup=markup, parse_mode="Markdown")

# === PAYMENT HANDLER ===
@bot.callback_query_handler(func=lambda call: call.data.startswith("pay_"))
def process_payment(call):
    data = call.data.split("_")
    chain, category, duration = data[1], data[2], data[3]
    price = PRICES[chain][category][duration]

    bot.send_message(
        call.message.chat.id,
        f"✅ Your selection: *{category}* for *{duration}* on *{chain}*\n💰 Price: *{price} {chain}*\n\n"
        "Please make the payment to the address below.\n"
        "After confirmation, your token will be boosted automatically!"
        f"\n\nPayment Address:\n`{'YOUR_ETH_OR_SOL_ADDRESS'}`",
        parse_mode="Markdown"
    )
    bot.send_message(call.message.chat.id, "✅ Payment successful! 🎉 Your token will now appear on trending.")

print("🤖 Bot is running...")
bot.infinity_polling()
