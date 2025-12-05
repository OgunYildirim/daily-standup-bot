"""
Üye Listesi - Roller ve Bilgiler
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models import Member, Team

db = SessionLocal()

# Tüm takımları göster
teams = db.query(Team).all()
print("\n" + "=" * 60)
print("TAKIMLAR")
print("=" * 60)
for team in teams:
    print(f"\nTakım: {team.name}")
    print(f"Workspace ID: {team.slack_workspace_id}")
    print(f"Plan: {team.plan_type}")

# Tüm üyeleri göster
members = db.query(Member).all()
print("\n" + "=" * 60)
print(f"ÜYELER (Toplam: {len(members)})")
print("=" * 60)

for i, m in enumerate(members, 1):
    print(f"\n{i}. {m.name}")
    print(f"   Rol: {m.role}")
    print(f"   Slack ID: {m.slack_user_id}")
    print(f"   Aktif: {'Evet' if m.active else 'Hayır'}")
    print(f"   Takım ID: {m.team_id}")

# Rol bazında sayı
from collections import Counter
role_counts = Counter([m.role for m in members])

print("\n" + "=" * 60)
print("ROL DAĞILIMI")
print("=" * 60)
for role, count in role_counts.items():
    print(f"{role}: {count} kişi")

db.close()

print("\n" + "=" * 60)
