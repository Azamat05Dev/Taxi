# 🚕 Manzilden Manzilge - Taxi Bot

Qoraqalpog'iston uchun professional Telegram taxi bot

## ✨ Funksiyalar

### 👤 Yo'lovchilar uchun
- 📍 GPS orqali joylashuvni aniqlash
- 🎯 Manzilni kiritish
- 🚗 Mashina sinfini tanlash (Ekonom, Komfort, Premium)
- 💰 Narxni oldindan ko'rish
- 💳 To'lov usulini tanlash (Naqd, Click, Payme)
- 📜 Sayohatlar tarixi
- ⭐ Haydovchini baholash
- 🎁 Promo kodlar va bonuslar

### 🚗 Haydovchilar uchun
- 📋 Yangi buyurtmalarni ko'rish
- ✅ Buyurtmalarni qabul qilish
- 🗺️ Navigatsiya
- 📊 Statistika va daromad
- 💰 Balans kuzatuvi
- 🟢/🔴 Online/Offline rejimi

### 👨‍💼 Adminlar uchun
- 📊 Dashboard
- 👥 Foydalanuvchilarni boshqarish
- 🚗 Haydovchilarni tasdiqlash
- 📋 Buyurtmalarni kuzatish
- 🎁 Promo kodlar yaratish
- ⚙️ Sozlamalar

## 🚀 O'rnatish

### 1. Repository klonlash
```bash
git clone https://github.com/your-username/manzilden-manzilge.git
cd manzilden-manzilge
```

### 2. Virtual environment yaratish
```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Linux/Mac
source venv/bin/activate
```

### 3. Kutubxonalarni o'rnatish
```bash
pip install -r requirements.txt
```

### 4. .env faylini sozlash
```bash
copy .env.example .env
```

`.env` faylini oching va quyidagi qiymatlarni kiriting:
```env
BOT_TOKEN=your_bot_token_here  # @BotFather dan oling
ADMIN_IDS=123456789            # Sizning Telegram ID
```

### 5. Botni ishga tushirish
```bash
python -m bot.main
```

## 📁 Loyiha strukturasi

```
Manzilden_Manzilge/
├── bot/
│   ├── __init__.py
│   ├── main.py              # Bot entry point
│   ├── config.py            # Konfiguratsiya
│   │
│   ├── database/
│   │   ├── base.py          # SQLAlchemy base
│   │   ├── session.py       # Database session
│   │   └── models/          # Database modellari
│   │
│   ├── handlers/
│   │   ├── passenger/       # Yo'lovchi handlerlari
│   │   ├── driver/          # Haydovchi handlerlari
│   │   └── admin/           # Admin handlerlari
│   │
│   ├── keyboards/           # Klaviaturalar
│   ├── states/              # FSM states
│   ├── services/            # Business logic
│   ├── utils/               # Yordamchi funksiyalar
│   └── locales/             # Tarjimalar (UZ, RU, KAA)
│
├── requirements.txt
├── .env.example
└── README.md
```

## 🌐 Tillar

Bot 3 tilda ishlaydi:
- 🇺🇿 O'zbekcha
- 🇷🇺 Русский
- 🇺🇿 Qaraqalpaqsha

## 💰 Narxlar

Sozlamalar `.env` faylida:
```env
BASE_FARE=5000        # Boshlang'ich narx (so'm)
PRICE_PER_KM=2000     # Har km uchun (so'm)
MIN_FARE=8000         # Minimal narx (so'm)
DRIVER_COMMISSION=15  # Komissiya (%)
```

## 📞 Bog'lanish

- Telegram: @ManzildenManzilge_Support
- Email: support@manzildenmanzilge.uz

## 📄 Litsenziya

MIT License

---

Made with ❤️ for Qoraqalpog'iston
