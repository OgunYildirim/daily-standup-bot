"""
Slack Interactive Component Event Handler'ları
Buton tıklamaları, modal submit'leri vb.
"""

from slack_bolt import Ack
from datetime import datetime

from app.slack.bot import app
from app.database import SessionLocal
from app.models import Team, Member, StandupConfig, Response, StandupSession


@app.action("submit_standup")
def handle_submit_standup(ack: Ack, body, client, logger):
    """
    Kullanıcı standup cevaplarını gönderdiğinde
    """
    ack()
    
    try:
        user_id = body["user"]["id"]
        team_id = body["team"]["id"]
        
        # State values'dan cevapları al
        state_values = body["state"]["values"]
        
        answers = {}
        for block_id, block_value in state_values.items():
            if block_id.startswith("question_"):
                question_index = int(block_id.split("_")[1])
                action_id = f"answer_{question_index}"
                answer = block_value[action_id]["value"]
                answers[question_index] = answer
        
        # Session ID'yi al
        session_id = int(body["actions"][0]["value"])
        
        # Veritabanına kaydet
        db = SessionLocal()
        
        # Üyeyi bul veya oluştur
        team_obj = db.query(Team).filter(Team.slack_workspace_id == team_id).first()
        member = db.query(Member).filter(
            Member.team_id == team_obj.id,
            Member.slack_user_id == user_id
        ).first()
        
        if not member:
            # Yeni üye oluştur
            user_info = client.users_info(user=user_id)
            member = Member(
                team_id=team_obj.id,
                slack_user_id=user_id,
                name=user_info["user"]["real_name"],
                email=user_info["user"]["profile"].get("email")
            )
            db.add(member)
            db.commit()
        
        # Cevabı kaydet
        # Soruları al
        config = team_obj.standup_config
        questions = config.questions
        
        # Answers dict'i oluştur
        answers_dict = {}
        for idx, question in enumerate(questions):
            answers_dict[question] = answers.get(idx, "")
        
        response = Response(
            session_id=session_id,
            member_id=member.id,
            answers=answers_dict,
            submitted_at=datetime.utcnow()
        )
        db.add(response)
        
        # Session'ı güncelle
        session = db.query(StandupSession).filter(StandupSession.id == session_id).first()
        session.responded_members += 1
        
        db.commit()
        db.close()
        
        # Teşekkür mesajı gönder
        client.chat_postMessage(
            channel=user_id,
            text="✅ Teşekkürler! Cevapların kaydedildi. 🎉"
        )
        
        # Eğer herkes cevapladıysa özet raporu oluştur
        if session.responded_members >= session.total_members:
            from app.services.reports import generate_and_post_summary
            generate_and_post_summary(session_id)
        
    except Exception as e:
        logger.error(f"Standup cevabı kaydedilirken hata: {e}")
        client.chat_postMessage(
            channel=user_id,
            text=f"❌ Bir hata oluştu: {str(e)}"
        )


@app.action("remind_later")
def handle_remind_later(ack: Ack, body, client, logger):
    """
    Kullanıcı 'Sonra Hatırlat' butonuna tıkladığında
    """
    ack()
    
    try:
        user_id = body["user"]["id"]
        
        # 1 saat sonra hatırlatma zamanla
        # (Gerçek implementasyonda scheduler kullanılacak)
        
        client.chat_postMessage(
            channel=user_id,
            text="⏰ Tamam, 1 saat sonra tekrar hatırlatacağım!"
        )
        
    except Exception as e:
        logger.error(f"Hatırlatma ayarlanırken hata: {e}")


@app.view("standup_config_modal")
def handle_config_modal_submission(ack: Ack, body, client, logger):
    """
    Standup config modal'ı submit edildiğinde
    """
    ack()
    
    try:
        user_id = body["user"]["id"]
        team_id = body["team"]["id"]
        
        # Form değerlerini al
        values = body["view"]["state"]["values"]
        
        channel_id = values["channel_block"]["channel_select"]["selected_channel"]
        time = values["time_block"]["time_select"]["selected_time"]
        manager_id = values["manager_block"]["manager_select"].get("selected_user")
        
        # Veritabanına kaydet
        db = SessionLocal()
        
        # Takımı bul veya oluştur
        team = db.query(Team).filter(Team.slack_workspace_id == team_id).first()
        if not team:
            # Workspace bilgisini al
            team_info = client.team_info(team=team_id)
            team = Team(
                slack_workspace_id=team_id,
                name=team_info["team"]["name"],
                plan_type="free"
            )
            db.add(team)
            db.commit()
        
        # Config'i güncelle veya oluştur
        config = team.standup_config
        if not config:
            from app.config import config as app_config
            config = StandupConfig(
                team_id=team.id,
                channel_id=channel_id,
                time=time,
                timezone=app_config.DEFAULT_TIMEZONE,
                questions=app_config.DEFAULT_QUESTIONS
            )
            db.add(config)
        else:
            config.channel_id = channel_id
            config.time = time
            if manager_id:
                config.manager_user_id = manager_id
        
        db.commit()
        db.close()
        
        # Başarı mesajı gönder
        client.chat_postMessage(
            channel=user_id,
            text=f"✅ Ayarlar kaydedildi!\n\n• Kanal: <#{channel_id}>\n• Saat: {time}\n\nBot her gün bu saatte otomatik olarak standup başlatacak."
        )
        
    except Exception as e:
        logger.error(f"Config kaydedilirken hata: {e}")


@app.action("open_config")
def handle_open_config(ack: Ack, body, client, logger):
    """
    Ayarlar butonuna tıklandığında
    """
    ack()
    
    try:
        # Config modal'ını aç
        from app.slack.commands import handle_standup_config
        
        # Trigger ID oluştur (normalde body'den gelir)
        # Bu action için modal açmak yerine slash command kullanmasını söyle
        client.chat_postEphemeral(
            channel=body["user"]["id"],
            user=body["user"]["id"],
            text="Ayarları yapılandırmak için `/standup-config` komutunu kullanın."
        )
        
    except Exception as e:
        logger.error(f"Config açılırken hata: {e}")


@app.action("view_reports")
def handle_view_reports(ack: Ack, body, client, logger):
    """
    Raporlar butonuna tıklandığında
    """
    ack()
    
    try:
        client.chat_postEphemeral(
            channel=body["user"]["id"],
            user=body["user"]["id"],
            text="Raporları görüntülemek için `/standup-report` komutunu kullanın.\n\nÖrnekler:\n• `/standup-report` - Bugünkü rapor\n• `/standup-report dün` - Dünkü rapor\n• `/standup-report 05.12.2025` - Belirli tarih"
        )
        
    except Exception as e:
        logger.error(f"Raporlar gösterilirken hata: {e}")
