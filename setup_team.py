"""
İlk Kurulum Script
Takım ve test üyeleri oluştur
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal, init_db
from app.models import Team, Member, StandupConfig
from app.config import config
from datetime import datetime

print("=" * 60)
print("İlk Kurulum - Takım Oluştur")
print("=" * 60)

# Veritabanını başlat
init_db()

db = SessionLocal()

# Slack workspace ID'nizi girin
workspace_id = input("\nSlack Workspace ID (T ile başlar): ").strip()
if not workspace_id:
    workspace_id = "T0A1W4XTPEY"  # Varsayılan
    print(f"Varsayılan kullanılıyor: {workspace_id}")

# Takım adı
team_name = input("Takım adı: ").strip()
if not team_name:
    team_name = "Daily StandUp Bot"
    print(f"Varsayılan kullanılıyor: {team_name}")

# Takım var mı kontrol et
existing_team = db.query(Team).filter(Team.slack_workspace_id == workspace_id).first()

if existing_team:
    print(f"\n✅ Takım zaten var: {existing_team.name}")
    team = existing_team
else:
    # Yeni takım oluştur
    team = Team(
        slack_workspace_id=workspace_id,
        name=team_name,
        plan_type="free"
    )
    db.add(team)
    db.commit()
    db.refresh(team)
    print(f"\n✅ Takım oluşturuldu: {team.name} (ID: {team.id})")

# Config var mı kontrol et
if not team.standup_config:
    # Varsayılan config oluştur
    standup_config = StandupConfig(
        team_id=team.id,
        time="09:30",
        timezone="Europe/Istanbul",
        enabled=True,
        channel_id="C0A1W562U04",  # Varsayılan kanal
        questions=config.DEFAULT_QUESTIONS
    )
    db.add(standup_config)
    db.commit()
    print(f"✅ Standup config oluşturuldu")

# Kendinizi admin olarak ekleyin
your_user_id = input("\nSlack User ID'niz (U ile başlar): ").strip()
if not your_user_id:
    print("❌ User ID gerekli!")
    db.close()
    sys.exit(1)

your_name = input("Adınız: ").strip()
if not your_name:
    your_name = "Admin"

# Üye var mı kontrol et
existing_member = db.query(Member).filter(
    Member.team_id == team.id,
    Member.slack_user_id == your_user_id
).first()

if existing_member:
    # Rolü manager yap
    existing_member.role = "manager"
    existing_member.name = your_name
    db.commit()
    print(f"\n✅ Üye güncellendi: {your_name} (Manager)")
else:
    # Yeni üye ekle
    member = Member(
        team_id=team.id,
        slack_user_id=your_user_id,
        name=your_name,
        role="manager"
    )
    db.add(member)
    db.commit()
    print(f"\n✅ Üye eklendi: {your_name} (Manager)")

db.close()

print("\n" + "=" * 60)
print("✅ KURULUM TAMAMLANDI!")
print("=" * 60)
print(f"\n📊 Özet:")
print(f"  • Takım: {team.name}")
print(f"  • Workspace ID: {workspace_id}")
print(f"  • Admin: {your_name} ({your_user_id})")
print(f"  • Standup saati: 09:30 (Europe/Istanbul)")
print("\n🚀 Artık Slack'te komutları kullanabilirsiniz!")
print("  • /standup-help")
print("  • /standup-config")
print("  • /standup-trigger")
print("\n" + "=" * 60)
