import uuid
import hashlib
import hmac
import json
import random
import string
from datetime import datetime, timedelta
from typing import Dict, Any
from app.config import settings

def generate_id(prefix: str = "id") -> str:
    """Generate a unique ID with the given prefix"""
    random_suffix = ''.join(random.choices(string.ascii_letters + string.digits, k=16))
    return f"{prefix}_{random_suffix}"

def generate_webhook_signature(payload: Dict[str, Any], secret: str) -> str:
    """Generate HMAC-SHA256 signature for webhook payload
    
    Args:
        payload: The payload dictionary
        secret: The merchant's webhook secret
        
    Returns:
        Hex-encoded HMAC-SHA256 signature
    """
    # Use exact JSON string without whitespace changes
    message = json.dumps(payload, separators=(',', ':'), sort_keys=False)
    signature = hmac.new(
        secret.encode(),
        message.encode(),
        hashlib.sha256
    ).hexdigest()
    return signature

def verify_webhook_signature(payload: Dict[str, Any], signature: str, secret: str) -> bool:
    """Verify webhook signature
    
    Args:
        payload: The payload dictionary
        signature: The provided signature
        secret: The merchant's webhook secret
        
    Returns:
        True if signature is valid, False otherwise
    """
    expected_signature = generate_webhook_signature(payload, secret)
    return hmac.compare_digest(signature, expected_signature)

def get_retry_interval(attempt: int) -> int:
    """Get retry interval in seconds based on attempt number
    
    Production intervals:
    - Attempt 1: 0 seconds (immediate)
    - Attempt 2: 60 seconds (1 minute)
    - Attempt 3: 300 seconds (5 minutes)
    - Attempt 4: 1800 seconds (30 minutes)
    - Attempt 5: 7200 seconds (2 hours)
    
    Test intervals (when WEBHOOK_RETRY_INTERVALS_TEST=true):
    - Attempt 1: 0 seconds
    - Attempt 2: 5 seconds
    - Attempt 3: 10 seconds
    - Attempt 4: 15 seconds
    - Attempt 5: 20 seconds
    """
    if settings.webhook_retry_intervals_test:
        test_intervals = [0, 5, 10, 15, 20]
        return test_intervals[min(attempt - 1, 4)]
    else:
        # Production intervals
        intervals = [0, 60, 300, 1800, 7200]
        return intervals[min(attempt - 1, 4)]

def get_next_retry_time(attempt: int) -> datetime:
    """Calculate next retry time based on attempt number"""
    delay_seconds = get_retry_interval(attempt + 1)
    return datetime.utcnow() + timedelta(seconds=delay_seconds)
