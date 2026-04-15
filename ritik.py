import requests, time, os, subprocess, json, re, threading

# ================= CONFIG =================
BOT_TOKEN = "8721487383:AAFzppERzjgaUC18FvktMektRnUf5OP5RO0"   # <-- Apna Telegram Bot Token yahan dalein
DOWNLOAD_DIR = "downloads"
os.makedirs(DOWNLOAD_DIR, exist_ok=True)
# ========================================

BASE_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"
user_data = {}
upload_status = {} # Uploading track karne ke liye

def api(method, data=None, files=None):
    try:
        return requests.post(BASE_URL + "/" + method, data=data, files=files, timeout=600).json()
    except Exception as e:
        print(f"API Error: {e}")
        return {}

def send(chat_id, text, markup=None):
    d = {"chat_id": chat_id, "text": text, "parse_mode": "HTML", "disable_web_page_preview": True}
    if markup:
        d["reply_markup"] = json.dumps(markup)
    return api("sendMessage", d)

def edit(chat_id, mid, text, markup=None):
    d = {"chat_id": chat_id, "message_id": mid, "text": text, "parse_mode": "HTML"}
    if markup:
        d["reply_markup"] = json.dumps(markup)
    api("editMessageText", d)

def action(chat_id, act):
    api("sendChatAction", {"chat_id": chat_id, "action": act})

# ===== STYLISH ANIMATION =====
def stylish_animation(chat_id, mid):
    frames = [
        "⏳ <b>Initializing...</b>\n[▯▯▯▯▯▯▯▯▯▯] 0%",
        "🚀 <b>Bypassing Servers...</b>\n[█████▯▯▯▯▯] 50%",
        "🔥 <b>Preparing Download...</b>\n[██████████] 100%"
    ]
    for frame in frames:
        edit(chat_id, mid, f"{frame}\n\n<i>💻 By RITIK hacker</i>")
        time.sleep(0.5)

# ===== DOWNLOAD + FIX (SUPERFAST MODE) =====
def download(url, q, chat_id):
    if q == "HQ":
        fmt = "bestvideo[ext=mp4]+bestaudio[ext=m4a]/best"
    else:
        fmt = "best[ext=mp4][height<=480]/best"

    temp_file = f"{DOWNLOAD_DIR}/temp_{chat_id}.mp4"
    final_file = f"{DOWNLOAD_DIR}/final_{chat_id}.mp4"

    if os.path.exists(temp_file): os.remove(temp_file)
    if os.path.exists(final_file): os.remove(final_file)

    # Fast Download Command
    cmd = [
        "yt-dlp",
        "-f", fmt,
        "--external-downloader", "aria2c", 
        "--external-downloader-args", "-x 16 -s 16 -k 1M", 
        "--merge-output-format", "mp4",
        "--no-playlist",
        "-o", temp_file,
        url
    ]

    try:
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL)
    except Exception as e:
        return None

    # Fix Video (4 CPU Threads + Extra Compression for Speed)
    fix_cmd = [
        "ffmpeg", "-y",
        "-threads", "4",
        "-i", temp_file,
        "-c:v", "libx264",
        "-preset", "ultrafast", 
        "-crf", "30", # CRF 30 file size chota karega, upload jaldi hoga
        "-pix_fmt", "yuv420p",
        "-c:a", "aac",
        final_file
    ]

    try:
        subprocess.run(fix_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception as e:
        return None

    if os.path.exists(final_file):
        if os.path.exists(temp_file): os.remove(temp_file)
        return final_file
    return None

# ===== LIVE UPLOAD ETA THREAD =====
def live_eta_updater(chat_id, mid, file_size_mb):
    # Phone net speed estimate (approx 1.5 MB/sec)
    estimated_speed = 1.5 
    total_time = int(file_size_mb / estimated_speed)
    if total_time < 3: total_time = 3

    start_time = time.time()
    
    while upload_status.get(chat_id, False):
        elapsed = int(time.time() - start_time)
        remaining = total_time - elapsed
        
        if remaining > 0:
            time_str = f"{remaining} sec"
            perc = min(int((elapsed / total_time) * 100), 98) # max 98% tak dikhayega fake bar
        else:
            time_str = "Almost done..."
            perc = 99

        # Progress bar drawing
        filled = int(perc / 10)
        bar = "█" * filled + "▯" * (10 - filled)

        msg = f"📤 <b>Uploading to Telegram...</b>\n📦 Size: <b>{file_size_mb:.2f} MB</b>\n\n"
        msg += f"🚀 Progress: [{bar}] {perc}%\n⏱️ ETA: <b>{time_str}</b>\n\n<i>💻 By RITIK hacker</i>"
        
        try:
            edit(chat_id, mid, msg)
        except:
            pass # Ignore telegram flood wait errors
        
        time.sleep(3) # Har 3 second me update karega

# ===== UPLOAD VIDEO =====
def send_video(chat_id, path, mid):
    file_size = os.path.getsize(path) / (1024 * 1024)
    
    if file_size > 49.5:
        edit(chat_id, mid, "❌ <b>Upload Failed!</b>\n\nTelegram normal bots par 50MB se badi file allow nahi karta. Kripya 'LOW 480p' select karein.")
        return False

    # Start Live ETA Thread
    upload_status[chat_id] = True
    updater = threading.Thread(target=live_eta_updater, args=(chat_id, mid, file_size))
    updater.start()

    try:
        with open(path, "rb") as v:
            response = requests.post(
                BASE_URL + "/sendVideo",
                data={
                    "chat_id": chat_id, 
                    "caption": f"🎬 <b>Download Complete!</b> ✅\n📦 Size: {file_size:.2f} MB\n🔥 <i>Downloaded via RITIK hacker Bot</i>", 
                    "parse_mode": "HTML"
                },
                files={"video": v},
                timeout=600 
            ).json()
            
        # Stop ETA Thread
        upload_status[chat_id] = False
        updater.join()

        if response.get("ok"):
            return True
        else:
            err = response.get('description', 'Unknown Error')
            edit(chat_id, mid, f"❌ Telegram API Rejected:\n{err}")
            return False
            
    except Exception as e:
        upload_status[chat_id] = False
        edit(chat_id, mid, f"❌ Server Upload Error: {e}")
        return False

# ===== MAIN LOOP =====
def main():
    offset = None
    print("===============================")
    print("🤖 RITIK HACKER BOT (WITH LIVE ETA) RUNNING!")
    print("===============================")

    while True:
        try:
            updates = api("getUpdates", {"offset": offset, "timeout": 30})
            
            if not updates or "result" not in updates:
                time.sleep(2)
                continue

            for u in updates.get("result", []):
                offset = u["update_id"] + 1

                # ====== BUTTON CLICKS ======
                if "callback_query" in u:
                    cq = u["callback_query"]
                    api("answerCallbackQuery", {"callback_query_id": cq["id"]})

                    chat_id = cq["message"]["chat"]["id"]
                    mid = cq["message"]["message_id"]
                    data = cq["data"]

                    if chat_id not in user_data:
                        edit(chat_id, mid, "❌ Session expired. Naya link bhejein.")
                        continue

                    if data.startswith("PLAT_"):
                        platform = data.split("_")[1]
                        user_data[chat_id]["platform"] = platform
                        
                        markup = {"inline_keyboard": [
                            [{"text": "🔥 HIGH (1080p)", "callback_data": "DL_HQ"}],
                            [{"text": "⚡ LOW (480p/Fast)", "callback_data": "DL_LQ"}],
                            [{"text": "❌ Cancel", "callback_data": "CANCEL"}]
                        ]}
                        edit(chat_id, mid, f"✅ <b>Platform Selected.</b>\nAb apne video ki Quality select karein:", markup)

                    elif data.startswith("DL_"):
                        q = data.split("_")[1]
                        url = user_data[chat_id].get("url")

                        stylish_animation(chat_id, mid)
                        edit(chat_id, mid, f"📥 <b>Downloading & Optimizing...</b> ⚡\n⚠️ Kripya bot ko block na karein.\n\n<i>💻 By RITIK hacker</i>")

                        video = download(url, q, chat_id)

                        if video:
                            success = send_video(chat_id, video, mid)
                            if success:
                                edit(chat_id, mid, "✅ <b>Successfully Sent!</b>\nEnjoy your video.\n\n<i>💻 By RITIK hacker</i>")
                            if os.path.exists(video):
                                os.remove(video)
                        else:
                            edit(chat_id, mid, "❌ <b>Download Failed!</b>\nLink private ho sakti hai ya invalid hai.")

                        user_data.pop(chat_id, None)

                    elif data == "CANCEL":
                        edit(chat_id, mid, "🚫 Action Cancelled by User.")
                        user_data.pop(chat_id, None)

                # ====== TEXT MESSAGES ======
                if "message" in u:
                    chat_id = u["message"]["chat"]["id"]
                    text = u["message"].get("text", "")

                    if text.startswith("/start"):
                        welcome_msg = """<b>⚡ WELCOME TO RITIK HACKER BOT ⚡</b>

👋 Hello Bhai! Main ek advanced video downloader bot hoon.
Aap mujhe kisi bhi platform ka video link bhej sakte hain aur main use seedha yahan upload kar dunga.

👨‍💻 <b>Developer & Owner:</b> <i>RITIK hacker</i>
🚀 <b>Features:</b> Superfast Download & Live Upload ETA Tracker

👉 <b>Kaise Use Karein?</b>
Bas mujhe koi bhi video ka link copy karke send karo!"""
                        send(chat_id, welcome_msg)

                    elif any(domain in text for domain in ["http", "youtu", "insta", "facebook", "fb.watch", "terabox"]):
                        url_match = re.search(r'(https?://[^\s]+)', text)
                        if url_match:
                            url = url_match.group(1)
                            user_data[chat_id] = {"url": url}

                            markup = {"inline_keyboard": [
                                [{"text": "🔴 YouTube", "callback_data": "PLAT_YT"}, {"text": "📸 Instagram", "callback_data": "PLAT_IG"}],
                                [{"text": "📘 Facebook", "callback_data": "PLAT_FB"}, {"text": "📦 TeraBox", "callback_data": "PLAT_TERA"}],
                                [{"text": "🌐 Any Other Link", "callback_data": "PLAT_OTHER"}]
                            ]}
                            send(chat_id, f"🔗 <b>Link Detected!</b>\n\nKaha ki video hai? Niche diye gaye option me se Platform select karein 👇", markup)
                        else:
                            send(chat_id, "❌ Valid link nahi mili.")
                    else:
                        send(chat_id, "❗ Mujhe sirf video ka Link bhejein.\n\n<i>(e.g., YouTube, Instagram, Facebook)</i>")

        except Exception as e:
            print(f"Main Loop Error: {e}")
            time.sleep(2)

if __name__ == "__main__":
    main()