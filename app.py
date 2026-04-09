import asyncio
import requests
import re
import pycountry
from telegram import Bot, InlineKeyboardButton, InlineKeyboardMarkup
from datetime import datetime

BOT_TOKEN = "8764456393:AAFdC2K5-7Oxu1r8K8nuk38e1QXBWNtVhyI"
GROUP_ID = -1003835071270
bot = Bot(token=BOT_TOKEN)

API_URL = "http://51.75.118.75:20267/api/np2?type=sms"

last_number = None


def fetch_latest_otp():
    try:
        response = requests.get(API_URL, timeout=10)
        data = response.json()

        records = data.get("aaData", [])
        valid = [r for r in records if isinstance(r[0], str) and ":" in r[0]]
        if not valid:
            return None

        latest = valid[0]
        return {
            "time": latest[0],
            "country": latest[1],
            "number": latest[2],
            "service": latest[3],
            "message": latest[4],
        }
    except Exception as e:
        print("Error:", e)
        return None

def extract_otp(message):
    match = re.search(r'\d{3}-\d{3}', message)
    if match:
        return match.group(0)
    match = re.search(r'\d{6}', message)
    if match:
        return match.group(0)
    match = re.search(r'\d{4}', message)
    if match:
        return match.group(0)
    return "N/A"

def mask_number(number_str):
    try:
        number_str = f"+{number_str}"
        length = len(number_str)
        if length < 10:
            show_first = 4
            show_last = 2
        else:
            show_first = 5
            show_last = 4
        stars_count = length - show_first - show_last
        if stars_count <= 0:
            return number_str
        stars = '*' * stars_count
        return f"{number_str[:show_first]}{stars}{number_str[-show_last:]}"
    except Exception as e:
        print(f"Error masking number: {e}")
        return f"+{number_str}"

def get_country_info(country_string):
    try:
        country_name = country_string.split('-')[0]
    except:
        country_name = country_string

    try:
        country_data = pycountry.countries.search_fuzzy(country_name)
        
        if country_data:
            country_obj = country_data[0]
            country_code = country_obj.alpha_2
            
            regional_base = 0x1F1E6 - ord('A')
            flag = chr(regional_base + ord(country_code[0])) + \
                   chr(regional_base + ord(country_code[1]))
                   
            return country_name, flag 
            
    except Exception as e:
        print(f"Flag error for {country_name}: {e}")
        
    return country_name, "🌍"

def format_message(record):
    
    raw_message = record["message"]
    otp_code = extract_otp(raw_message)
    msg = raw_message.replace("<", "&lt;").replace(">", "&gt;")
    
    country_name, flag = get_country_info(record['country'])
        
    formatted_number = mask_number(record['number'])

    service_emoji = "📱"
    service_name = record['service']
    if 'whatsapp' in service_name.lower():
        service_emoji = "🟢"
    elif 'telegram' in service_name.lower():
        service_emoji = "🔵"
    elif 'facebook' in service_name.lower():
        service_emoji = "📘"

    return f"""
<b>{flag} New {country_name} {service_name} OTP!</b>

<blockquote>🕰 Time: {record['time']}</blockquote>
<blockquote>{flag} Country: {country_name}</blockquote>
<blockquote>{service_emoji} Service: {service_name}</blockquote>
<blockquote>📞 Number: {formatted_number}</blockquote>
<blockquote>🔑 OTP: Code <code>{otp_code}</code></blockquote>

<blockquote>📩 Full-Message:</blockquote>
<pre>{msg}</pre>

Powered By Sandeva 
"""


async def send_otp_message(record):
   
    try:
        message = format_message(record)

        btn1 = InlineKeyboardButton(
            text="📢 Channel", 
            url="https://t.me/sandevachishere"
        )
        btn2 = InlineKeyboardButton(
            text="🔢 Numbers", 
            url="https://t.me/sandevagc"
        )
        
        btn3 = InlineKeyboardButton(
            text="👨‍💻 Developer", 
            url="https://t.me/Sandevaisheree"
        )
        btn4 = InlineKeyboardButton(
            text="🟢 WhatsApp", 
            url="https://wa.me/6281342074706"
        )
        
        keyboard = InlineKeyboardMarkup(
            inline_keyboard=[
                [btn1, btn2],
                [btn3, btn4]
            ]
        )
 
        await bot.send_message(
            chat_id=GROUP_ID, 
            text=message, 
            parse_mode="HTML",
            reply_markup=keyboard
        )
        
        print(f"[{datetime.now()}] Sent OTP from {record['number']}")
    except Exception as e:
        print("Telegram send error:", e)


async def main():
    global last_number
    print("Bot started... checking API every 5 seconds.")

    otp = fetch_latest_otp()
    if otp:
        last_number = otp["number"]
        await send_otp_message(otp)

    while True:
        otp = fetch_latest_otp()
        if otp:
            current_num = otp["number"]
            if current_num != last_number:
                last_number = current_num
                await send_otp_message(otp)

        await asyncio.sleep(5)


if __name__ == "__main__":
    asyncio.run(main())
