"""
Slack Block Kit Şablonları
Güzel ve interaktif mesaj tasarımları
"""

from typing import List, Dict, Any
from datetime import datetime


def standup_prompt_blocks(questions: List[str], session_id: int) -> List[Dict[str, Any]]:
    """
    Standup soruları için interaktif Block Kit mesajı
    
    Args:
        questions: Sorulacak sorular listesi
        session_id: Standup oturum ID'si
        
    Returns:
        Slack Block Kit formatında bloklar
    """
    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "🌅 Günlük Standup Zamanı!",
                "emoji": True
            }
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "Merhaba! Bugünkü standup için aşağıdaki soruları cevaplayabilir misin? 😊"
            }
        },
        {
            "type": "divider"
        }
    ]
    
    # Her soru için input bloğu ekle
    for i, question in enumerate(questions):
        blocks.append({
            "type": "input",
            "block_id": f"question_{i}",
            "element": {
                "type": "plain_text_input",
                "action_id": f"answer_{i}",
                "multiline": True,
                "placeholder": {
                    "type": "plain_text",
                    "text": "Cevabını buraya yaz..."
                }
            },
            "label": {
                "type": "plain_text",
                "text": question,
                "emoji": True
            }
        })
    
    # Gönder butonu
    blocks.append({
        "type": "actions",
        "block_id": "submit_actions",
        "elements": [
            {
                "type": "button",
                "text": {
                    "type": "plain_text",
                    "text": "📤 Gönder",
                    "emoji": True
                },
                "style": "primary",
                "action_id": "submit_standup",
                "value": str(session_id)
            },
            {
                "type": "button",
                "text": {
                    "type": "plain_text",
                    "text": "⏰ Sonra Hatırlat",
                    "emoji": True
                },
                "action_id": "remind_later",
                "value": str(session_id)
            }
        ]
    })
    
    return blocks


def standup_summary_blocks(
    date: datetime,
    responses: List[Dict[str, Any]],
    participation_rate: float,
    total_members: int,
    responded_members: int
) -> List[Dict[str, Any]]:
    """
    Standup özet raporu için Block Kit mesajı
    
    Args:
        date: Standup tarihi
        responses: Cevaplar listesi
        participation_rate: Katılım oranı
        total_members: Toplam üye sayısı
        responded_members: Cevap veren üye sayısı
        
    Returns:
        Slack Block Kit formatında bloklar
    """
    blocks = [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": f"📊 Standup Raporu - {date.strftime('%d.%m.%Y')}",
                "emoji": True
            }
        },
        {
            "type": "section",
            "fields": [
                {
                    "type": "mrkdwn",
                    "text": f"*Katılım:*\n{responded_members}/{total_members} kişi ({participation_rate:.1f}%)"
                },
                {
                    "type": "mrkdwn",
                    "text": f"*Durum:*\n{'✅ Tamamlandı' if participation_rate == 100 else '⏳ Devam Ediyor'}"
                }
            ]
        },
        {
            "type": "divider"
        }
    ]
    
    # Her üyenin cevaplarını ekle
    for response in responses:
        member_name = response.get("member_name", "Bilinmeyen")
        answers = response.get("answers", {})
        
        # Üye başlığı
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*👤 {member_name}*"
            }
        })
        
        # Cevaplar
        answer_text = ""
        for question, answer in answers.items():
            answer_text += f"*{question}*\n{answer}\n\n"
        
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": answer_text.strip()
            }
        })
        
        blocks.append({"type": "divider"})
    
    # Footer
    blocks.append({
        "type": "context",
        "elements": [
            {
                "type": "mrkdwn",
                "text": f"🤖 Daily Standup Bot tarafından otomatik oluşturuldu • {datetime.now().strftime('%H:%M')}"
            }
        ]
    })
    
    return blocks


def welcome_message_blocks(team_name: str) -> List[Dict[str, Any]]:
    """
    Yeni takım için hoş geldin mesajı
    
    Args:
        team_name: Takım adı
        
    Returns:
        Slack Block Kit formatında bloklar
    """
    return [
        {
            "type": "header",
            "text": {
                "type": "plain_text",
                "text": "🎉 Daily Standup Bot'a Hoş Geldiniz!",
                "emoji": True
            }
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"Merhaba *{team_name}* ekibi! 👋\n\nDaily Standup Bot'u yüklediğiniz için teşekkürler. Artık günlük standup toplantılarınız otomatik olarak yönetilecek ve ekibiniz haftada saatler kazanacak! ⏰"
            }
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "*🚀 Hızlı Başlangıç:*\n\n1️⃣ `/standup-config` komutu ile ayarları yapılandırın\n2️⃣ Standup kanalını seçin\n3️⃣ Standup saatini belirleyin\n4️⃣ Hazırsınız! Bot her gün otomatik çalışacak"
            }
        },
        {
            "type": "divider"
        },
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "*📋 Kullanılabilir Komutlar:*\n\n• `/standup-config` - Ayarları yapılandır\n• `/standup-report` - Geçmiş raporları görüntüle\n• `/standup-trigger` - Manuel standup başlat\n• `/standup-help` - Yardım"
            }
        },
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "⚙️ Ayarları Yapılandır",
                        "emoji": True
                    },
                    "style": "primary",
                    "action_id": "open_config"
                }
            ]
        }
    ]


def config_modal_view(current_config: Dict[str, Any] = None) -> Dict[str, Any]:
    """
    Standup yapılandırma modal'ı
    
    Args:
        current_config: Mevcut yapılandırma (varsa)
        
    Returns:
        Slack modal view
    """
    if current_config is None:
        current_config = {
            "time": "09:30",
            "timezone": "Europe/Istanbul",
            "channel_id": "",
            "questions": [
                "Dün neler yaptın? 📝",
                "Bugün neler yapacaksın? 🎯",
                "Önünde bir engel var mı? 🚧"
            ]
        }
    
    return {
        "type": "modal",
        "callback_id": "standup_config_modal",
        "title": {
            "type": "plain_text",
            "text": "Standup Ayarları"
        },
        "submit": {
            "type": "plain_text",
            "text": "Kaydet"
        },
        "close": {
            "type": "plain_text",
            "text": "İptal"
        },
        "blocks": [
            {
                "type": "input",
                "block_id": "channel_block",
                "element": {
                    "type": "channels_select",
                    "action_id": "channel_select",
                    "initial_channel": current_config.get("channel_id") if current_config.get("channel_id") else None,
                    "placeholder": {
                        "type": "plain_text",
                        "text": "Kanal seçin"
                    }
                },
                "label": {
                    "type": "plain_text",
                    "text": "Standup Kanalı"
                }
            },
            {
                "type": "input",
                "block_id": "time_block",
                "element": {
                    "type": "timepicker",
                    "action_id": "time_select",
                    "initial_time": current_config.get("time", "09:30"),
                    "placeholder": {
                        "type": "plain_text",
                        "text": "Saat seçin"
                    }
                },
                "label": {
                    "type": "plain_text",
                    "text": "Standup Saati"
                }
            },
            {
                "type": "input",
                "block_id": "manager_block",
                "element": {
                    "type": "users_select",
                    "action_id": "manager_select",
                    "placeholder": {
                        "type": "plain_text",
                        "text": "Yönetici seçin (opsiyonel)"
                    }
                },
                "label": {
                    "type": "plain_text",
                    "text": "Rapor Gönderilecek Yönetici"
                },
                "optional": True
            }
        ]
    }


def reminder_blocks(member_name: str) -> List[Dict[str, Any]]:
    """
    Standup hatırlatma mesajı
    
    Args:
        member_name: Üye adı
        
    Returns:
        Slack Block Kit formatında bloklar
    """
    return [
        {
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"👋 Merhaba {member_name}!\n\nBugünkü standup'a henüz cevap vermedin. Birkaç dakika ayırabilir misin? ⏰"
            }
        },
        {
            "type": "actions",
            "elements": [
                {
                    "type": "button",
                    "text": {
                        "type": "plain_text",
                        "text": "✍️ Şimdi Cevapla",
                        "emoji": True
                    },
                    "style": "primary",
                    "action_id": "open_standup_form"
                }
            ]
        }
    ]
