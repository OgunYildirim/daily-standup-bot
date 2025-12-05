"""
FastAPI Ana Uygulama
REST API ve Slack webhook endpoint'leri
"""

from fastapi import FastAPI, Request, Depends, HTTPException
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
import uvicorn

from app.config import config
from app.database import get_db, init_db
from app.scheduler.jobs import start_scheduler, stop_scheduler

# FastAPI app oluştur
app = FastAPI(
    title="Daily Standup Bot API",
    description="Slack/Teams için otomatik standup bot API",
    version="1.0.0"
)


@app.on_event("startup")
async def startup_event():
    """
    Uygulama başlangıcında çalışır
    """
    print("🚀 Uygulama başlatılıyor...")
    
    # Veritabanını başlat
    init_db()
    
    # Scheduler'ı başlat
    start_scheduler()
    
    print("✅ Uygulama hazır!")


@app.on_event("shutdown")
async def shutdown_event():
    """
    Uygulama kapatılırken çalışır
    """
    print("🛑 Uygulama kapatılıyor...")
    
    # Scheduler'ı durdur
    stop_scheduler()
    
    print("👋 Uygulama kapatıldı")


@app.get("/")
async def root():
    """
    Ana endpoint - sağlık kontrolü
    """
    return {
        "status": "ok",
        "message": "Daily Standup Bot API",
        "version": "1.0.0"
    }


@app.get("/health")
async def health_check():
    """
    Sağlık kontrolü endpoint'i
    """
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/slack/events")
async def slack_events(request: Request):
    """
    Slack event subscriptions endpoint - DM cevaplarını handle eder
    """
    from app.slack.dm_response_handler import handle_dm_message
    return await handle_dm_message(request)


@app.post("/slack/interactions")
async def slack_interactions(request: Request):
    """
    Slack interactive components endpoint
    """
    from slack_bolt.adapter.fastapi import SlackRequestHandler
    from app.slack.bot import app as slack_app
    
    handler = SlackRequestHandler(slack_app)
    
    return await handler.handle(request)


@app.post("/slack/commands")
async def slack_commands(request: Request):
    """
    Slack slash commands endpoint - Direkt HTTP response
    """
    from app.slack.direct_handler import handle_slack_command_direct
    return await handle_slack_command_direct(request)


@app.get("/api/teams/{team_id}/stats")
async def get_team_stats(team_id: int, days: int = 30, db: Session = Depends(get_db)):
    """
    Takım istatistiklerini al
    
    Args:
        team_id: Takım ID
        days: Kaç günlük istatistik (varsayılan: 30)
    """
    from app.services.standup import get_team_statistics
    
    try:
        stats = get_team_statistics(team_id, db, days)
        return stats
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.get("/api/sessions/{session_id}")
async def get_session(session_id: int, db: Session = Depends(get_db)):
    """
    Standup session bilgilerini al
    
    Args:
        session_id: Session ID
    """
    from app.services.standup import get_session_status
    
    try:
        status = get_session_status(session_id, db)
        return status
    except Exception as e:
        raise HTTPException(status_code=404, detail=str(e))


@app.post("/api/sessions/{session_id}/remind")
async def send_session_reminders(session_id: int, db: Session = Depends(get_db)):
    """
    Session için hatırlatma gönder
    
    Args:
        session_id: Session ID
    """
    from app.services.standup import send_reminders
    
    try:
        count = send_reminders(session_id, db)
        return {"message": f"{count} kişiye hatırlatma gönderildi"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.post("/api/teams/{team_id}/trigger-standup")
async def trigger_team_standup(team_id: int, db: Session = Depends(get_db)):
    """
    Manuel olarak standup başlat
    
    Args:
        team_id: Takım ID
    """
    from app.services.standup import trigger_standup
    
    try:
        session_id = trigger_standup(team_id, db)
        return {"message": "Standup başlatıldı", "session_id": session_id}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.get("/api/reports/{session_id}/csv")
async def export_report_csv(session_id: int):
    """
    Raporu CSV olarak export et
    
    Args:
        session_id: Session ID
    """
    from app.services.reports import export_report_to_csv
    from fastapi.responses import FileResponse
    
    try:
        csv_path = export_report_to_csv(session_id)
        return FileResponse(
            csv_path,
            media_type="text/csv",
            filename=f"standup_report_{session_id}.csv"
        )
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


# Import datetime for health check
from datetime import datetime


if __name__ == "__main__":
    # Uygulamayı çalıştır
    uvicorn.run(
        "app.main:app",
        host=config.API_HOST,
        port=config.API_PORT,
        reload=not config.is_production()
    )
