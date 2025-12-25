"""
Ko'p tillilik uchun i18n moduli
"""
import json
from pathlib import Path
from typing import Dict, Optional
from loguru import logger

from bot.config import settings


class I18n:
    """Tarjimalar sinfi"""
    
    def __init__(self):
        self.translations: Dict[str, Dict] = {}
        self._load_translations()
    
    def _load_translations(self):
        """Barcha tarjimalarni yuklash"""
        locales_dir = Path(__file__).parent.parent / "locales"
        
        for lang_file in locales_dir.glob("*.json"):
            lang_code = lang_file.stem
            try:
                with open(lang_file, "r", encoding="utf-8") as f:
                    self.translations[lang_code] = json.load(f)
                logger.info(f"Loaded translations for: {lang_code}")
            except Exception as e:
                logger.error(f"Failed to load {lang_file}: {e}")
    
    def get(
        self, 
        key: str, 
        language: str = "uz",
        **kwargs
    ) -> str:
        """
        Tarjimani olish
        
        Args:
            key: Kalit (masalan: "welcome_message")
            language: Til kodi
            **kwargs: Formatlovchi parametrlar
            
        Returns:
            Tarjima qilingan matn
        """
        # Til mavjudligini tekshirish
        if language not in self.translations:
            language = "uz"  # Default
        
        lang_dict = self.translations.get(language, {})
        
        # Ichma-ich kalitlarni qo'llab-quvvatlash: "main.welcome"
        keys = key.split(".")
        value = lang_dict
        
        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
            else:
                value = None
                break
        
        if value is None:
            # Default tildan qidirish
            value = self.translations.get("uz", {})
            for k in keys:
                if isinstance(value, dict):
                    value = value.get(k)
                else:
                    value = None
                    break
        
        if value is None:
            return key  # Kalit topilmasa, kalitni qaytarish
        
        if not isinstance(value, str):
            return key
        
        # Formatlovchi parametrlarni qo'llash
        if kwargs:
            try:
                value = value.format(**kwargs)
            except KeyError:
                pass
        
        return value
    
    def t(self, key: str, language: str = "uz", **kwargs) -> str:
        """Qisqa alias"""
        return self.get(key, language, **kwargs)


# Global instance
i18n = I18n()


def t(key: str, language: str = "uz", **kwargs) -> str:
    """Shortcut funksiya"""
    return i18n.get(key, language, **kwargs)
