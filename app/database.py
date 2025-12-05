"""
Veritabanı Bağlantısı ve Session Yönetimi
SQLAlchemy kullanarak veritabanı işlemleri
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from typing import Generator

from app.config import config

# Veritabanı engine oluştur
engine = create_engine(
    config.DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in config.DATABASE_URL else {},
    echo=not config.is_production()  # Geliştirme modunda SQL logları göster
)

# Session factory
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# Base class for models
Base = declarative_base()


def get_db() -> Generator[Session, None, None]:
    """
    Veritabanı session'ı al (dependency injection için)
    
    Kullanım:
        @app.get("/")
        def route(db: Session = Depends(get_db)):
            ...
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """Veritabanını başlat - tüm tabloları oluştur"""
    # Tüm modelleri import et (circular import'u önlemek için burada)
    from app.models import Team, Member, StandupConfig, StandupSession, Response
    
    Base.metadata.create_all(bind=engine)
    print("✅ Veritabanı tabloları oluşturuldu")


def drop_db():
    """Tüm tabloları sil (dikkatli kullan!)"""
    Base.metadata.drop_all(bind=engine)
    print("⚠️  Veritabanı tabloları silindi")
