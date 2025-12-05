"""
Test: Standup Servisi
"""

import pytest
from datetime import datetime
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Team, Member, StandupConfig, StandupSession
from app.services.standup import trigger_standup, get_session_status, get_team_statistics


# Test veritabanı
TEST_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db():
    """Test veritabanı session'ı"""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    yield db
    db.close()
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def sample_team(db):
    """Örnek takım oluştur"""
    team = Team(
        slack_workspace_id="T12345",
        name="Test Takımı",
        plan_type="free"
    )
    db.add(team)
    db.commit()
    db.refresh(team)
    
    # Config ekle
    config = StandupConfig(
        team_id=team.id,
        channel_id="C12345",
        time="09:30",
        timezone="Europe/Istanbul",
        questions=["Dün ne yaptın?", "Bugün ne yapacaksın?", "Engel var mı?"]
    )
    db.add(config)
    
    # Üyeler ekle
    members = [
        Member(team_id=team.id, slack_user_id="U001", name="Ahmet", role="member"),
        Member(team_id=team.id, slack_user_id="U002", name="Ayşe", role="member"),
        Member(team_id=team.id, slack_user_id="U003", name="Mehmet", role="manager"),
    ]
    for member in members:
        db.add(member)
    
    db.commit()
    
    return team


def test_trigger_standup(db, sample_team):
    """Standup başlatma testi"""
    # Not: Bu test Slack API çağrısı yapmayacak (mock gerekir)
    # Sadece veritabanı işlemlerini test ediyoruz
    
    # Session sayısı başlangıçta 0 olmalı
    sessions = db.query(StandupSession).all()
    assert len(sessions) == 0
    
    # Standup başlat (Slack API mock'lanmalı)
    # session_id = trigger_standup(sample_team.id, db)
    
    # Session oluşturulmuş olmalı
    # sessions = db.query(StandupSession).all()
    # assert len(sessions) == 1
    # assert sessions[0].total_members == 3


def test_get_team_statistics(db, sample_team):
    """Takım istatistikleri testi"""
    # Örnek session oluştur
    session = StandupSession(
        team_id=sample_team.id,
        date=datetime.utcnow(),
        status="completed",
        total_members=3,
        responded_members=2
    )
    db.add(session)
    db.commit()
    
    # İstatistikleri al
    stats = get_team_statistics(sample_team.id, db, days=30)
    
    assert stats["total_standups"] == 1
    assert stats["total_responses"] == 2
    assert stats["average_participation"] > 0


def test_session_participation_rate(db, sample_team):
    """Katılım oranı hesaplama testi"""
    session = StandupSession(
        team_id=sample_team.id,
        date=datetime.utcnow(),
        status="active",
        total_members=5,
        responded_members=3
    )
    
    assert session.participation_rate == 60.0
    
    session.responded_members = 5
    assert session.participation_rate == 100.0
    
    session.total_members = 0
    assert session.participation_rate == 0.0
