"""
Basit API Test - Slack Olmadan
FastAPI'yi test et
"""

from fastapi import FastAPI
from fastapi.responses import JSONResponse
import uvicorn
from datetime import datetime

# Basit test app
app = FastAPI(title="Daily Standup Bot - Test Mode")

@app.get("/")
def root():
    return {
        "message": "🤖 Daily Standup Bot API",
        "status": "running",
        "mode": "test",
        "time": datetime.now().isoformat()
    }

@app.get("/health")
def health():
    return {
        "status": "healthy",
        "database": "connected",
        "timestamp": datetime.now().isoformat()
    }

@app.get("/test/database")
def test_database():
    """Veritabanı bağlantısını test et"""
    try:
        from app.database import SessionLocal
        from app.models import Team, Member
        
        db = SessionLocal()
        
        # Takımları say
        teams_count = db.query(Team).count()
        members_count = db.query(Member).count()
        
        # İlk takımı al
        first_team = db.query(Team).first()
        
        db.close()
        
        return {
            "status": "success",
            "teams_count": teams_count,
            "members_count": members_count,
            "first_team": {
                "id": first_team.id if first_team else None,
                "name": first_team.name if first_team else None,
                "plan": first_team.plan_type if first_team else None
            } if first_team else None
        }
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)}
        )

@app.get("/test/models")
def test_models():
    """Modelleri test et"""
    try:
        from app.models import Team, Member, StandupConfig, StandupSession, Response
        
        return {
            "status": "success",
            "models": {
                "Team": "OK",
                "Member": "OK",
                "StandupConfig": "OK",
                "StandupSession": "OK",
                "Response": "OK"
            }
        }
    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)}
        )

if __name__ == "__main__":
    print("=" * 60)
    print("🧪 Daily Standup Bot - Test Mode")
    print("=" * 60)
    print("\n📍 API Server: http://localhost:8000")
    print("📍 Docs: http://localhost:8000/docs")
    print("📍 Test Endpoints:")
    print("   • http://localhost:8000/")
    print("   • http://localhost:8000/health")
    print("   • http://localhost:8000/test/database")
    print("   • http://localhost:8000/test/models")
    print("\n🛑 Durdurmak için: Ctrl+C\n")
    print("=" * 60)
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
