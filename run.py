"""
Uygulamayı Başlat
Hem FastAPI hem de Slack Bot'u birlikte çalıştırır
"""

import sys
import os

# Proje root'unu path'e ekle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.main import app
from app.config import config
from app.database import init_db
from app.scheduler.jobs import start_scheduler
import uvicorn


def main():
    """
    Ana başlatma fonksiyonu
    """
    print("=" * 60)
    print("Daily Standup Bot Baslatiliyor...")
    print("=" * 60)
    
    # Yapılandırmayı kontrol et
    if not config.validate():
        print("❌ HATA: Gerekli yapılandırma eksik!")
        print("Lütfen .env dosyasını kontrol edin.")
        print("\nGerekli değişkenler:")
        print("  - SLACK_BOT_TOKEN")
        print("  - SLACK_SIGNING_SECRET")
        print("  - DATABASE_URL")
        return
    
    print("✅ Yapılandırma OK")
    
    # Veritabanını başlat
    print("📦 Veritabanı başlatılıyor...")
    try:
        init_db()
        print("✅ Veritabanı OK")
    except Exception as e:
        print(f"❌ Veritabanı hatası: {e}")
        return
    
    # Scheduler'ı başlat
    print("⏰ Scheduler başlatılıyor...")
    try:
        start_scheduler()
        print("✅ Scheduler OK")
    except Exception as e:
        print(f"❌ Scheduler hatası: {e}")
        return
    
    # Slack event handler'ları yükle
    print("🔌 Slack handler'ları yükleniyor...")
    try:
        # Import ederek handler'ları kaydet
        from app.slack import bot, commands, events, test_command
        print("✅ Slack handler'ları OK")
    except Exception as e:
        print(f"❌ Slack handler hatası: {e}")
        return
    
    print("\n" + "=" * 60)
    print("🚀 Uygulama Hazır!")
    print("=" * 60)
    print(f"📍 API Server: http://{config.API_HOST}:{config.API_PORT}")
    print(f"📍 Docs: http://{config.API_HOST}:{config.API_PORT}/docs")
    print(f"🌍 Environment: {config.APP_ENV}")
    print("=" * 60)
    print("\n💡 İpucu: Slack App ayarlarında webhook URL'lerini ayarlamayı unutmayın!")
    print("   - Events: http://your-domain.com/slack/events")
    print("   - Commands: http://your-domain.com/slack/commands")
    print("   - Interactions: http://your-domain.com/slack/interactions")
    print("\n🛑 Durdurmak için: Ctrl+C\n")
    
    # FastAPI uygulamasını başlat
    try:
        uvicorn.run(
            app,
            host=config.API_HOST,
            port=config.API_PORT,
            log_level="info" if config.is_production() else "debug"
        )
    except KeyboardInterrupt:
        print("\n\n🛑 Uygulama durduruluyor...")
        from app.scheduler.jobs import stop_scheduler
        stop_scheduler()
        print("👋 Görüşmek üzere!")


if __name__ == "__main__":
    main()
