"""
DM Gönderme Takip - Duplicate DM önleme
"""

# Global set - hangi session'lara DM gönderildi
_dm_sent_sessions = set()

def mark_dm_sent(session_id: int):
    """Session'a DM gönderildi olarak işaretle"""
    _dm_sent_sessions.add(session_id)

def is_dm_sent(session_id: int) -> bool:
    """Session'a DM gönderilmiş mi?"""
    return session_id in _dm_sent_sessions

def clear_dm_tracking():
    """Tracking'i temizle (test için)"""
    _dm_sent_sessions.clear()
