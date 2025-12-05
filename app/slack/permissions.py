"""
Yetki Kontrolü - Admin/Manager kontrolü
"""

from fastapi import Request
from app.database import SessionLocal
from app.models import Team, Member

async def check_user_permission(user_id: str, team_id: str, required_role: str = "member"):
    """
    Kullanıcının yetkisini kontrol et
    
    Args:
        user_id: Slack user ID
        team_id: Slack team ID
        required_role: Gerekli rol (member, manager, admin)
    
    Returns:
        (bool, str): (Yetkili mi?, Hata mesajı)
    """
    db = SessionLocal()
    
    try:
        # Takımı bul
        team = db.query(Team).filter(Team.slack_workspace_id == team_id).first()
        if not team:
            return False, "Takım bulunamadı. Lütfen önce /standup-config ile ayarları yapın."
        
        # Üyeyi bul
        member = db.query(Member).filter(
            Member.team_id == team.id,
            Member.slack_user_id == user_id
        ).first()
        
        if not member:
            # Yeni üye - otomatik ekle
            member = Member(
                team_id=team.id,
                slack_user_id=user_id,
                name="Yeni Üye",
                role="member"
            )
            db.add(member)
            db.commit()
        
        # Yetki kontrolü
        role_hierarchy = {
            "member": 1,
            "manager": 2,
            "admin": 3
        }
        
        user_level = role_hierarchy.get(member.role, 1)
        required_level = role_hierarchy.get(required_role, 1)
        
        if user_level < required_level:
            return False, f"Bu komut için {required_role} yetkisi gerekiyor. Sizin yetkiniz: {member.role}"
        
        return True, None
        
    finally:
        db.close()


async def is_slack_admin(user_id: str, team_id: str, client):
    """
    Slack workspace admin kontrolü
    """
    try:
        # Slack API ile admin kontrolü
        user_info = client.users_info(user=user_id)
        return user_info.get("user", {}).get("is_admin", False)
    except:
        return False
