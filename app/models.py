"""
Veritabanı Modelleri
Takımlar, üyeler, standup oturumları ve cevaplar
"""

from datetime import datetime
from typing import List
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, Text, JSON
from sqlalchemy.orm import relationship

from app.database import Base


class Team(Base):
    """Takım/Workspace modeli"""
    __tablename__ = "teams"
    
    id = Column(Integer, primary_key=True, index=True)
    slack_workspace_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    plan_type = Column(String, default="free")  # free, team, business
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # İlişkiler
    members = relationship("Member", back_populates="team", cascade="all, delete-orphan")
    standup_config = relationship("StandupConfig", back_populates="team", uselist=False, cascade="all, delete-orphan")
    standup_sessions = relationship("StandupSession", back_populates="team", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Team {self.name} ({self.plan_type})>"


class Member(Base):
    """Takım üyesi modeli"""
    __tablename__ = "members"
    
    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    slack_user_id = Column(String, nullable=False, index=True)
    name = Column(String, nullable=False)
    email = Column(String, nullable=True)
    role = Column(String, default="member")  # member, manager, admin
    active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # İlişkiler
    team = relationship("Team", back_populates="members")
    responses = relationship("Response", back_populates="member", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Member {self.name} ({self.role})>"


class StandupConfig(Base):
    """Standup yapılandırma modeli"""
    __tablename__ = "standup_configs"
    
    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False, unique=True)
    
    # Zamanlama
    time = Column(String, default="09:30")  # HH:MM formatında
    timezone = Column(String, default="Europe/Istanbul")
    enabled = Column(Boolean, default=True)
    
    # Kanal ayarları
    channel_id = Column(String, nullable=False)  # Standup kanalı
    manager_user_id = Column(String, nullable=True)  # Rapor gönderilecek yönetici
    
    # Sorular (JSON array)
    questions = Column(JSON, nullable=False)
    
    # Bildirim ayarları
    remind_non_responders = Column(Boolean, default=True)
    reminder_time_minutes = Column(Integer, default=60)  # 60 dakika sonra hatırlat
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # İlişkiler
    team = relationship("Team", back_populates="standup_config")
    
    def __repr__(self):
        return f"<StandupConfig team={self.team_id} time={self.time}>"


class StandupSession(Base):
    """Standup oturumu modeli - her gün bir oturum"""
    __tablename__ = "standup_sessions"
    
    id = Column(Integer, primary_key=True, index=True)
    team_id = Column(Integer, ForeignKey("teams.id"), nullable=False)
    
    date = Column(DateTime, nullable=False, index=True)
    status = Column(String, default="active")  # active, completed, cancelled
    
    # İstatistikler
    total_members = Column(Integer, default=0)
    responded_members = Column(Integer, default=0)
    
    # Özet
    summary = Column(Text, nullable=True)  # Derlenmiş özet
    summary_message_ts = Column(String, nullable=True)  # Slack mesaj timestamp
    
    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)
    
    # İlişkiler
    team = relationship("Team", back_populates="standup_sessions")
    responses = relationship("Response", back_populates="session", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<StandupSession {self.date.date()} - {self.responded_members}/{self.total_members}>"
    
    @property
    def participation_rate(self) -> float:
        """Katılım oranı hesapla"""
        if self.total_members == 0:
            return 0.0
        return (self.responded_members / self.total_members) * 100


class Response(Base):
    """Standup cevabı modeli"""
    __tablename__ = "responses"
    
    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(Integer, ForeignKey("standup_sessions.id"), nullable=False)
    member_id = Column(Integer, ForeignKey("members.id"), nullable=False)
    
    # Cevaplar (JSON: {question: answer})
    answers = Column(JSON, nullable=False)
    
    # Metadata
    submitted_at = Column(DateTime, default=datetime.utcnow)
    response_time_seconds = Column(Integer, nullable=True)  # Sorudan cevaba kadar geçen süre
    
    # İlişkiler
    session = relationship("StandupSession", back_populates="responses")
    member = relationship("Member", back_populates="responses")
    
    def __repr__(self):
        return f"<Response member={self.member_id} session={self.session_id}>"
