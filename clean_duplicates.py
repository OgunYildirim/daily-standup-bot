"""
Veritabanı Temizleme - Duplicate Üyeleri Sil
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.database import SessionLocal
from app.models import Member

print("=" * 60)
print("Duplicate Üye Kontrolü")
print("=" * 60)

db = SessionLocal()

# Tüm üyeleri al
members = db.query(Member).all()

print(f"\nToplam üye: {len(members)}")

# Slack User ID'ye göre grupla
from collections import defaultdict
user_groups = defaultdict(list)

for member in members:
    user_groups[member.slack_user_id].append(member)

# Duplicate'leri bul
duplicates = {k: v for k, v in user_groups.items() if len(v) > 1}

if duplicates:
    print(f"\n⚠️  {len(duplicates)} kişi birden fazla kez kayıtlı!")
    print("\nDuplicate'ler:")
    
    for slack_id, member_list in duplicates.items():
        print(f"\n  Slack ID: {slack_id}")
        for m in member_list:
            print(f"    - ID: {m.id}, İsim: {m.name}, Rol: {m.role}, Aktif: {m.active}")
    
    # Temizle?
    choice = input("\n\nDuplicate'leri temizlemek ister misiniz? (y/n): ")
    
    if choice.lower() == 'y':
        deleted_count = 0
        for slack_id, member_list in duplicates.items():
            # En son eklenen üyeyi tut, diğerlerini sil
            member_list.sort(key=lambda x: x.id)
            keep = member_list[-1]  # En son eklenen
            
            for m in member_list[:-1]:
                print(f"  Siliniyor: {m.name} (ID: {m.id})")
                db.delete(m)
                deleted_count += 1
        
        db.commit()
        print(f"\n✅ {deleted_count} duplicate üye silindi!")
    else:
        print("\n❌ İptal edildi.")
else:
    print("\n✅ Duplicate üye yok!")

db.close()

print("\n" + "=" * 60)
print("Kontrol tamamlandı!")
print("=" * 60)
