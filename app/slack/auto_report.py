"""
Otomatik Rapor Gönderme
Tüm üyeler cevap verince admin'e otomatik rapor gönder
"""

from slack_sdk import WebClient
from app.config import config
from app.database import SessionLocal
from app.models import StandupSession, Response, Member, Team

def check_and_send_auto_report(session_id: int):
    """
    Session tamamlandı mı kontrol et, tamamlandıysa admin'e rapor gönder
    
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
        
        # Tüm üyeler cevap verdi mi?
        if session.responded_members < session.total_members:
            db.close()
            return  # Henüz tamamlanmadı
        
        # Zaten rapor gönderilmiş mi?
        if session.status == "completed":
            db.close()
            return  # Zaten gönderilmiş
        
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
        
        message = f"""━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ *STANDUP TAMAMLANDI!*
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📅 *Tarih:* {tarih_str}
👥 *Katılım:* {session.responded_members}/{session.total_members} kişi (100%)

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 *DAILY STANDUP RAPORU*
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

"""
        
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
        
        # Cevap vermeyenler varsa ekle
        if not_responded:
            message += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            message += "⚠️ *CEVAP VERMEYENLER*\n"
            message += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n\n"
            for m in not_responded:
                message += f"• {m.name}\n"
            message += "\n"
        
        message += "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
        message += "🎉 *Tüm ekip üyeleri cevaplarını verdi!*"
        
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
                print(f"Manager'a rapor gönderme hatası: {e}")
        
        print(f"✅ Session {session_id} tamamlandı, {len(managers)} manager'a rapor gönderildi.")
        
    except Exception as e:
        print(f"Otomatik rapor hatası: {e}")
        db.close()
