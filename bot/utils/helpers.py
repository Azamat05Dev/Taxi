"""
Yordamchi funksiyalar
"""
import re
from typing import Optional
from datetime import datetime, timedelta


def format_phone(phone: str) -> str:
    """
    Telefon raqamini formatlash
    +998 XX XXX XX XX
    """
    # Faqat raqamlarni olish
    digits = re.sub(r'\D', '', phone)
    
    # 998 bilan boshlanmasa qo'shish
    if not digits.startswith('998'):
        digits = '998' + digits
    
    # Formatlash
    if len(digits) == 12:
        return f"+{digits[:3]} {digits[3:5]} {digits[5:8]} {digits[8:10]} {digits[10:12]}"
    
    return f"+{digits}"


def validate_phone(phone: str) -> bool:
    """Telefon raqamini tekshirish"""
    digits = re.sub(r'\D', '', phone)
    
    # O'zbekiston raqami 12 xonali bo'lishi kerak
    if len(digits) == 9:
        digits = '998' + digits
    
    if len(digits) != 12:
        return False
    
    if not digits.startswith('998'):
        return False
    
    return True


def validate_name(name: str) -> tuple[bool, str]:
    """
    Ismni tekshirish - faqat harflar bo'lishi kerak
    Returns: (is_valid, error_message)
    """
    if not name or len(name.strip()) < 2:
        return False, "Ism kamida 2 ta harf bo'lishi kerak"
    
    # Faqat harflarni tekshirish (kirill va lotin)
    cleaned = name.strip()
    if re.search(r'\d', cleaned):
        return False, "Ismda raqamlar bo'lmasligi kerak"
    
    if len(cleaned) > 50:
        return False, "Ism juda uzun (max 50 belgi)"
    
    return True, ""


def validate_car_brand(brand: str) -> tuple[bool, str]:
    """Mashina rusumini tekshirish"""
    if not brand or len(brand.strip()) < 2:
        return False, "Rusum kamida 2 ta belgi bo'lishi kerak"
    
    if re.search(r'\d', brand):
        return False, "Rusumda raqamlar bo'lmasligi kerak"
    
    return True, ""


def validate_car_year(year_text: str) -> tuple[bool, str, int]:
    """
    Mashina yilini tekshirish
    Returns: (is_valid, error_message, year_value)
    """
    try:
        year = int(year_text.strip())
    except ValueError:
        return False, "Faqat raqam kiriting (masalan: 2020)", 0
    
    current_year = datetime.now().year
    if year < 1990:
        return False, "Mashina juda eski (1990 dan keyin bo'lishi kerak)", 0
    
    if year > current_year + 1:
        return False, f"Yil {current_year} dan katta bo'lishi mumkin emas", 0
    
    return True, "", year


def validate_car_number(number: str) -> bool:
    """
    Mashina raqamini tekshirish
    Formatlar: 01A123BC, 01 123 ABC
    """
    # Bo'shliqlarni olib tashlash
    number = number.replace(' ', '').upper()
    
    # O'zbekiston formatini tekshirish
    pattern = r'^[0-9]{2}[A-Z][0-9]{3}[A-Z]{2,3}$'
    
    return bool(re.match(pattern, number))


def format_car_number(number: str) -> str:
    """Mashina raqamini formatlash"""
    number = number.replace(' ', '').upper()
    
    if len(number) >= 8:
        return f"{number[:2]} {number[2:3]} {number[3:6]} {number[6:]}"
    
    return number


def format_datetime(
    dt: datetime,
    language: str = "uz",
    include_time: bool = True
) -> str:
    """Sana va vaqtni formatlash"""
    months = {
        "uz": ["Yanvar", "Fevral", "Mart", "Aprel", "May", "Iyun",
               "Iyul", "Avgust", "Sentabr", "Oktabr", "Noyabr", "Dekabr"],
        "ru": ["Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
               "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"],
        "kaa": ["Qańtar", "Aqpan", "Nawrız", "Sáwir", "Mamır", "Mavsım",
                "Shilke", "Tamsız", "Qırkúyek", "Qazan", "Qarsha", "Jeltosqan"]
    }
    
    month_names = months.get(language, months["uz"])
    
    day = dt.day
    month = month_names[dt.month - 1]
    year = dt.year
    
    if include_time:
        return f"{day} {month} {year}, {dt.strftime('%H:%M')}"
    else:
        return f"{day} {month} {year}"


def format_duration(minutes: int, language: str = "uz") -> str:
    """Davomiylikni formatlash"""
    if minutes < 60:
        suffixes = {"uz": "daqiqa", "ru": "мин", "kaa": "minut"}
        return f"{minutes} {suffixes.get(language, 'daqiqa')}"
    else:
        hours = minutes // 60
        mins = minutes % 60
        hour_suffixes = {"uz": "soat", "ru": "ч", "kaa": "saat"}
        min_suffixes = {"uz": "daqiqa", "ru": "мин", "kaa": "minut"}
        
        if mins > 0:
            return f"{hours} {hour_suffixes.get(language, 'soat')} {mins} {min_suffixes.get(language, 'daqiqa')}"
        else:
            return f"{hours} {hour_suffixes.get(language, 'soat')}"


def format_distance(km: float, language: str = "uz") -> str:
    """Masofani formatlash"""
    if km < 1:
        meters = int(km * 1000)
        suffixes = {"uz": "m", "ru": "м", "kaa": "m"}
        return f"{meters} {suffixes.get(language, 'm')}"
    else:
        return f"{km:.1f} km"


def generate_referral_code(user_id: int) -> str:
    """Referral kod yaratish"""
    import hashlib
    import string
    
    hash_str = hashlib.md5(str(user_id).encode()).hexdigest()[:6]
    return f"MM{hash_str.upper()}"


def truncate_address(address: str, max_length: int = 50) -> str:
    """Manzilni qisqartirish"""
    if len(address) <= max_length:
        return address
    return address[:max_length - 3] + "..."


def get_greeting(language: str = "uz") -> str:
    """Vaqtga qarab salomlashish"""
    hour = datetime.now().hour
    
    greetings = {
        "uz": {
            "morning": "Xayrli tong",
            "afternoon": "Xayrli kun",
            "evening": "Xayrli kech",
            "night": "Xayrli tun"
        },
        "ru": {
            "morning": "Доброе утро",
            "afternoon": "Добрый день",
            "evening": "Добрый вечер",
            "night": "Доброй ночи"
        },
        "kaa": {
            "morning": "Qayırlı tań",
            "afternoon": "Qayırlı kún",
            "evening": "Qayırlı kesh",
            "night": "Qayırlı tún"
        }
    }
    
    g = greetings.get(language, greetings["uz"])
    
    if 6 <= hour < 12:
        return g["morning"]
    elif 12 <= hour < 17:
        return g["afternoon"]
    elif 17 <= hour < 22:
        return g["evening"]
    else:
        return g["night"]


def mask_phone(phone: str) -> str:
    """Telefon raqamini yashirish (xavfsizlik uchun)"""
    digits = re.sub(r'\D', '', phone)
    
    if len(digits) >= 9:
        return f"+*** *** ** {digits[-2:]}"
    
    return "***"
