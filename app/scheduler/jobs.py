"""
Zamanlayıcı - Scheduled Jobs
APScheduler ile günlük standup'ları otomatik başlat
"""

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
from datetime import datetime
import pytz

from app.database import SessionLocal
from app.models import Team, StandupConfig
from app.services.standup import trigger_standup, send_reminders


# Global scheduler instance
scheduler = BackgroundScheduler()


def schedule_standup_job(team_id: int, time_str: str, timezone_str: str):
    """
    Bir takım için standup job'ı zamanla
    
    Args:
        team_id: Takım ID
        time_str: Saat (HH:MM formatında)
        timezone_str: Timezone (örn: Europe/Istanbul)
    """
    hour, minute = map(int, time_str.split(':'))
    timezone = pytz.timezone(timezone_str)
    
    # Job ID
    job_id = f"standup_team_{team_id}"
    
    # Mevcut job'ı kaldır (varsa)
    if scheduler.get_job(job_id):
        scheduler.remove_job(job_id)
    
    # Yeni job ekle
    trigger = CronTrigger(
        hour=hour,
        minute=minute,
        timezone=timezone
    )
    
    scheduler.add_job(
        func=run_standup_for_team,
        trigger=trigger,
        args=[team_id],
        id=job_id,
        name=f"Daily Standup - Team {team_id}",
        replace_existing=True
    )
    
    print(f"✅ Standup job zamanlandı: Team {team_id} - {time_str} {timezone_str}")


def run_standup_for_team(team_id: int):
    """
    Belirli bir takım için standup çalıştır
    
    Args:
        team_id: Takım ID
    """
    print(f"🚀 Standup başlatılıyor: Team {team_id}")
    
    db = SessionLocal()
    try:
        session_id = trigger_standup(team_id, db)
        print(f"✅ Standup başlatıldı: Session {session_id}")
        
        # 1 saat sonra hatırlatma gönder (scheduler'a ekle)
        from datetime import timedelta
        reminder_time = datetime.now() + timedelta(hours=1)
        
        scheduler.add_job(
            func=send_reminder_for_session,
            trigger='date',
            run_date=reminder_time,
            args=[session_id],
            id=f"reminder_session_{session_id}"
        )
        
    except Exception as e:
        print(f"❌ Standup başlatılırken hata (Team {team_id}): {e}")
    finally:
        db.close()


def send_reminder_for_session(session_id: int):
    """
    Belirli bir session için hatırlatma gönder
    
    Args:
        session_id: Session ID
    """
    print(f"⏰ Hatırlatma gönderiliyor: Session {session_id}")
    
    db = SessionLocal()
    try:
        count = send_reminders(session_id, db)
        print(f"✅ {count} kişiye hatırlatma gönderildi")
    except Exception as e:
        print(f"❌ Hatırlatma gönderilirken hata: {e}")
    finally:
        db.close()


def load_all_team_schedules():
    """
    Tüm takımların standup zamanlamalarını yükle
    Uygulama başlangıcında çağrılır
    """
    db = SessionLocal()
    try:
        configs = db.query(StandupConfig).filter(StandupConfig.enabled == True).all()
        
        for config in configs:
            schedule_standup_job(
                team_id=config.team_id,
                time_str=config.time,
                timezone_str=config.timezone
            )
        
        print(f"✅ {len(configs)} takım için standup zamanlaması yüklendi")
        
    finally:
        db.close()


def start_scheduler():
    """
    Scheduler'ı başlat
    """
    if not scheduler.running:
        # Tüm takım zamanlamalarını yükle
        load_all_team_schedules()
        
        # Scheduler'ı başlat
        scheduler.start()
        print("⚡ Scheduler başlatıldı")
    else:
        print("⚠️  Scheduler zaten çalışıyor")


def stop_scheduler():
    """
    Scheduler'ı durdur
    """
    if scheduler.running:
        scheduler.shutdown()
        print("🛑 Scheduler durduruldu")
