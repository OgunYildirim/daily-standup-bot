"""
Test: Basit Slack Komut Testi
"""

from app.slack.bot import app

@app.command("/test-bot")
def handle_test(ack, respond):
    """Basit test komutu"""
    ack()
    respond("Bot calisiyor! 🎉")

print("Test komutu yuklendi: /test-bot")
