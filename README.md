# 🤖 Daily Standup Bot

Slack için akıllı daily standup botu. Ekip toplantılarını otomatikleştirin, zamandan tasarruf edin!

[![Python](https://img.shields.io/badge/Python-3.9+-blue.svg)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)](https://fastapi.tiangolo.com/)
[![Slack](https://img.shields.io/badge/Slack-Bot-purple.svg)](https://slack.com/)

---

## 🎯 Özellikler

- ✅ **Otomatik DM Gönderimi** - Tek tuşla tüm ekibe mesaj
- ✅ **Akıllı Rapor Sistemi** - Gerçek zamanlı + timeout korumalı
- ✅ **Gizlilik Odaklı** - Raporlar sadece yöneticilere gider
- ✅ **Durum Takibi** - Kim cevap verdi, kim vermedi
- ✅ **Timeout Yönetimi** - 30 dakika sonra otomatik rapor
- ✅ **Rol Tabanlı Yetki** - Admin/Manager/Member rolleri

---

## 🚀 Hızlı Başlangıç

### 1. Kurulum

```bash
# Projeyi klonlayın
git clone https://github.com/KULLANICI_ADINIZ/daily-standup-bot.git
cd daily-standup-bot

# Virtual environment oluşturun
python -m venv venv
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac

# Bağımlılıkları yükleyin
pip install -r requirements.txt
```

### 2. Slack App Kurulumu

1. https://api.slack.com/apps adresine gidin
2. "Create New App" → "From scratch"
3. Gerekli izinleri ekleyin:
   - `chat:write`
   - `commands`
   - `users:read`
   - `channels:read`
   - `im:write`

4. Slash komutlarını ekleyin:
   - `/standup-trigger`
   - `/standup-report`
   - `/standup-config`
   - `/standup-help`

### 3. Yapılandırma

`.env` dosyası oluşturun:

```env
SLACK_BOT_TOKEN=xoxb-your-token
SLACK_SIGNING_SECRET=your-signing-secret
DATABASE_URL=sqlite:///./standup.db
```

### 4. Çalıştırma

```bash
python run.py
```

Ngrok ile public URL:
```bash
ngrok http 8000
```

---

## 💻 Kullanım

### Yönetici Komutları

**Standup Başlat:**
```
/standup-trigger
```
Kanaldaki tüm üyelere DM gönderir, 30 dakika timer başlatır.

**Durum Kontrol:**
```
/standup-report
```
Kim cevap verdi, kim vermedi gösterir.

**Ayarları Görüntüle:**
```
/standup-config
```

**Yardım:**
```
/standup-help
```

### Kullanıcı Akışı

1. DM alır (3 soru)
2. Cevaplarını yazar
3. Sistem otomatik kaydeder
4. Yönetici raporu görür

---

## 🏗️ Mimari

```
BotSystem/
├── app/
│   ├── slack/          # Slack entegrasyonu
│   │   ├── bot.py      # Bot instance
│   │   ├── commands.py # Slash komutlar
│   │   ├── dm_handler.py # DM gönderme
│   │   └── auto_report.py # Otomatik rapor
│   ├── models.py       # Database modelleri
│   ├── database.py     # DB bağlantısı
│   └── config.py       # Yapılandırma
├── run.py              # Ana uygulama
└── requirements.txt    # Bağımlılıklar
```

---

## 🛠️ Teknolojiler

- **Backend:** Python 3.9+, FastAPI
- **Slack:** Slack Bolt SDK, WebClient API
- **Database:** SQLAlchemy, SQLite
- **Scheduler:** APScheduler
- **Async:** Threading, Background jobs

---

## 📊 Nasıl Çalışır?

### 1. Standup Başlatma
```
Admin → /standup-trigger
  ↓
Session oluştur
  ↓
Tüm üyelere DM gönder (threading)
  ↓
30 dakika timeout planla
```

### 2. Cevap Toplama
```
Kullanıcı DM'de cevap verir
  ↓
Sistem parse eder
  ↓
Veritabanına kaydeder
  ↓
Tamamlanma kontrolü
```

### 3. Otomatik Rapor
```
Herkes cevap verdi MI?
  ├─ EVET → Anında rapor gönder
  └─ HAYIR → 30 dk bekle
       ↓
    Timeout raporu gönder
    (cevap vermeyenlerle)
```

---

## 🔒 Gizlilik

- Raporlar **sadece** admin/manager'lara gider
- Gruba **hiçbir mesaj** gönderilmez
- Kullanıcılar rahatça paylaşabilir
- Role-based access control

---

## 📈 Sonuçlar

- ⏱️ **%85 zaman tasarrufu** (30 dk → 5 dk)
- 🔒 **Tam gizlilik** koruması
- 📊 **Otomatik raporlama**
- ⚡ **Gerçek zamanlı** bildirimler

---

## 🤝 Katkıda Bulunma

1. Fork edin
2. Feature branch oluşturun (`git checkout -b feature/amazing`)
3. Commit edin (`git commit -m 'Add amazing feature'`)
4. Push edin (`git push origin feature/amazing`)
5. Pull Request açın

---

## 📝 Lisans

MIT License - Detaylar için [LICENSE](LICENSE) dosyasına bakın.

---

## 👤 Geliştirici

**Ogun Yildirim**

- LinkedIn: www.linkedin.com/in/ogün-yıldırım
- GitHub: https://github.com/OgunYildirim
- Email: ogun.271010@gmail.com

---

## ⭐ Destek

Projeyi beğendiyseniz yıldız verin! ⭐

---

**Made with ❤️ for productive teams**
