"""Safety guard module for pharmacy compliance.

Provides:
1. Disclaimer appending to pharmacist replies
2. Red-flag symptom detection (emergency escalation)
3. Dosage/prescription advice blocking
4. Private chat enforcement for prescription uploads
"""
from __future__ import annotations

import re
from typing import Tuple, List, Set

# =============================================================================
# Constants
# =============================================================================

DISCLAIMER = """

⚠️ **Disclaimer:** This information is for general guidance only and does not replace professional medical advice. Please consult a licensed pharmacist or doctor for personalized recommendations."""

# Emergency symptoms that require immediate attention
RED_FLAG_KEYWORDS: Set[str] = {
    # English
    "chest pain", "heart attack", "can't breathe", "cannot breathe", "trouble breathing",
    "difficulty breathing", "shortness of breath", "severe allergic", "anaphylaxis",
    "overdose", "took too many", "swallowed pills", "suicide", "suicidal",
    "severe bleeding", "heavy bleeding", "coughing blood", "vomiting blood",
    "unconscious", "seizure", "stroke", "paralysis", "sudden numbness",
    "severe headache", "worst headache", "poisoning", "poison",
    # Amharic (transliterated common terms)
    "ልብ ህመም", "መተንፈስ", "ደም", "መርዝ",
}

# Keywords that indicate dosage/prescription advice requests
ESCALATION_KEYWORDS: Set[str] = {
    # Dosage related
    "how much should i take", "what dose", "dosage for", "how many pills",
    "safe dose", "maximum dose", "can i take more", "increase dose",
    "double dose", "missed dose", "overdose amount",
    # Prescription related
    "prescribe", "prescription for", "need prescription", "without prescription",
    "get prescription", "write prescription",
    # Vulnerable populations
    "pregnant", "pregnancy", "breastfeeding", "nursing mother",
    "baby", "infant", "child", "children", "toddler", "newborn",
    "elderly", "kidney disease", "liver disease", "heart condition",
    "diabetes medication", "blood thinner", "chronic condition",
    # Drug interactions
    "mix with", "take together", "drug interaction", "combine with",
}

# Urgent response for red flags
URGENT_RESPONSE = """🚨 **URGENT - Seek Immediate Medical Help**

Based on what you described, please:

1. **Call emergency services immediately** (Ethiopia: 911 or 907)
2. **Go to the nearest hospital emergency room**
3. **Do not wait** - these symptoms require urgent medical attention

📞 Emergency Contacts:
• Ambulance: 907
• Police: 991
• Fire: 993

Our pharmacist has been notified and will follow up, but please seek emergency care NOW.
"""

ESCALATION_RESPONSE = """💊 **Pharmacist Consultation Required**

Your question involves medical advice that should be provided by a licensed pharmacist or doctor. I've forwarded your question to our pharmacy team.

📞 For faster assistance, please:
• Call: +251 91 475 9738
• Visit our pharmacy in person

A pharmacist will respond to your message shortly.
"""

PRIVATE_CHAT_REQUIRED = """🔒 **Private Chat Required**

For your privacy and security, prescription uploads and refill requests must be sent in a private chat with me.

👉 Please click here to message me directly: @{bot_username}

Then tap /start to begin.
"""


# =============================================================================
# Functions
# =============================================================================

def append_disclaimer(text: str) -> str:
    """Append standard medical disclaimer to any pharmacist response."""
    if DISCLAIMER.strip() in text:
        return text  # Already has disclaimer
    return text + DISCLAIMER


def detect_red_flags(text: str) -> Tuple[bool, List[str]]:
    """
    Detect emergency/red-flag symptoms in user message.
    
    Returns:
        Tuple of (is_red_flag, list of matched keywords)
    """
    text_lower = text.lower()
    matched = []
    
    for keyword in RED_FLAG_KEYWORDS:
        if keyword.lower() in text_lower:
            matched.append(keyword)
    
    return len(matched) > 0, matched


def should_escalate(text: str) -> Tuple[bool, List[str]]:
    """
    Check if message contains dosage/prescription advice requests
    that should be escalated to a real pharmacist.
    
    Returns:
        Tuple of (should_escalate, list of matched keywords)
    """
    text_lower = text.lower()
    matched = []
    
    for keyword in ESCALATION_KEYWORDS:
        if keyword.lower() in text_lower:
            matched.append(keyword)
    
    return len(matched) > 0, matched


def is_private_chat(update) -> bool:
    """Check if message is from a private chat."""
    return update.effective_chat.type == "private"


def get_private_chat_message(bot_username: str) -> str:
    """Get the private chat required message."""
    return PRIVATE_CHAT_REQUIRED.format(bot_username=bot_username)


def get_urgent_response() -> str:
    """Get the emergency response message."""
    return URGENT_RESPONSE


def get_escalation_response() -> str:
    """Get the escalation response message."""
    return ESCALATION_RESPONSE


def sanitize_user_input(text: str, max_length: int = 1000) -> str:
    """
    Sanitize user input to prevent abuse.
    
    - Truncates to max length
    - Removes excessive whitespace
    - Removes potential command injections
    """
    if not text:
        return ""
    
    # Truncate
    text = text[:max_length]
    
    # Remove excessive whitespace
    text = re.sub(r'\s+', ' ', text).strip()
    
    # Remove potential bot command patterns (except at start)
    # This prevents users from injecting commands mid-message
    text = re.sub(r'(?<!^)/\w+', '', text)
    
    return text


# =============================================================================
# Admin Notification Helpers
# =============================================================================

def format_red_flag_alert(user_id: int, username: str | None, message: str, keywords: List[str]) -> str:
    """Format alert message for admins when red flag detected."""
    return f"""🚨 **RED FLAG ALERT**

⚠️ A user may need emergency help!

👤 User: {username or 'Unknown'} (ID: {user_id})
🔍 Detected: {', '.join(keywords)}

💬 Message:
{message[:500]}

Please follow up if appropriate.
"""


def format_escalation_alert(user_id: int, username: str | None, message: str, keywords: List[str]) -> str:
    """Format alert message for admins when escalation needed."""
    return f"""💊 **Pharmacist Consultation Needed**

A user has a question requiring professional advice.

👤 User: {username or 'Unknown'} (ID: {user_id})
🔍 Topic: {', '.join(keywords[:3])}

💬 Question:
{message[:500]}

Please respond to the user directly.
"""
