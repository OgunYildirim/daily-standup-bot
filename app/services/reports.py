"""
Rapor Servisi
Standup raporları oluşturma ve gönderme
"""

from datetime import datetime
from typing import List, Dict, Any
from sqlalchemy.orm import Session

from app.models import StandupSession, Response, Member, Team
from app.database import SessionLocal
from app.slack.bot import client
from app.slack.blocks import standup_summary_blocks


def generate_and_post_summary(session_id: int) -> bool:
    """
    Standup özet raporu oluştur ve kanala gönder
    
    Args:
        session_id: Session ID
        
    Returns:
        Başarılı mı
    """
    db = SessionLocal()
    
    try:
        # Session'ı al
        session = db.query(StandupSession).filter(StandupSession.id == session_id).first()
        if not session:
            raise ValueError(f"Session bulunamadı: {session_id}")
        
        # Takım ve config'i al
        team = db.query(Team).filter(Team.id == session.team_id).first()
        config = team.standup_config
        
        # Cevapları al
        responses = db.query(Response).filter(Response.session_id == session_id).all()
        
        response_data = []
        for resp in responses:
            member = db.query(Member).filter(Member.id == resp.member_id).first()
            response_data.append({
                "member_name": member.name if member else "Bilinmeyen",
                "answers": resp.answers
            })
        
        # Özet bloklarını oluştur
        blocks = standup_summary_blocks(
            date=session.date,
            responses=response_data,
            participation_rate=session.participation_rate,
            total_members=session.total_members,
            responded_members=session.responded_members
        )
        
        # Kanala gönder
        result = client.chat_postMessage(
            channel=config.channel_id,
            text=f"📊 Standup Raporu - {session.date.strftime('%d.%m.%Y')}",
            blocks=blocks
        )
        
        # Mesaj timestamp'ini kaydet
        session.summary_message_ts = result["ts"]
        
        # Özet metnini oluştur ve kaydet
        summary_text = f"Standup Raporu - {session.date.strftime('%d.%m.%Y')}\n"
        summary_text += f"Katılım: {session.responded_members}/{session.total_members} ({session.participation_rate:.1f}%)\n\n"
        
        for resp_data in response_data:
            summary_text += f"{resp_data['member_name']}:\n"
            for question, answer in resp_data['answers'].items():
                summary_text += f"  {question} {answer}\n"
            summary_text += "\n"
        
        session.summary = summary_text
        
        # Eğer yönetici varsa ona da DM gönder
        if config.manager_user_id:
            try:
                client.chat_postMessage(
                    channel=config.manager_user_id,
                    text=f"📊 Standup Raporu - {session.date.strftime('%d.%m.%Y')}",
                    blocks=blocks
                )
            except Exception as e:
                print(f"❌ Yöneticiye rapor gönderilemedi: {e}")
        
        db.commit()
        
        print(f"✅ Özet raporu gönderildi: Session {session_id}")
        return True
        
    except Exception as e:
        print(f"❌ Özet raporu oluşturulurken hata: {e}")
        return False
    finally:
        db.close()


def export_report_to_csv(session_id: int) -> str:
    """
    Standup raporunu CSV olarak export et
    
    Args:
        session_id: Session ID
        
    Returns:
        CSV dosya yolu
    """
    import csv
    import os
    from tempfile import NamedTemporaryFile
    
    db = SessionLocal()
    
    try:
        session = db.query(StandupSession).filter(StandupSession.id == session_id).first()
        if not session:
            raise ValueError(f"Session bulunamadı: {session_id}")
        
        responses = db.query(Response).filter(Response.session_id == session_id).all()
        
        # Geçici CSV dosyası oluştur
        temp_file = NamedTemporaryFile(mode='w', delete=False, suffix='.csv', newline='', encoding='utf-8')
        
        writer = csv.writer(temp_file)
        
        # Header
        writer.writerow(['Tarih', 'Üye', 'Soru', 'Cevap', 'Gönderim Zamanı'])
        
        # Veriler
        for resp in responses:
            member = db.query(Member).filter(Member.id == resp.member_id).first()
            member_name = member.name if member else "Bilinmeyen"
            
            for question, answer in resp.answers.items():
                writer.writerow([
                    session.date.strftime('%d.%m.%Y'),
                    member_name,
                    question,
                    answer,
                    resp.submitted_at.strftime('%H:%M:%S')
                ])
        
        temp_file.close()
        
        return temp_file.name
        
    finally:
        db.close()


def get_historical_reports(team_id: int, start_date: datetime, end_date: datetime, db: Session) -> List[Dict[str, Any]]:
    """
    Belirli tarih aralığındaki raporları al
    
    Args:
        team_id: Takım ID
        start_date: Başlangıç tarihi
        end_date: Bitiş tarihi
        db: Veritabanı session
        
    Returns:
        Rapor listesi
    """
    sessions = db.query(StandupSession).filter(
        StandupSession.team_id == team_id,
        StandupSession.date >= start_date,
        StandupSession.date <= end_date
    ).order_by(StandupSession.date.desc()).all()
    
    reports = []
    for session in sessions:
        reports.append({
            "session_id": session.id,
            "date": session.date,
            "status": session.status,
            "participation_rate": session.participation_rate,
            "total_members": session.total_members,
            "responded_members": session.responded_members,
            "summary": session.summary
        })
    
    return reports
