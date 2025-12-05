"""
Standup DM Gönderme ve Cevap Toplama
Her üyeye DM gönderir, cevapları toplar
"""

from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError
from app.config import config
from app.database import SessionLocal
from app.models import Member, StandupSession, Response
from datetime import datetime
import json

def send_standup_dm_to_member(member_id: int, session_id: int, questions: list):
    """
    Bir üyeye standup DM'i gönder
    
    Args:
        member_id: Member ID (veritabanı)
        session_id: Session ID
        questions: Sorular listesi
    
    Returns:
        bool: Başarılı mı?
    """
    db = SessionLocal()
    try:
        member = db.query(Member).filter(Member.id == member_id).first()
        if not member:
            return False
        
        client = WebClient(token=config.SLACK_BOT_TOKEN)
        
        # DM kanalı aç
        dm_response = client.conversations_open(users=member.slack_user_id)
        dm_channel = dm_response["channel"]["id"]
        
        # Mesaj oluştur
        message = f"""👋 Merhaba *{member.name}*!

📝 *Daily Standup Zamanı*

Lütfen aşağıdaki 3 soruyu cevaplayın:

━━━━━━━━━━━━━━━━━━━━━━━━━━━━
*1️⃣ Dün neler yaptın?*
Örnek: API geliştirme tamamlandı

*2️⃣ Bugün neler yapacaksın?*
Örnek: Frontend entegrasyonu

*3️⃣ Önünde bir engel var mı?*
Örnek: Test ortamı yavaş (veya "Yok")
━━━━━━━━━━━━━━━━━━━━━━━━━━━━

💡 *Nasıl cevap vereceğim?*

Tek mesajda, her satırda bir cevap:

```
API geliştirme tamamlandı
Frontend entegrasyonu
Yok
```

VEYA numaralı:

```
1. API geliştirme tamamlandı
2. Frontend entegrasyonu
3. Yok
```

⏰ *30 dakika içinde cevap verin!*

_Not: Birden fazla cevap verirseniz, en son cevabınız kaydedilir._"""
        
        # DM gönder
        client.chat_postMessage(
            channel=dm_channel,
            text=message
        )
        
        db.close()
        return True
        
    except SlackApiError as e:
        print(f"Slack API hatası: {e.response['error']}")
        db.close()
        return False
    except Exception as e:
        print(f"DM gönderme hatası: {e}")
        db.close()
        return False


def send_standup_dms_to_all(session_id: int):
    """
    Tüm aktif üyelere standup DM'i gönder
    
    Args:
        session_id: Session ID
    
    Returns:
        tuple: (başarılı_sayısı, toplam_sayı)
    """
    # Duplicate DM önleme
    from app.slack.dm_tracking import is_dm_sent, mark_dm_sent
    
    if is_dm_sent(session_id):
        print(f"Session {session_id} için DM zaten gönderilmiş, atlanıyor.")
        return (0, 0)
    
    db = SessionLocal()
    try:
        # Session'ı al
        session = db.query(StandupSession).filter(StandupSession.id == session_id).first()
        if not session:
            db.close()
            return (0, 0)
        
        # Takımın config'ini al
        from app.models import Team
        team = db.query(Team).filter(Team.id == session.team_id).first()
        if not team or not team.standup_config:
            db.close()
            return (0, 0)
        
        questions = team.standup_config.questions
        
        # Aktif üyeleri al (admin/manager hariç - onlar cevap vermez)
        members = db.query(Member).filter(
            Member.team_id == session.team_id,
            Member.active == True,
            ~Member.role.in_(["admin", "manager"])  # Admin ve manager hariç
        ).all()
        
        db.close()
        
        # DM gönderildi olarak işaretle (önce işaretle, sonra gönder)
        mark_dm_sent(session_id)
        
        # Her üyeye DM gönder
        success_count = 0
        for member in members:
            if send_standup_dm_to_member(member.id, session_id, questions):
                success_count += 1
        
        return (success_count, len(members))
        
    except Exception as e:
        print(f"Toplu DM gönderme hatası: {e}")
        db.close()
        return (0, 0)


def parse_standup_response(message_text: str):
    """
    Kullanıcının cevabını parse et
    
    Args:
        message_text: Kullanıcının mesajı
    
    Returns:
        list: Cevaplar listesi [cevap1, cevap2, cevap3]
    """
    lines = message_text.strip().split('\n')
    answers = []
    
    for line in lines:
        line = line.strip()
        if not line:
            continue
        
        # "1. cevap" formatı
        if line[0].isdigit() and (line[1] == '.' or line[1] == ')'):
            answer = line[2:].strip()
            answers.append(answer)
        # Sadece cevap
        elif len(answers) < 3:
            answers.append(line)
    
    # En az 3 cevap olmalı
    while len(answers) < 3:
        answers.append("Cevap verilmedi")
    
    return answers[:3]


def save_standup_response(member_slack_id: str, session_id: int, answers: list):
    """
    Standup cevabını veritabanına kaydet
    
    Args:
        member_slack_id: Slack user ID
        session_id: Session ID
        answers: Cevaplar listesi
    
    Returns:
        bool: Başarılı mı?
    """
    db = SessionLocal()
    try:
        # Session'ı al
        session = db.query(StandupSession).filter(StandupSession.id == session_id).first()
        if not session:
            db.close()
            return False
        
        # Üyeyi bul
        member = db.query(Member).filter(
            Member.team_id == session.team_id,
            Member.slack_user_id == member_slack_id
        ).first()
        
        if not member:
            db.close()
            return False
        
        # Daha önce cevap vermiş mi?
        existing = db.query(Response).filter(
            Response.session_id == session_id,
            Response.member_id == member.id
        ).first()
        
        if existing:
            # Güncelle
            existing.answers = answers
            existing.submitted_at = datetime.utcnow()
        else:
            # Yeni kayıt
            response = Response(
                session_id=session_id,
                member_id=member.id,
                answers=answers,
                submitted_at=datetime.utcnow()
            )
            db.add(response)
            
            # Session'daki cevap sayısını artır
            session.responded_members += 1
        
        db.commit()
        db.close()
        
        # Otomatik rapor kontrolü (tüm cevaplar geldi mi?)
        from app.slack.auto_report import check_and_send_auto_report
        import threading
        
        # Arka planda kontrol et
        thread = threading.Thread(target=check_and_send_auto_report, args=(session_id,))
        thread.start()
        
        return True
        
    except Exception as e:
        print(f"Cevap kaydetme hatası: {e}")
        db.close()
        return False
