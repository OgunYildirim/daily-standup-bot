"""
Slack Bot Instance ve Temel Event Handler'lar
"""

from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from slack_sdk import WebClient

from app.config import config

# Slack Bot App instance oluştur
app = App(
    token=config.SLACK_BOT_TOKEN,
    signing_secret=config.SLACK_SIGNING_SECRET
)

# Web client (API çağrıları için)
client = WebClient(token=config.SLACK_BOT_TOKEN)


@app.event("app_home_opened")
def handle_app_home_opened(event, client, logger):
    """
    Kullanıcı bot'un ana sayfasını açtığında
    """
    user_id = event["user"]
    
    try:
        # Ana sayfa görünümünü güncelle
        client.views_publish(
            user_id=user_id,
            view={
                "type": "home",
                "blocks": [
                    {
                        "type": "header",
                        "text": {
                            "type": "plain_text",
                            "text": "🏠 Daily Standup Bot"
                        }
                    },
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": "*Hoş geldiniz!* 👋\n\nDaily Standup Bot, ekibinizin günlük standup toplantılarını otomatikleştirir ve zaman kazandırır."
                        }
                    },
                    {
                        "type": "divider"
                    },
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": "*📊 İstatistikler*\n• Bugünkü katılım: -\n• Bu haftaki toplam standup: -\n• Ortalama katılım oranı: -"
                        }
                    },
                    {
                        "type": "actions",
                        "elements": [
                            {
                                "type": "button",
                                "text": {
                                    "type": "plain_text",
                                    "text": "⚙️ Ayarlar"
                                },
                                "action_id": "open_settings"
                            },
                            {
                                "type": "button",
                                "text": {
                                    "type": "plain_text",
                                    "text": "📈 Raporlar"
                                },
                                "action_id": "view_reports"
                            }
                        ]
                    }
                ]
            }
        )
    except Exception as e:
        logger.error(f"Ana sayfa güncellenirken hata: {e}")


@app.event("team_join")
def handle_team_join(event, client, logger):
    """
    Yeni bir üye workspace'e katıldığında
    """
    user_id = event["user"]["id"]
    
    try:
        # Hoş geldin mesajı gönder
        client.chat_postMessage(
            channel=user_id,
            text="Daily Standup Bot'a hoş geldin! 🎉",
            blocks=[
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": "👋 Merhaba! Daily Standup Bot'a hoş geldin.\n\nEkibinle birlikte günlük standup'lara katılabilir ve zaman kazanabilirsin!"
                    }
                }
            ]
        )
    except Exception as e:
        logger.error(f"Hoş geldin mesajı gönderilirken hata: {e}")


@app.event("message")
def handle_message_events(body, logger):
    """
    Mesaj event'lerini logla (gerekirse işle)
    """
    logger.debug(f"Mesaj alındı: {body}")


# Global error handler
@app.error
def custom_error_handler(error, body, logger):
    """
    Hata yakalandığında
    """
    logger.error(f"Hata oluştu: {error}")
    logger.error(f"Request body: {body}")


def start_bot():
    """
    Bot'u başlat (Socket Mode ile)
    """
    from slack_bolt.adapter.socket_mode import SocketModeHandler
    
    # Socket mode handler (geliştirme için)
    # Production'da webhook kullanılacak
    handler = SocketModeHandler(app, config.SLACK_APP_TOKEN)
    
    print("⚡ Bot başlatılıyor...")
    handler.start()
