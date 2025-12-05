# 🤖 Daily Standup Bot - LinkedIn Paylaşımı

## Proje Özeti

Slack için **Daily Standup Bot** geliştirdim. Ekiplerin günlük standup toplantılarını otomatikleştiren, gizlilik odaklı bir çözüm.

---

## 🛠️ Teknik Stack

**Backend:**
- **Python 3.9+** - Ana dil
- **FastAPI** - Asenkron REST API framework
- **Slack Bolt SDK** - Slack entegrasyonu
- **SQLAlchemy** - ORM (Object-Relational Mapping)
- **SQLite** - Veritabanı (production'da PostgreSQL)
- **APScheduler** - Zamanlayıcı (timeout yönetimi)

**Mimari:**
- **Event-Driven Architecture** - Slack event'lerini dinler
- **Asenkron İşleme** - Threading ile DM gönderimi
- **RESTful API** - Webhook endpoint'leri
- **Database-First Design** - İlişkisel veri modeli

---

## 🎯 Temel Özellikler

### 1. Otomatik Üye Yönetimi
```python
# Slack API ile kanaldaki tüm üyeleri otomatik çek
response = client.conversations_members(channel=channel_id)
# Admin/manager hariç tüm üyelere DM gönder
members = query(Member).filter(~Member.role.in_(["admin", "manager"]))
```

### 2. Asenkron DM Sistemi
```python
# Timeout önleme için threading
thread = threading.Thread(target=send_dms_background)
thread.start()
# Slack'e hemen 200 OK dön
```

### 3. Akıllı Rapor Sistemi
- **Gerçek Zamanlı:** Son cevap geldiğinde otomatik rapor
- **Timeout Koruması:** 30 dakika sonra zorunlu rapor
- **Duplicate Önleme:** Global tracking ile aynı session'a tekrar DM gönderimi engellendi

### 4. Scheduler Entegrasyonu
```python
# APScheduler ile timeout yönetimi
scheduler.add_job(
    send_timeout_report,
    'date',
    run_date=datetime.now() + timedelta(minutes=30),
    args=[session_id]
)
```

---

## 🏗️ Mimari Kararlar

### Event-Driven Pattern
- Slack event'leri webhook ile yakalanır
- FastAPI async endpoint'ler ile işlenir
- Background thread'ler ile uzun işlemler

### Database Schema
```
Team → StandupConfig (1:1)
Team → Members (1:N)
Team → StandupSessions (1:N)
StandupSession → Responses (1:N)
```

### Gizlilik Odaklı Tasarım
- Raporlar sadece admin/manager'lara DM ile gider
- Gruba hiçbir mesaj gönderilmez
- Role-based access control (RBAC)

---

## 🚀 Teknik Zorluklar & Çözümler

### 1. Slack Timeout Sorunu
**Problem:** Slack 3 saniye içinde cevap bekliyor, DM gönderimi uzun sürüyor.
**Çözüm:** Threading ile arka planda DM gönderimi, hemen 200 OK dönüşü.

### 2. Duplicate DM Önleme
**Problem:** Aynı session için birden fazla DM gidiyordu.
**Çözüm:** Global set ile tracking sistemi.
```python
_dm_sent_sessions = set()
if session_id in _dm_sent_sessions:
    return  # Skip
mark_dm_sent(session_id)
```

### 3. Otomatik Rapor Tetikleme
**Problem:** Hem "herkes cevap verdi" hem de "timeout" senaryoları.
**Çözüm:** 
- Her cevap sonrası kontrol (100% tamamlanma)
- APScheduler ile 30 dakika timeout
- Session status ile duplicate rapor önleme

---

## 📊 Sonuç

**2500+ satır kod**
**Production-ready** mimari
**Scalable** tasarım (multi-team support)
**Gizlilik odaklı** yaklaşım

Ekipler için günlük standup sürecini otomatikleştiren, gizliliği ön planda tutan, teknik olarak sağlam bir çözüm.

---

## 🔗 Tech Stack Özeti
`#Python` `#FastAPI` `#SlackBot` `#SQLAlchemy` `#AsyncProgramming` `#EventDriven` `#RestAPI` `#Automation`

---

**GitHub:** [Link eklenecek]
**Demo:** [Video eklenecek]
