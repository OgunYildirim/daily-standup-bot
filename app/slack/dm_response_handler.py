"""
DM Cevap Handler - Kullanıcıların DM'deki cevaplarını yakala
"""

from fastapi import Request
from fastapi.responses import JSONResponse
from app.slack.dm_handler import parse_standup_response, save_standup_response
from app.database import SessionLocal
from app.models import StandupSession, Member
import json

async def handle_dm_message(request: Request):
    """
    Kullanıcının DM'deki mesajını handle et
    """
    try:
        body = await request.body()
        payload = json.loads(body.decode('utf-8'))
        
        # URL verification (Slack ilk kurulumda gönderir)
        if payload.get("type") == "url_verification":
            return JSONResponse({"challenge": payload.get("challenge")})
        
        # Event wrapper
        if payload.get("type") == "event_callback":
            event = payload.get("event", {})
            
            # Sadece DM mesajlarını dinle
            if event.get("type") == "message" and event.get("channel_type") == "im":
                # Bot'un kendi mesajlarını atla
                if event.get("bot_id"):
                    return JSONResponse({"ok": True})
                
                user_id = event.get("user")
                message_text = event.get("text", "")
                
                # Session ID'yi mesajdan çıkar (eğer varsa)
                # Kullanıcı "Session ID: 5" içeren mesaja cevap veriyorsa
                session_id = extract_session_id_from_thread(event)
                
                if not session_id:
                    # En son aktif session'ı bul
                    session_id = get_latest_active_session_for_user(user_id)
                
                if session_id:
                    # Cevabı parse et
                    answers = parse_standup_response(message_text)
                    
                    # Veritabanına kaydet
                    if save_standup_response(user_id, session_id, answers):
                        # Başarı mesajı gönder
                        from slack_sdk import WebClient
                        from app.config import config
                        
                        client = WebClient(token=config.SLACK_BOT_TOKEN)
                        client.chat_postMessage(
                            channel=event.get("channel"),
                            text=f"✅ *Cevaplarınız kaydedildi!*\n\nTeşekkürler! Güncellemeleriniz takımla paylaşılacak.\n\n📊 Raporu görmek için kanalda `/standup-report` yazın."
                        )
        
        return JSONResponse({"ok": True})
        
    except Exception as e:
        print(f"DM handler hatası: {e}")
        return JSONResponse({"ok": True})


def extract_session_id_from_thread(event):
    """
    Event'ten session ID çıkar
    """
    # Thread'deki parent mesajı kontrol et
    # Şimdilik basit: mesaj metninden çıkar
    text = event.get("text", "")
    if "Session ID:" in text or "_Session ID:" in text:
        try:
            parts = text.split("Session ID:")
            if len(parts) > 1:
                session_id = int(parts[1].strip().split()[0].replace("_", ""))
                return session_id
        except:
            pass
    return None


def get_latest_active_session_for_user(user_id):
    """
    Kullanıcının en son aktif session'ını bul
    """
    db = SessionLocal()
    try:
        # Kullanıcının üye olduğu takımları bul
        member = db.query(Member).filter(Member.slack_user_id == user_id).first()
        if not member:
            db.close()
            return None
        
        # En son aktif session
        session = db.query(StandupSession).filter(
            StandupSession.team_id == member.team_id,
            StandupSession.status == "active"
        ).order_by(StandupSession.date.desc()).first()
        
        db.close()
        
        return session.id if session else None
        
    except Exception as e:
        print(f"Session bulma hatası: {e}")
        db.close()
        return None
