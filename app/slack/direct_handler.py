"""
Direkt Slack Komut Handler - FastAPI ile
Slack Bolt yerine direkt HTTP response
"""

from fastapi import Request
from fastapi.responses import JSONResponse
import json

async def handle_slack_command_direct(request: Request):
    """
    Slack komutlarını direkt handle et
    """
    # Form data al
    form_data = await request.form()
    command = form_data.get("command")
    text = form_data.get("text", "")
    user_id = form_data.get("user_id")
    channel_id = form_data.get("channel_id")
    
    # Komuta göre cevap ver
    if command == "/standup-help":
        response_text = """*🤖 Daily Standup Bot - Yardım*

*📋 Komutlar:*

*1. /standup-trigger* (Manager)
Manuel standup başlat. Kanaldaki tüm üyeleri otomatik ekler ve standup session'ı oluşturur.

*2. /standup-config* (Manager)
Standup ayarlarını görüntüle. Zamanlama, sorular ve hatırlatma ayarlarını gösterir.

*3. /standup-report [tarih]*
Standup raporlarını görüntüle.

*Örnekler:*
• `/standup-report` - Bugünkü rapor
• `/standup-report dün` - Dünkü rapor
• `/standup-report 05.12.2025` - Belirli tarih

*4. /standup-help*
Bu yardım mesajını gösterir.

*🎯 Nasıl Çalışır?*
1. Bir kanalda `/standup-trigger` yazın
2. Bot kanaldaki herkesi takıma ekler
3. Standup session'ı başlar
4. Herkes güncellemelerini paylaşır
5. Raporlar `/standup-report` ile görüntülenir

*💡 İpuçları:*
• İlk kullanımda otomatik kurulum yapılır
• Komutu yazan kişi manager olur
• Manager'lar tüm komutları kullanabilir

*📧 Destek:*
ogun.271010@gmail.com"""
        
        return JSONResponse({
            "response_type": "ephemeral",
            "text": response_text
        })
    
    elif command == "/standup-config":
        # Ayarları göster
        from app.database import SessionLocal
        from app.models import Team, Member
        
        db = SessionLocal()
        try:
            team_id = form_data.get("team_id")
            
            # Takım var mı?
            team = db.query(Team).filter(Team.slack_workspace_id == team_id).first()
            
            if not team:
                db.close()
                return JSONResponse({
                    "response_type": "ephemeral",
                    "text": "❌ Takım bulunamadı!\n\nÖnce bir kanalda `/standup-trigger` yazarak kurulum yapın."
                })
            
            # Kullanıcı yetkili mi?
            member = db.query(Member).filter(
                Member.team_id == team.id,
                Member.slack_user_id == user_id
            ).first()
            
            if member and member.role not in ["manager", "admin"]:
                db.close()
                return JSONResponse({
                    "response_type": "ephemeral",
                    "text": f"❌ Bu komutu sadece yöneticiler kullanabilir.\n\nSizin rolünüz: {member.role}"
                })
            
            # Ayarları al
            config = team.standup_config
            
            if not config:
                db.close()
                return JSONResponse({
                    "response_type": "ephemeral",
                    "text": "❌ Standup ayarları bulunamadı!\n\nÖnce `/standup-trigger` ile kurulum yapın."
                })
            
            # Üye sayısı
            member_count = db.query(Member).filter(
                Member.team_id == team.id,
                Member.active == True
            ).count()
            
            db.close()
            
            # Ayarlar mesajı
            durum = "✅ Aktif" if config.enabled else "⏸️ Pasif"
            
            message = f"""⚙️ *Standup Ayarları*

📊 *Genel Bilgiler*
• Takım: {team.name}
• Durum: {durum}
• Toplam üye: {member_count}

⏰ *Zamanlama*
• Standup saati: {config.time}
• Saat dilimi: {config.timezone}

📝 *Sorular*
1. {config.questions[0] if len(config.questions) > 0 else 'Dün neler yaptın?'}
2. {config.questions[1] if len(config.questions) > 1 else 'Bugün neler yapacaksın?'}
3. {config.questions[2] if len(config.questions) > 2 else 'Önünde bir engel var mı?'}

🔔 *Hatırlatmalar*
• Hatırlatma: {'Açık' if config.remind_non_responders else 'Kapalı'}
• Hatırlatma süresi: {config.reminder_time_minutes} dakika

💡 *İpucu*
Ayarları değiştirmek için veritabanını düzenleyin veya gelişmiş ayarlar yakında eklenecek!"""
            
            return JSONResponse({
                "response_type": "ephemeral",
                "text": message
            })
            
        except Exception as e:
            db.close()
            return JSONResponse({
                "response_type": "ephemeral",
                "text": f"❌ Hata: {str(e)}"
            })
    
    elif command == "/standup-trigger":
        # Otomatik takım kurulumu - Kanaldaki herkesi ekle
        from app.database import SessionLocal
        from app.models import Team, Member, StandupSession, StandupConfig
        from app.config import config
        from datetime import datetime
        from slack_sdk import WebClient
        
        db = SessionLocal()
        try:
            team_id = form_data.get("team_id")
            team_name = form_data.get("team_domain", "Daily StandUp Bot")
            
            # Takım var mı kontrol et
            team = db.query(Team).filter(Team.slack_workspace_id == team_id).first()
            
            if not team:
                # Otomatik takım oluştur
                team = Team(
                    slack_workspace_id=team_id,
                    name=team_name,
                    plan_type="free"
                )
                db.add(team)
                db.commit()
                db.refresh(team)
                
                # Varsayılan config oluştur
                standup_config = StandupConfig(
                    team_id=team.id,
                    time="09:30",
                    timezone="Europe/Istanbul",
                    enabled=True,
                    channel_id=channel_id,
                    questions=config.DEFAULT_QUESTIONS
                )
                db.add(standup_config)
                db.commit()
            
            # Slack API ile kanaldaki üyeleri al
            try:
                from app.config import config as app_config
                client = WebClient(token=app_config.SLACK_BOT_TOKEN)
                
                # Kanaldaki üyeleri al
                response = client.conversations_members(channel=channel_id)
                channel_members = response.get("members", [])
                
                # Her üyeyi takıma ekle
                added_count = 0
                for slack_user_id in channel_members:
                    # Bot'u atlama
                    if slack_user_id.startswith("U"):
                        # Üye zaten var mı?
                        existing = db.query(Member).filter(
                            Member.team_id == team.id,
                            Member.slack_user_id == slack_user_id
                        ).first()
                        
                        if not existing:
                            # Kullanıcı bilgilerini al
                            try:
                                user_info = client.users_info(user=slack_user_id)
                                user_name = user_info.get("user", {}).get("real_name", "Kullanıcı")
                            except:
                                user_name = "Kullanıcı"
                            
                            # Komutu yazan admin olsun
                            role = "manager" if slack_user_id == user_id else "member"
                            
                            member = Member(
                                team_id=team.id,
                                slack_user_id=slack_user_id,
                                name=user_name,
                                role=role
                            )
                            db.add(member)
                            added_count += 1
                
                db.commit()
                
            except Exception as e:
                # Slack API hatası - manuel ekle
                member = db.query(Member).filter(
                    Member.team_id == team.id,
                    Member.slack_user_id == user_id
                ).first()
                
                if not member:
                    member = Member(
                        team_id=team.id,
                        slack_user_id=user_id,
                        name="Admin",
                        role="manager"
                    )
                    db.add(member)
                    db.commit()
                    added_count = 1
            
            # Yetki kontrolü
            member = db.query(Member).filter(
                Member.team_id == team.id,
                Member.slack_user_id == user_id
            ).first()
            
            if member and member.role not in ["manager", "admin"]:
                db.close()
                return JSONResponse({
                    "response_type": "ephemeral",
                    "text": f"❌ Bu komutu sadece yöneticiler kullanabilir.\n\nSizin rolünüz: {member.role}"
                })
            
            # Aktif üyeleri al (admin/manager hariç - onlar cevap vermez)
            members = db.query(Member).filter(
                Member.team_id == team.id,
                Member.active == True,
                ~Member.role.in_(["admin", "manager"])  # Admin ve manager hariç
            ).all()
            
            # Session oluştur
            session = StandupSession(
                team_id=team.id,
                date=datetime.utcnow(),
                status="active",
                total_members=len(members),
                responded_members=0
            )
            db.add(session)
            db.commit()
            db.refresh(session)
            
            session_id = session.id
            
            db.close()
            
            # 30 dakika timeout planla
            from app.slack.timeout_scheduler import schedule_timeout_report
            schedule_timeout_report(session_id, timeout_minutes=30)
            
            # DM'leri arka planda gönder (async)
            import threading
            def send_dms_background():
                from app.slack.dm_handler import send_standup_dms_to_all
                send_standup_dms_to_all(session_id)
            
            thread = threading.Thread(target=send_dms_background)
            thread.start()
            
            # Hemen cevap dön (timeout olmasın)
            
            # Tarih formatla (Türkçe)
            from datetime import datetime
            import locale
            try:
                locale.setlocale(locale.LC_TIME, 'tr_TR.UTF-8')
            except:
                pass
            
            gun_isimleri = {
                0: "Pazartesi",
                1: "Salı", 
                2: "Çarşamba",
                3: "Perşembe",
                4: "Cuma",
                5: "Cumartesi",
                6: "Pazar"
            }
            
            ay_isimleri = {
                1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan",
                5: "Mayıs", 6: "Haziran", 7: "Temmuz", 8: "Ağustos",
                9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
            }
            
            now = datetime.now()
            gun_adi = gun_isimleri[now.weekday()]
            ay_adi = ay_isimleri[now.month]
            tarih_str = f"{now.day} {ay_adi} {now.year}, {gun_adi}"
            
            # Başarı mesajı - ilk kurulum vs normal
            if added_count > 0:
                # İlk kurulum
                message = f"""✅ *Daily Standup başlatıldı!*

📅 {tarih_str}
👥 {len(members)} kişi katılacak
📨 DM'ler gönderiliyor...

🎯 *Nasıl çalışır?*
1. Her üyeye DM gönderilecek ✅
2. Herkes DM'de sorulara cevap verecek
3. Tüm cevaplar otomatik toplanacak
4. `/standup-report` ile raporları görüntüleyin

⏰ Cevaplar 30 dakika içinde bekleniyor!"""
            else:
                # Normal standup
                message = f"""✅ *Daily Standup başlatıldı!*

📅 {tarih_str}
👥 {len(members)} kişi katılacak
📨 DM'ler gönderiliyor...

💬 Herkes DM'lerini kontrol etsin ve sorulara cevap versin!

⏰ Cevaplar 30 dakika içinde bekleniyor!
📊 Rapor için: `/standup-report`"""
            
            # Komutu sil (temiz görünsün)
            try:
                from slack_sdk import WebClient
                from app.config import config as app_config
                client = WebClient(token=app_config.SLACK_BOT_TOKEN)
                
                # Kanala mesaj gönder
                client.chat_postMessage(
                    channel=channel_id,
                    text=message
                )
            except:
                pass
            
            # Komuta cevap (kullanıcıya görünmez)
            return JSONResponse({
                "response_type": "ephemeral",
                "text": "✅ Standup başlatıldı! Kanala mesaj gönderildi.",
                "delete_original": True
            })
            
        except Exception as e:
            db.close()
            return JSONResponse({
                "response_type": "ephemeral",
                "text": f"❌ Hata: {str(e)}"
            })
    
    elif command == "/standup-report":
        # Durum Raporu - Kim cevap verdi, kim vermedi
        from app.database import SessionLocal
        from app.models import Team, StandupSession, Response, Member
        from datetime import datetime
        
        db = SessionLocal()
        try:
            team_id = form_data.get("team_id")
            
            # Takım var mı?
            team = db.query(Team).filter(Team.slack_workspace_id == team_id).first()
            
            if not team:
                db.close()
                return JSONResponse({
                    "response_type": "ephemeral",
                    "text": "❌ Takım bulunamadı!\n\nÖnce `/standup-trigger` ile kurulum yapın."
                })
            
            # Yetki kontrolü - Sadece admin/manager
            member = db.query(Member).filter(
                Member.team_id == team.id,
                Member.slack_user_id == user_id
            ).first()
            
            if not member or member.role not in ["admin", "manager"]:
                db.close()
                return JSONResponse({
                    "response_type": "ephemeral",
                    "text": "❌ Bu komutu sadece yöneticiler kullanabilir."
                })
            
            # Bugünkü aktif session'ı bul
            today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            
            session = db.query(StandupSession).filter(
                StandupSession.team_id == team.id,
                StandupSession.date >= today_start,
                StandupSession.status == "active"
            ).order_by(StandupSession.date.desc()).first()
            
            if not session:
                db.close()
                return JSONResponse({
                    "response_type": "ephemeral",
                    "text": "📭 *Bugün aktif standup yok.*\n\n`/standup-trigger` ile yeni standup başlatın."
                })
            
            # Tüm üyeleri al (admin/manager hariç)
            all_members = db.query(Member).filter(
                Member.team_id == team.id,
                Member.active == True,
                ~Member.role.in_(["admin", "manager"])
            ).all()
            
            # Cevap verenleri al
            responses = db.query(Response).filter(Response.session_id == session.id).all()
            responded_member_ids = [r.member_id for r in responses]
            
            # Cevap verenleri ve vermeyenleri ayır
            responded = [m for m in all_members if m.id in responded_member_ids]
            not_responded = [m for m in all_members if m.id not in responded_member_ids]
            
            # Tarih formatla
            gun_isimleri = {
                0: "Pazartesi", 1: "Salı", 2: "Çarşamba",
                3: "Perşembe", 4: "Cuma", 5: "Cumartesi", 6: "Pazar"
            }
            ay_isimleri = {
                1: "Ocak", 2: "Şubat", 3: "Mart", 4: "Nisan",
                5: "Mayıs", 6: "Haziran", 7: "Temmuz", 8: "Ağustos",
                9: "Eylül", 10: "Ekim", 11: "Kasım", 12: "Aralık"
            }
            
            gun_adi = gun_isimleri[session.date.weekday()]
            ay_adi = ay_isimleri[session.date.month]
            tarih_str = f"{session.date.day} {ay_adi} {session.date.year}, {gun_adi}"
            
            katilim_orani = int((len(responded) / len(all_members) * 100)) if all_members else 0
            
            # Durum raporu oluştur
            message = f"""📊 *STANDUP DURUM RAPORU*

📅 {tarih_str}
👥 Katılım: {len(responded)}/{len(all_members)} kişi ({katilim_orani}%)

"""
            
            if responded:
                message += "✅ *Cevap Verenler:*\n"
                for m in responded:
                    message += f"• {m.name}\n"
                message += "\n"
            
            if not_responded:
                message += "⏳ *Henüz Cevap Vermeyenler:*\n"
                for m in not_responded:
                    message += f"• {m.name}\n"
                message += "\n"
            
            if session.status == "completed":
                message += "✅ *Standup tamamlandı!*\n"
                message += "_Detaylı rapor DM'nize gönderildi._"
            else:
                message += "⏰ *Standup devam ediyor...*\n"
                message += "_Tüm cevaplar geldiğinde otomatik rapor gönderilecek._"
            
            db.close()
            
            return JSONResponse({
                "response_type": "ephemeral",
                "text": message
            })
            
        except Exception as e:
            db.close()
            return JSONResponse({
                "response_type": "ephemeral",
                "text": f"❌ Hata: {str(e)}"
            })
    
    else:
        return JSONResponse({
            "response_type": "ephemeral",
            "text": f"Bilinmeyen komut: {command}"
        })
