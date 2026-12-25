import os
import json
from datetime import datetime

import feedparser
import requests
from google import genai

client = genai.Client(api_key=os.environ["GEMINI_API_KEY"])
MODEL = "gemini-3.5-flash"  # xato chiqsa, AI Studio "Get code" bo'limidagi nomni qo'ying

BOT_GOALS = """
- Bot foydalanuvchilarga AI xizmatlar orqali yangi funksiyalar beradi: matn, rasm, video, masala yechish, slayd va sayt yaratish.
- Yangi g'oya quyidagilardan biri bo'lsa qo'shilsin: yangi model yoki API chiqqan, bepul yoki arzon tarif bor, va bot uni o'zbek/rus/ingliz tilida foydalanuvchiga taklif qila oladi.
- Video, rasm yoki sayt yaratish kabi funksiyalar ustuvor.
- To'lov talab qiladigan yoki litsenziyasi noaniq modellar rad etilsin.
- Botni Render'da ishlatish mumkin bo'lishi kerak, og'ir va qimmat modellar rad etilsin.
"""

SCOUT = (
    "Sen AI yangiliklar kuzatuvchisisan. Berilgan sarlavhalardan botga yangi funksiya "
    "qo'shishga mos 3-5 ta g'oya tanla: yangi model, API yoki bepul tarif. Har biriga: "
    "nima chiqdi, bepul yoki arzonmi, botga qanday funksiya bo'lishi mumkin."
)
JUDGE = (
    "Sen baholovchisan. Kuzatuvchining g'oyalarini bot maqsadlari bo'yicha solishtir. "
    "Faqat mosini qoldir va har biri uchun sababini yoz."
)

def ask(system, text):
    r = client.models.generate_content(
        model=MODEL,
        contents=text,
        config={"system_instruction": system},
    )
    return r.text

def send_telegram(text):
    requests.post(
        f"https://api.telegram.org/bot{os.environ['BOT_TOKEN']}/sendMessage",
        data={"chat_id": os.environ["ADMIN_ID"], "text": text[:4000]},
        timeout=30,
    )

def save_status(result, bot_text):
    with open("status.json", "w", encoding="utf-8") as f:
        json.dump({
            "updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "result": result,
            "agents": {
                "Bot": {"status": "idle", "text": bot_text},
                "Kuzatuvchi": {"status": "idle", "text": "Yangilik topdi"},
                "Baholovchi": {"status": "idle", "text": "Baholadi"},
            },
        }, f, ensure_ascii=False, indent=2)

FEEDS = [
    "https://www.theverge.com/rss/index.xml",
    "https://techcrunch.com/feed/",
    "http://feeds.bbci.co.uk/news/technology/rss.xml",
]

titles = []
for url in FEEDS:
    for e in feedparser.parse(url).entries[:10]:
        titles.append(f"- {e.title} ({e.link})")

if not titles:
    save_status("Yangiliklar topilmadi.", "Xato: RSS bo'sh")
    raise SystemExit("Yangiliklar topilmadi. RSS manzillarni tekshiring.")

ideas = ask(SCOUT, "\n".join(titles))
final = ask(JUDGE, f"Bot maqsadlari:\n{BOT_GOALS}\n\nG'oyalar:\n{ideas}")

message = "=== Kuzatuvchi g'oyalari ===\n" + ideas + "\n\n=== Baholovchi tavsiyasi ===\n" + final
print(message)
send_telegram(message)
save_status(final, "Xabar yuborildi")
