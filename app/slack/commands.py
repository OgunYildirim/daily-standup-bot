"""
Slack Slash Komutları
/standup-config, /standup-report, /standup-trigger vb.
"""

from slack_bolt import Ack, Respond
from sqlalchemy.orm import Session

from app.slack.bot import app
from app.slack.blocks import config_modal_view, welcome_message_blocks
from app.database import SessionLocal
from app.models import Team, StandupConfig


@app.command("/standup-config")
def handle_standup_config(ack: Ack, command, client, logger):
    """
    Standup ayarlarını yapılandır
    Kullanım: /standup-config
    """
    ack()
    
    try:
        user_id = command["user_id"]
        team_id = command["team_id"]
        
        # Veritabanından mevcut ayarları al
        db = SessionLocal()
        team = db.query(Team).filter(Team.slack_workspace_id == team_id).first()
        
        current_config = None
        if team and team.standup_config:
            config = team.standup_config
            current_config = {
                "time": config.time,
                "timezone": config.timezone,
                "channel_id": config.channel_id,
                "questions": config.questions
            }
        
        db.close()
        
        # Modal aç
        client.views_open(
            trigger_id=command["trigger_id"],
            view=config_modal_view(current_config)
        )
        
    except Exception as e:
        logger.error(f"Config modal açılırken hata: {e}")
        client.chat_postEphemeral(
            channel=command["channel_id"],
            user=user_id,
            text=f"❌ Bir hata oluştu: {str(e)}"
        )


@app.command("/standup-report")
def handle_standup_report(ack: Ack, command, respond: Respond, logger):
    """
    Geçmiş standup raporlarını görüntüle
    Kullanım: /standup-report [tarih]
    """
    ack()
    
    try:
        text = command.get("text", "").strip()
        team_id = command["team_id"]
        
        # Tarih parametresi varsa parse et
        from datetime import datetime, timedelta
        
        if text:
            # Tarih formatı: DD.MM.YYYY veya "bugün", "dün"
            if text.lower() == "bugün":
                target_date = datetime.now()
            elif text.lower() == "dün":
                target_date = datetime.now() - timedelta(days=1)
            else:
                try:
                    target_date = datetime.strptime(text, "%d.%m.%Y")
                except ValueError:
                    respond("❌ Geçersiz tarih formatı. Örnek: 05.12.2025 veya 'bugün', 'dün'")
                    return
        else:
            target_date = datetime.now()
        
        # Veritabanından raporu al
        db = SessionLocal()
        from app.models import StandupSession, Response, Member
        
        team = db.query(Team).filter(Team.slack_workspace_id == team_id).first()
        if not team:
            respond("❌ Takım bulunamadı. Lütfen önce `/standup-config` ile ayarları yapın.")
            db.close()
            return
        
        # O tarihteki session'ı bul
        session = db.query(StandupSession).filter(
            StandupSession.team_id == team.id,
            StandupSession.date >= target_date.replace(hour=0, minute=0, second=0),
            StandupSession.date < target_date.replace(hour=23, minute=59, second=59)
        ).first()
        
        if not session:
            respond(f"📭 {target_date.strftime('%d.%m.%Y')} tarihinde standup bulunamadı.")
            db.close()
            return
        
        # Cevapları al
        responses = db.query(Response).filter(Response.session_id == session.id).all()
        
        response_data = []
        for resp in responses:
            member = db.query(Member).filter(Member.id == resp.member_id).first()
            response_data.append({
                "member_name": member.name if member else "Bilinmeyen",
                "answers": resp.answers
            })
        
        db.close()
        
        # Raporu oluştur ve gönder
        from app.slack.blocks import standup_summary_blocks
        
        blocks = standup_summary_blocks(
            date=session.date,
            responses=response_data,
            participation_rate=session.participation_rate,
            total_members=session.total_members,
            responded_members=session.responded_members
        )
        
        respond(blocks=blocks, text=f"Standup Raporu - {target_date.strftime('%d.%m.%Y')}")
        
    except Exception as e:
        logger.error(f"Rapor gösterilirken hata: {e}")
        respond(f"❌ Bir hata oluştu: {str(e)}")


@app.command("/standup-trigger")
def handle_standup_trigger(ack: Ack, command, respond: Respond, logger):
    """
    Manuel olarak standup başlat (test için)
    Kullanım: /standup-trigger
    """
    ack()
    
    try:
        team_id = command["team_id"]
        user_id = command["user_id"]
        
        # Standup'ı tetikle
        from app.services.standup import trigger_standup
        
        db = SessionLocal()
        team = db.query(Team).filter(Team.slack_workspace_id == team_id).first()
        
        if not team or not team.standup_config:
            respond("❌ Standup ayarları yapılmamış. Lütfen önce `/standup-config` kullanın.")
            db.close()
            return
        
        # Standup başlat
        session_id = trigger_standup(team.id, db)
        db.close()
        
        respond(f"✅ Standup başlatıldı! (Session ID: {session_id})")
        
    except Exception as e:
        logger.error(f"Standup tetiklenirken hata: {e}")
        respond(f"❌ Bir hata oluştu: {str(e)}")


@app.command("/standup-help")
def handle_standup_help(ack: Ack, command, client, logger):
    """
    Yardım mesajı göster
    Kullanım: /standup-help
    """
    ack()
    
    try:
        help_text = """*Daily Standup Bot - Yardim*

*Komutlar:*
• `/standup-config` - Standup ayarlarini yapilandir
• `/standup-report [tarih]` - Gecmis raporlari goruntule
• `/standup-trigger` - Manuel standup baslat (test)
• `/standup-help` - Bu yardim mesajini goster

*Ornekler:*
• `/standup-report` - Bugunku raporu goster
• `/standup-report dun` - Dunku raporu goster
• `/standup-report 05.12.2025` - Belirli tarihteki raporu goster

*Destek:*
Sorun mu yasiyorsunuz? support@dailystandupbot.com adresinden bize ulasin!"""
        
        # Doğrudan mesaj gönder
        client.chat_postMessage(
            channel=command["channel_id"],
            text=help_text
        )
        logger.info("Yardim mesaji gonderildi")
        
    except Exception as e:
        logger.error(f"Yardim mesaji gonderilirken hata: {e}")
        client.chat_postEphemeral(
            channel=command["channel_id"],
            user=command["user_id"],
            text=f"Hata: {str(e)}"
        )
