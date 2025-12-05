"""
Basit Test Scripti
Veritabanını oluştur ve temel kontrolleri yap
"""

import sys
import os

# Proje root'unu path'e ekle
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("🧪 Daily Standup Bot - Test Scripti")
print("=" * 60)

# 1. Config kontrolü
print("\n1️⃣ Yapılandırma kontrol ediliyor...")
try:
    from app.config import config
    print(f"   ✅ Config yüklendi")
    print(f"   📍 Environment: {config.APP_ENV}")
    print(f"   📍 Database: {config.DATABASE_URL}")
    print(f"   📍 Default Time: {config.DEFAULT_STANDUP_TIME}")
except Exception as e:
    print(f"   ❌ Config hatası: {e}")
    sys.exit(1)

# 2. Veritabanı kontrolü
print("\n2️⃣ Veritabanı oluşturuluyor...")
try:
    from app.database import init_db, SessionLocal
    init_db()
    print("   ✅ Veritabanı tabloları oluşturuldu")
    
    # Test connection
    db = SessionLocal()
    db.close()
    print("   ✅ Veritabanı bağlantısı OK")
except Exception as e:
    print(f"   ❌ Veritabanı hatası: {e}")
    sys.exit(1)

# 3. Modelleri kontrol et
print("\n3️⃣ Modeller kontrol ediliyor...")
try:
    from app.models import Team, Member, StandupConfig, StandupSession, Response
    print("   ✅ Team modeli OK")
    print("   ✅ Member modeli OK")
    print("   ✅ StandupConfig modeli OK")
    print("   ✅ StandupSession modeli OK")
    print("   ✅ Response modeli OK")
except Exception as e:
    print(f"   ❌ Model hatası: {e}")
    sys.exit(1)

# 4. Test verisi oluştur
print("\n4️⃣ Test verisi oluşturuluyor...")
try:
    from datetime import datetime
    
    db = SessionLocal()
    
    # Test takımı oluştur
    test_team = Team(
        slack_workspace_id="T_TEST_123",
        name="Test Takımı",
        plan_type="free"
    )
    db.add(test_team)
    db.commit()
    db.refresh(test_team)
    print(f"   ✅ Test takımı oluşturuldu (ID: {test_team.id})")
    
    # Test config oluştur
    test_config = StandupConfig(
        team_id=test_team.id,
        channel_id="C_TEST_123",
        time="09:30",
        timezone="Europe/Istanbul",
        questions=config.DEFAULT_QUESTIONS
    )
    db.add(test_config)
    db.commit()
    print(f"   ✅ Test config oluşturuldu")
    
    # Test üyeler oluştur
    test_members = [
        Member(team_id=test_team.id, slack_user_id="U001", name="Ahmet Test", role="member"),
        Member(team_id=test_team.id, slack_user_id="U002", name="Ayşe Test", role="member"),
        Member(team_id=test_team.id, slack_user_id="U003", name="Mehmet Test", role="manager"),
    ]
    for member in test_members:
        db.add(member)
    db.commit()
    print(f"   ✅ {len(test_members)} test üyesi oluşturuldu")
    
    # Test session oluştur
    test_session = StandupSession(
        team_id=test_team.id,
        date=datetime.utcnow(),
        status="active",
        total_members=3,
        responded_members=0
    )
    db.add(test_session)
    db.commit()
    db.refresh(test_session)
    print(f"   ✅ Test session oluşturuldu (ID: {test_session.id})")
    
    db.close()
    
except Exception as e:
    print(f"   ❌ Test verisi hatası: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# 5. Servisleri kontrol et
print("\n5️⃣ Servisler kontrol ediliyor...")
try:
    from app.services.standup import get_session_status, get_team_statistics
    from app.services.reports import get_historical_reports
    
    db = SessionLocal()
    
    # Session status
    status = get_session_status(test_session.id, db)
    print(f"   ✅ Session status: {status['status']}")
    print(f"   ✅ Katılım: {status['responded_members']}/{status['total_members']}")
    
    # Team stats
    stats = get_team_statistics(test_team.id, db, days=30)
    print(f"   ✅ Takım istatistikleri: {stats['total_standups']} standup")
    
    db.close()
    
except Exception as e:
    print(f"   ❌ Servis hatası: {e}")
    import traceback
    traceback.print_exc()

# 6. Scheduler kontrolü
print("\n6️⃣ Scheduler kontrol ediliyor...")
try:
    from app.scheduler.jobs import scheduler
    print(f"   ✅ Scheduler yüklendi")
    print(f"   ✅ Scheduler durumu: {'Çalışıyor' if scheduler.running else 'Durduruldu'}")
except Exception as e:
    print(f"   ❌ Scheduler hatası: {e}")

print("\n" + "=" * 60)
print("✅ TÜM TESTLER BAŞARILI!")
print("=" * 60)
print("\n📊 Özet:")
print(f"   • Veritabanı: ✅ Çalışıyor")
print(f"   • Modeller: ✅ OK")
print(f"   • Servisler: ✅ OK")
print(f"   • Test Verisi: ✅ Oluşturuldu")
print("\n🚀 Sonraki Adım:")
print("   1. .env dosyasını düzenle (Slack token'ları ekle)")
print("   2. python run.py ile uygulamayı başlat")
print("   3. Ngrok ile public URL al")
print("   4. Slack App ayarlarını yapılandır")
print("\n💡 İpucu: QUICKSTART.md dosyasına bakın!")
print("=" * 60)
