iimport os
import json
import qrcode
from PIL import Image
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, CallbackQueryHandler, MessageHandler, ContextTypes, filters
import asyncio
import logging
from datetime import datetime
import random
import string

BOT_TOKEN = "8256846064:AAHg-J6KnjJ_lPTTXu7wdbULpucfTo2-NZI"
ADMIN_ID = 7200522739
ADMIN_USERNAME = "SELLERPRMO"
GROUP_LINK = "https://t.me/+DJnYQkxc5IQ4NDdl"
UPI_ID = "paytm.s1pk4e0@pty"
NAME = "SELLERPRMO"

QR_PATH = "qr.png"
USERS_FILE = "users.json"
ORDERS_FILE = "orders.json"
WITHDRAW_FILE = "withdraw.json"

pending_users = {}
temp_amount = {}

logging.basicConfig(level=logging.INFO)

def load_users():
    if os.path.exists(USERS_FILE):
        with open(USERS_FILE, "r") as f:
            return json.load(f)
    return []

def save_user(uid, username=None, name=None):
    users = load_users()
    exists = False
    for u in users:
        if u["id"] == uid:
            exists = True
            break
    if not exists:
        users.append({
            "id": uid,
            "username": username,
            "name": name,
            "balance": 0,
            "joined": str(datetime.now()),
            "referrals": [],
            "total_earned": 0
        })
        with open(USERS_FILE, "w") as f:
            json.dump(users, f, indent=2)

def update_balance(uid, amount):
    users = load_users()
    for u in users:
        if u["id"] == uid:
            u["balance"] += amount
            u["total_earned"] += amount if amount > 0 else 0
            break
    with open(USERS_FILE, "w") as f:
        json.dump(users, f, indent=2)

def get_user(uid):
    users = load_users()
    for u in users:
        if u["id"] == uid:
            return u
    return None

def load_orders():
    if os.path.exists(ORDERS_FILE):
        with open(ORDERS_FILE, "r") as f:
            return json.load(f)
    return []

def save_order(order):
    orders = load_orders()
    orders.append(order)
    with open(ORDERS_FILE, "w") as f:
        json.dump(orders, f, indent=2))
    def update_order_status(order_id, status):
    orders = load_orders()
    for order in orders:
        if order["order_id"] == order_id:
            order["status"] = status
            if status == "approved":
                update_balance(order["user_id"], order["amount"] * 0.1)
            break
    with open(ORDERS_FILE, "w") as f:
        json.dump(orders, f, indent=2)

def load_withdrawals():
    if os.path.exists(WITHDRAW_FILE):
        with open(WITHDRAW_FILE, "r") as f:
            return json.load(f)
    return []

def save_withdrawal(wd):
    withdrawals = load_withdrawals()
    withdrawals.append(wd)
    with open(WITHDRAW_FILE, "w") as f:
        json.dump(withdrawals, f, indent=2)

def generate_qr():
    upi = f"upi://pay?pa={UPI_ID}&pn={NAME}&cu=INR"
    qr = qrcode.QRCode(version=3, box_size=10, border=4)
    qr.add_data(upi)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(QR_PATH)

def generate_order_id():
    return ''.join(random.choices(string.digits, k=8))

async def start(update, context):
    user = update.effective_user
    save_user(user.id, user.username, user.first_name)
    
    if context.args:
        ref_id = context.args[0]
        if int(ref_id) != user.id:
            update_balance(int(ref_id), 10)
            await context.bot.send_message(int(ref_id), f"🎉 New referral! {user.first_name} joined! +₹10")
    
    keyboard = [
        [InlineKeyboardButton("💰 Buy Premium", callback_data="buy")],
        [InlineKeyboardButton("💵 Price List", callback_data="price")],
        [InlineKeyboardButton("👤 My Account", callback_data="my_account")],
        [InlineKeyboardButton("📦 My Orders", callback_data="my_orders")],
        [InlineKeyboardButton("💸 Withdraw", callback_data="withdraw")],
        [InlineKeyboardButton("🔗 Referral Link", callback_data="referral")],
        [InlineKeyboardButton("📞 Contact Admin", url=f"https://t.me/{ADMIN_USERNAME}")]
    ]
    
    if user.id == ADMIN_ID:
        keyboard.append([InlineKeyboardButton("🔧 Admin Panel", callback_data="admin_panel")])
    
    text = "🔥 WELCOME TO PREMIUM BOT 🔥\n\n✨ Features:\n✅ Lifetime Access\n✅ Daily Videos\n✅ Referral System (₹10/ref)\n✅ Instant Withdrawal\n\n💎 Price: ₹99 Lifetime\n\n👇 Click below to buy 👇"
    
    await update.message.reply_text(text, reply_markup=InlineKeyboardMarkup(keyboard))
      async def callback_handler(update, context):
    q = update.callback_query
    await q.answer()
    user = q.from_user
    data = q.data
    
    if data == "buy":
        generate_qr()
        with open(QR_PATH, "rb") as f:
            await q.message.reply_photo(f, caption=f"UPI: {UPI_ID}\nAmount: ₹99\n\nClick I've Paid after payment", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📸 I've Paid", callback_data="paid")]]))
    
    elif data == "price":
        await q.edit_message_text("PRICE LIST\n\nPremium: ₹99 Lifetime\nVIP: ₹199\nUltimate: ₹299\n\nReferral Commission: ₹10/ref")
    
    elif data == "my_account":
        u = get_user(user.id)
        if u:
            await q.edit_message_text(f"MY ACCOUNT\n\nBalance: ₹{u.get('balance',0)}\nTotal Earned: ₹{u.get('total_earned',0)}\nReferrals: {len(u.get('referrals',[]))}\n\nMin Withdrawal: ₹50")
    
    elif data == "my_orders":
        orders = load_orders()
        user_orders = [o for o in orders if o["user_id"] == user.id]
        if not user_orders:
            await q.edit_message_text("No orders found")
        else:
            msg = "YOUR ORDERS:\n\n"
            for o in user_orders[-5:]:
                msg += f"{o['status'].upper()} - ₹{o['amount']}\n"
            await q.edit_message_text(msg)
    
    elif data == "referral":
        link = f"https://t.me/{context.bot.username}?start={user.id}"
        await q.edit_message_text(f"YOUR REFERRAL LINK\n\n{link}\n\nEarn ₹10 per referral!")
    
    elif data == "withdraw":
        u = get_user(user.id)
        if u.get('balance',0) < 50:
            await q.edit_message_text("Minimum withdrawal is ₹50!")
        else:
            temp_amount[user.id] = True
            await q.edit_message_text("Send your UPI ID (example: username@okhdfcbank)")
    
    elif data == "paid":
        pending_users[user.id] = True
        await q.edit_message_text("Send payment screenshot now")
        async def callback_handler(update, context):
    q = update.callback_query
    await q.answer()
    user = q.from_user
    data = q.data
    
    if data == "buy":
        generate_qr()
        with open(QR_PATH, "rb") as f:
            await q.message.reply_photo(f, caption=f"UPI: {UPI_ID}\nAmount: ₹99\n\nClick I've Paid after payment", reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("📸 I've Paid", callback_data="paid")]]))
    
    elif data == "price":
        await q.edit_message_text("PRICE LIST\n\nPremium: ₹99 Lifetime\nVIP: ₹199\nUltimate: ₹299\n\nReferral Commission: ₹10/ref")
    
    elif data == "my_account":
        u = get_user(user.id)
        if u:
            await q.edit_message_text(f"MY ACCOUNT\n\nBalance: ₹{u.get('balance',0)}\nTotal Earned: ₹{u.get('total_earned',0)}\nReferrals: {len(u.get('referrals',[]))}\n\nMin Withdrawal: ₹50")
    
    elif data == "my_orders":
        orders = load_orders()
        user_orders = [o for o in orders if o["user_id"] == user.id]
        if not user_orders:
            await q.edit_message_text("No orders found")
        else:
            msg = "YOUR ORDERS:\n\n"
            for o in user_orders[-5:]:
                msg += f"{o['status'].upper()} - ₹{o['amount']}\n"
            await q.edit_message_text(msg)
    
    elif data == "referral":
        link = f"https://t.me/{context.bot.username}?start={user.id}"
        await q.edit_message_text(f"YOUR REFERRAL LINK\n\n{link}\n\nEarn ₹10 per referral!")
    
    elif data == "withdraw":
        u = get_user(user.id)
        if u.get('balance',0) < 50:
            await q.edit_message_text("Minimum withdrawal is ₹50!")
        else:
            temp_amount[user.id] = True
            await q.edit_message_text("Send your UPI ID (example: username@okhdfcbank)")
    
    elif data == "paid":
        pending_users[user.id] = True
        await q.edit_message_text("Send payment screenshot now")  