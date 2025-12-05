"""
Uygulama Yapılandırması
Tüm ayarlar ve çevre değişkenleri burada yönetilir
"""

import os
from typing import Optional
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv()


class Config:
    """Uygulama yapılandırma sınıfı"""
    
    # Slack Ayarları
    SLACK_BOT_TOKEN: str = os.getenv("SLACK_BOT_TOKEN", "")
    SLACK_SIGNING_SECRET: str = os.getenv("SLACK_SIGNING_SECRET", "")
    SLACK_CLIENT_ID: str = os.getenv("SLACK_CLIENT_ID", "")
    SLACK_CLIENT_SECRET: str = os.getenv("SLACK_CLIENT_SECRET", "")
    
    # Veritabanı
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./standup_bot.db")
    
    # Uygulama
    APP_ENV: str = os.getenv("APP_ENV", "development")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    API_HOST: str = os.getenv("API_HOST", "0.0.0.0")
    API_PORT: int = int(os.getenv("API_PORT", "8000"))
    
    # Standup Varsayılan Ayarları
    DEFAULT_STANDUP_TIME: str = os.getenv("DEFAULT_STANDUP_TIME", "09:30")
    DEFAULT_TIMEZONE: str = os.getenv("DEFAULT_TIMEZONE", "Europe/Istanbul")
    
    # Standup Soruları (Türkçe)
    DEFAULT_QUESTIONS = [
        "Dün neler yaptın? 📝",
        "Bugün neler yapacaksın? 🎯",
        "Önünde bir engel var mı? 🚧"
    ]
    
    # Stripe Ödeme
    STRIPE_SECRET_KEY: str = os.getenv("STRIPE_SECRET_KEY", "")
    STRIPE_WEBHOOK_SECRET: str = os.getenv("STRIPE_WEBHOOK_SECRET", "")
    
    # Fiyatlandırma Planları
    PRICING_PLANS = {
        "free": {
            "name": "Ücretsiz",
            "max_members": 5,
            "price": 0,
            "features": ["5 kişiye kadar", "Temel raporlar", "7 gün geçmiş"]
        },
        "team": {
            "name": "Takım",
            "max_members": 20,
            "price": 29,
            "features": ["20 kişiye kadar", "Gelişmiş raporlar", "30 gün geçmiş", "CSV export"]
        },
        "business": {
            "name": "İşletme",
            "max_members": 100,
            "price": 99,
            "features": ["100 kişiye kadar", "Tüm özellikler", "Sınırsız geçmiş", "API erişimi"]
        }
    }
    
    # AWS Ayarları (Serverless deployment için)
    AWS_REGION: str = os.getenv("AWS_REGION", "eu-central-1")
    AWS_ACCESS_KEY_ID: Optional[str] = os.getenv("AWS_ACCESS_KEY_ID")
    AWS_SECRET_ACCESS_KEY: Optional[str] = os.getenv("AWS_SECRET_ACCESS_KEY")
    
    @classmethod
    def is_production(cls) -> bool:
        """Üretim ortamında mı kontrol et"""
        return cls.APP_ENV == "production"
    
    @classmethod
    def validate(cls) -> bool:
        """Gerekli yapılandırmaların varlığını kontrol et"""
        required = [
            cls.SLACK_BOT_TOKEN,
            cls.SLACK_SIGNING_SECRET,
            cls.DATABASE_URL
        ]
        return all(required)


# Global config instance
config = Config()
