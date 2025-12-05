"""
Standup Servisi
Standup başlatma, cevap toplama ve yönetim mantığı
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from sqlalchemy.orm import Session

from app.models import Team, Member, StandupConfig, StandupSession, Response
from app.slack.bot import client
from app.slack.blocks import standup_prompt_blocks


def trigger_standup(team_id: int, db: Session) -> int:
    """
    Bir takım için standup başlat
    
    Args:
        team_id: Takım ID'si
        db: Veritabanı session
        
    Returns:
        Oluşturulan standup session ID'si
    """
    # Takım ve config'i al
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team or not team.standup_config:
        raise ValueError(f"Takım bulunamadı veya config yapılmamış: {team_id}")
    
    config = team.standup_config
    
    # Aktif üyeleri al
    active_members = db.query(Member).filter(
        Member.team_id == team_id,
        Member.active == True
    ).all()
    
    if not active_members:
        raise ValueError(f"Takımda aktif üye yok: {team_id}")
    
    # Yeni standup session oluştur
    session = StandupSession(
        team_id=team_id,
        date=datetime.utcnow(),
        status="active",
        total_members=len(active_members),
        responded_members=0
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    
    # Her üyeye standup soruları gönder
    questions = config.questions
    
    for member in active_members:
        try:
            # DM ile standup formunu gönder
            blocks = standup_prompt_blocks(questions, session.id)
            
            result = client.chat_postMessage(
                channel=member.slack_user_id,
                text="🌅 Günlük standup zamanı!",
                blocks=blocks
            )
            
            print(f"✅ Standup gönderildi: {member.name} ({member.slack_user_id})")
            
        except Exception as e:
            print(f"❌ Standup gönderilemedi {member.name}: {e}")
    
    # Kanala bilgilendirme mesajı gönder
    try:
        client.chat_postMessage(
            channel=config.channel_id,
            text=f"🌅 Günlük standup başladı! {len(active_members)} kişiye DM gönderildi. Cevaplar toplandıkça burada özet paylaşılacak."
        )
    except Exception as e:
        print(f"❌ Kanal mesajı gönderilemedi: {e}")
    
    return session.id


def get_session_status(session_id: int, db: Session) -> Dict[str, Any]:
    """
    Standup session durumunu al
    
    Args:
        session_id: Session ID
        db: Veritabanı session
        
    Returns:
        Session durumu dict
    """
    session = db.query(StandupSession).filter(StandupSession.id == session_id).first()
    if not session:
        raise ValueError(f"Session bulunamadı: {session_id}")
    
    responses = db.query(Response).filter(Response.session_id == session_id).all()
    
    # Cevap veren ve vermeyenleri bul
    responded_member_ids = {r.member_id for r in responses}
    all_members = db.query(Member).filter(
        Member.team_id == session.team_id,
        Member.active == True
    ).all()
    
    not_responded = [m for m in all_members if m.id not in responded_member_ids]
    
    return {
        "session_id": session.id,
        "date": session.date,
        "status": session.status,
        "total_members": session.total_members,
        "responded_members": session.responded_members,
        "participation_rate": session.participation_rate,
        "not_responded": [{"id": m.id, "name": m.name} for m in not_responded],
        "responses_count": len(responses)
    }


def send_reminders(session_id: int, db: Session) -> int:
    """
    Cevap vermeyenlere hatırlatma gönder
    
    Args:
        session_id: Session ID
        db: Veritabanı session
        
    Returns:
        Gönderilen hatırlatma sayısı
    """
    session = db.query(StandupSession).filter(StandupSession.id == session_id).first()
    if not session:
        raise ValueError(f"Session bulunamadı: {session_id}")
    
    # Cevap vermeyenleri bul
    responses = db.query(Response).filter(Response.session_id == session_id).all()
    responded_member_ids = {r.member_id for r in responses}
    
    all_members = db.query(Member).filter(
        Member.team_id == session.team_id,
        Member.active == True
    ).all()
    
    not_responded = [m for m in all_members if m.id not in responded_member_ids]
    
    # Hatırlatma gönder
    sent_count = 0
    for member in not_responded:
        try:
            from app.slack.blocks import reminder_blocks
            
            client.chat_postMessage(
                channel=member.slack_user_id,
                text=f"👋 Standup hatırlatması!",
                blocks=reminder_blocks(member.name)
            )
            sent_count += 1
            
        except Exception as e:
            print(f"❌ Hatırlatma gönderilemedi {member.name}: {e}")
    
    return sent_count


def complete_session(session_id: int, db: Session) -> bool:
    """
    Session'ı tamamla ve özet oluştur
    
    Args:
        session_id: Session ID
        db: Veritabanı session
        
    Returns:
        Başarılı mı
    """
    session = db.query(StandupSession).filter(StandupSession.id == session_id).first()
    if not session:
        raise ValueError(f"Session bulunamadı: {session_id}")
    
    session.status = "completed"
    session.completed_at = datetime.utcnow()
    
    db.commit()
    
    # Özet raporu oluştur ve gönder
    from app.services.reports import generate_and_post_summary
    generate_and_post_summary(session_id)
    
    return True


def get_team_statistics(team_id: int, db: Session, days: int = 30) -> Dict[str, Any]:
    """
    Takım istatistiklerini al
    
    Args:
        team_id: Takım ID
        db: Veritabanı session
        days: Kaç günlük istatistik
        
    Returns:
        İstatistik dict
    """
    start_date = datetime.utcnow() - timedelta(days=days)
    
    sessions = db.query(StandupSession).filter(
        StandupSession.team_id == team_id,
        StandupSession.date >= start_date
    ).all()
    
    if not sessions:
        return {
            "total_standups": 0,
            "average_participation": 0,
            "total_responses": 0
        }
    
    total_participation = sum(s.participation_rate for s in sessions)
    average_participation = total_participation / len(sessions)
    
    total_responses = sum(s.responded_members for s in sessions)
    
    return {
        "total_standups": len(sessions),
        "average_participation": round(average_participation, 1),
        "total_responses": total_responses,
        "period_days": days
    }
