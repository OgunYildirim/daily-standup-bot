"""
Standup Timeout Scheduler
30 dakika sonra otomatik rapor gönder (cevap vermeyenlerle birlikte)
"""

from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
from app.database import SessionLocal
from app.models import StandupSession, Response, Member, Team
from slack_sdk import WebClient
from app.config import config

# Global scheduler
timeout_scheduler = BackgroundScheduler()
timeout_scheduler.start()

def schedule_timeout_report(session_id: int, timeout_minutes: int = 30):
    """
    Session için timeout raporu planla
    
    Args:
        session_id: Session ID
        timeout_minutes: Kaç dakika sonra (varsayılan 30)
    """
    run_time = datetime.now() + timedelta(minutes=timeout_minutes)
    
    timeout_scheduler.add_job(
        send_timeout_report,
        'date',
        run_date=run_time,
        args=[session_id],
        id=f"timeout_{session_id}",
        replace_existing=True
    )
    
    print(f"⏰ Session {session_id} için {timeout_minutes} dakika sonra timeout raporu planlandı.")


def send_timeout_report(session_id: int):
    """
    Timeout raporu gönder - cevap vermeyenlerle birlikte
    
    Args:
        session_id: Session ID
    """
    db = SessionLocal()
    try:
        # Session'ı al
        session = db.query(StandupSession).filter(StandupSession.id == session_id).first()
        if not session:
            db.close()
            return
        
        # Zaten tamamlanmışsa (herkes cevap verdiyse) atla
        if session.status == "completed":
            db.close()
            print(f"Session {session_id} zaten tamamlanmış, timeout raporu atlandı.")
            return
        
        # Session'ı tamamlandı olarak işaretle
        session.status = "completed"
        db.commit()
        
        # Takımı al
        team = db.query(Team).filter(Team.id == session.team_id).first()
        if not team:
            db.close()
            return
        
        # Admin/Manager'ları bul
        managers = db.query(Member).filter(
            Member.team_id == team.id,
            Member.role.in_(["manager", "admin"])
        ).all()
        
        if not managers:
            db.close()
            return
        
        # Cevapları al
        responses = db.query(Response).filter(Response.session_id == session_id).all()
        
        # Tüm üyeleri al (admin/manager hariç)
        all_members = db.query(Member).filter(
            Member.team_id == session.team_id,
            Member.active == True,
            ~Member.role.in_(["admin", "manager"])
        ).all()
        
        # Cevap vermeyenleri bul
        responded_member_ids = [r.member_id for r in responses]
        not_responded = [m for m in all_members if m.id not in responded_member_ids]
        
        # Tarih formatla
        gun_isimleri = {
            0: "Pazartesi", 1: "Salı", 2: "Çarşamba",
            3: "Perşembe", 4: "Cuma", 5: "Cumartesi", 6: "Pazar"
        }
        ay_isimleri = {
            1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan",
            5: "Mayıs", 6: "Haziran", 7: "Temmuz", 8: "Ağustos",
            9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
        }
        
        gun_adi = gun_isimleri[session.date.weekday()]
        ay_adi = ay_isimleri[session.date.month]
        tarih_str = f"{session.date.day} {ay_adi} {session.date.year}, {gun_adi}"
        
        katilim_orani = int((len(responses) / len(all_members) * 100)) if all_members else 0
        
        message = f"""━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
⏰ *STANDUP SÜRESİ DOLDU*
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📅 *Tarih:* {tarih_str}
👥 *Katılım:* {len(responses)}/{len(all_members)} kişi ({katilim_orani}%)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 *DAILY STANDUP RAPORU*
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""
        
        if responses:
            for i, resp in enumerate(responses, 1):
                member = db.query(Member).filter(Member.id == resp.member_id).first()
                member_name = member.name if member else "Bilinmeyen"
                
                message += f"*{i}. {member_name}*\n\n"
                
                if isinstance(resp.answers, list) and len(resp.answers) >= 3:
                    message += f"📝 *Dün:*\n{resp.answers[0]}\n\n"
                    message += f"🎯 *Bugün:*\n{resp.answers[1]}\n\n"
                    message += f"🚧 *Engel:*\n{resp.answers[2]}\n\n"
                else:
                    message += "_Cevap formatı hatalı_\n\n"
                
                message += "─────────────────────────────────\n\n"
        else:
            message += "_Hiç cevap verilmedi._\n\n"
        
        # Cevap vermeyenler
        if not_responded:
            message += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            message += "⚠️ *CEVAP VERMEYENLER*\n"
            message += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            for m in not_responded:
                message += f"• {m.name}\n"
            message += "\n"
        
        message += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        message += "⏰ *30 dakikalık süre doldu. Rapor otomatik oluşturuldu.*"
        
        db.close()
        
        # Her manager'a DM gönder
        client = WebClient(token=config.SLACK_BOT_TOKEN)
        
        for manager in managers:
            try:
                # DM kanalı aç
                dm_response = client.conversations_open(users=manager.slack_user_id)
                dm_channel = dm_response["channel"]["id"]
                
                # Raporu gönder
                client.chat_postMessage(
                    channel=dm_channel,
                    text=message
                )
            except Exception as e:
                print(f"Manager'a timeout raporu gönderme hatası: {e}")
        
        print(f"⏰ Session {session_id} timeout raporu gönderildi ({len(responses)}/{len(all_members)} cevap).")
        
    except Exception as e:
        print(f"Timeout raporu hatası: {e}")
        db.close()
