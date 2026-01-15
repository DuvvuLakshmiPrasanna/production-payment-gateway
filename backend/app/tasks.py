from celery import shared_task
from app.database import SessionLocal
from app.models import Payment, WebhookLog, Refund, Merchant, Order
from app.config import settings
from app.utils import generate_id, generate_webhook_signature, get_next_retry_time
import requests
import json
import logging
import time
import random
from datetime import datetime

logger = logging.getLogger(__name__)

@shared_task(bind=True, max_retries=3)
def process_payment_job(self, payment_id: str):
    """Process payment asynchronously
    
    Job receives payment ID as input parameter
    Implementation steps:
    1. Fetch payment record from database
    2. Simulate payment processing delay (5-10 seconds or TEST_PROCESSING_DELAY)
    3. Determine outcome based on success rate (90% UPI, 95% Card)
    4. Update payment status (success or failed)
    5. Enqueue webhook delivery job
    """
    db = SessionLocal()
    try:
        logger.info(f"Processing payment {payment_id}")
        
        # Fetch payment record
        payment = db.query(Payment).filter(Payment.id == payment_id).first()
        if not payment:
            logger.error(f"Payment {payment_id} not found")
            return {"status": "failed", "message": "Payment not found"}
        
        # Simulate payment processing delay
        if settings.test_mode:
            delay = settings.test_processing_delay / 1000.0  # Convert to seconds
        else:
            delay = random.uniform(5, 10)
        
        logger.info(f"Payment {payment_id}: Processing with delay {delay}s")
        time.sleep(delay)
        
        # Determine payment outcome
        if settings.test_mode:
            # Use test mode override
            success = settings.test_payment_success
        else:
            # Use realistic success rates
            if payment.method == "upi":
                success = random.random() < 0.90  # 90% success for UPI
            else:  # card
                success = random.random() < 0.95  # 95% success for Card
        
        # Update payment status
        if success:
            payment.status = "success"
            logger.info(f"Payment {payment_id} succeeded")
            event = "payment.success"
        else:
            payment.status = "failed"
            payment.error_code = "PAYMENT_DECLINED"
            payment.error_description = "Payment was declined by the payment processor"
            logger.info(f"Payment {payment_id} failed")
            event = "payment.failed"
        
        payment.updated_at = datetime.utcnow()
        db.commit()
        
        # Get merchant webhook config
        merchant = payment.merchant
        if merchant.webhook_url:
            # Enqueue webhook delivery job
            payload = {
                "event": event,
                "timestamp": int(datetime.utcnow().timestamp()),
                "data": {
                    "payment": {
                        "id": payment.id,
                        "order_id": payment.order_id,
                        "amount": payment.amount,
                        "currency": payment.currency,
                        "method": payment.method,
                        "vpa": payment.vpa,
                        "status": payment.status,
                        "created_at": payment.created_at.isoformat() + "Z" if payment.created_at else None
                    }
                }
            }
            
            deliver_webhook_job.delay(
                str(merchant.id),
                event,
                payload
            )
        
        return {"status": "completed", "payment_id": payment_id, "event": event}
    
    except Exception as e:
        logger.error(f"Error processing payment {payment_id}: {str(e)}", exc_info=True)
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=min(2 ** self.request.retries, 3600))
    finally:
        db.close()

@shared_task(bind=True, max_retries=5)
def deliver_webhook_job(self, merchant_id: str, event: str, payload: dict):
    """Deliver webhook to merchant with retry logic
    
    Job receives merchant ID, event type, and payload
    Implementation steps:
    1. Fetch merchant details
    2. Generate HMAC-SHA256 signature
    3. Send HTTP POST request with signature header
    4. Log webhook attempt
    5. Handle retry logic (5 attempts with exponential backoff)
    """
    db = SessionLocal()
    try:
        logger.info(f"Delivering webhook for event {event} to merchant {merchant_id}")
        
        # Fetch merchant details
        merchant = db.query(Merchant).filter(Merchant.id == merchant_id).first()
        if not merchant:
            logger.error(f"Merchant {merchant_id} not found")
            return {"status": "failed", "message": "Merchant not found"}
        
        # Check if webhook URL is configured
        if not merchant.webhook_url:
            logger.info(f"No webhook URL configured for merchant {merchant_id}")
            return {"status": "skipped", "message": "No webhook URL configured"}
        
        # Generate HMAC-SHA256 signature
        if merchant.webhook_secret:
            signature = generate_webhook_signature(payload, merchant.webhook_secret)
        else:
            signature = None
        
        # Create or update webhook log
        webhook_log = db.query(WebhookLog).filter(
            WebhookLog.merchant_id == merchant_id,
            WebhookLog.event == event,
            WebhookLog.status == "pending"
        ).first()
        
        if not webhook_log:
            webhook_log = WebhookLog(
                merchant_id=merchant_id,
                event=event,
                payload=payload,
                status="pending",
                attempts=0
            )
            db.add(webhook_log)
            db.commit()
        
        webhook_log_id = webhook_log.id
        
        # Send HTTP POST request
        headers = {
            "Content-Type": "application/json"
        }
        if signature:
            headers["X-Webhook-Signature"] = signature
        
        try:
            response = requests.post(
                merchant.webhook_url,
                json=payload,
                headers=headers,
                timeout=5
            )
            
            # Log attempt
            webhook_log.attempts += 1
            webhook_log.last_attempt_at = datetime.utcnow()
            webhook_log.response_code = response.status_code
            webhook_log.response_body = response.text
            
            # Check if successful
            if 200 <= response.status_code < 300:
                webhook_log.status = "success"
                logger.info(f"Webhook delivered successfully for {event}")
                db.commit()
                return {"status": "success", "webhook_id": str(webhook_log_id)}
            else:
                # Failed delivery
                webhook_log.status = "pending"
                
                # Check if we should retry
                if webhook_log.attempts < 5:
                    webhook_log.next_retry_at = get_next_retry_time(webhook_log.attempts)
                    logger.info(f"Webhook failed, scheduling retry for {webhook_log.next_retry_at}")
                else:
                    webhook_log.status = "failed"
                    logger.error(f"Webhook failed after 5 attempts for {event}")
                
                db.commit()
                
                # Retry if not at max attempts
                if webhook_log.attempts < 5:
                    raise Exception(f"Webhook delivery failed with status {response.status_code}")
                else:
                    return {"status": "failed", "message": "Max retry attempts reached"}
        
        except requests.exceptions.Timeout:
            webhook_log.attempts += 1
            webhook_log.last_attempt_at = datetime.utcnow()
            webhook_log.response_body = "Request timeout"
            
            if webhook_log.attempts < 5:
                webhook_log.status = "pending"
                webhook_log.next_retry_at = get_next_retry_time(webhook_log.attempts)
                db.commit()
                raise Exception("Webhook request timeout")
            else:
                webhook_log.status = "failed"
                db.commit()
                return {"status": "failed", "message": "Max retry attempts reached"}
        
        except Exception as e:
            webhook_log.attempts += 1
            webhook_log.last_attempt_at = datetime.utcnow()
            webhook_log.response_body = str(e)
            
            if webhook_log.attempts < 5:
                webhook_log.status = "pending"
                webhook_log.next_retry_at = get_next_retry_time(webhook_log.attempts)
                db.commit()
                raise
            else:
                webhook_log.status = "failed"
                db.commit()
                return {"status": "failed", "message": "Max retry attempts reached"}
    
    except Exception as e:
        logger.error(f"Error delivering webhook: {str(e)}", exc_info=True)
        # Retry with exponential backoff
        raise self.retry(exc=e, countdown=min(2 ** self.request.retries, 3600))
    finally:
        db.close()

@shared_task(bind=True, max_retries=3)
def process_refund_job(self, refund_id: str):
    """Process refund asynchronously
    
    Job receives refund ID as input parameter
    Implementation steps:
    1. Fetch refund record
    2. Verify payment is refundable
    3. Simulate refund processing delay (3-5 seconds)
    4. Update refund status to 'processed'
    5. Enqueue webhook delivery job
    """
    db = SessionLocal()
    try:
        logger.info(f"Processing refund {refund_id}")
        
        # Fetch refund record
        refund = db.query(Refund).filter(Refund.id == refund_id).first()
        if not refund:
            logger.error(f"Refund {refund_id} not found")
            return {"status": "failed", "message": "Refund not found"}
        
        # Fetch payment
        payment = db.query(Payment).filter(Payment.id == refund.payment_id).first()
        if not payment:
            logger.error(f"Payment {refund.payment_id} not found")
            return {"status": "failed", "message": "Payment not found"}
        
        # Verify payment is refundable
        if payment.status != "success":
            logger.error(f"Payment {refund.payment_id} is not in refundable state")
            return {"status": "failed", "message": "Payment not refundable"}
        
        # Calculate total already refunded
        existing_refunds = db.query(Refund).filter(
            Refund.payment_id == refund.payment_id,
            Refund.id != refund_id,
            Refund.status.in_(["pending", "processed"])
        ).all()
        
        total_refunded = sum(r.amount for r in existing_refunds) + refund.amount
        
        if total_refunded > payment.amount:
            logger.error(f"Refund amount exceeds payment amount")
            return {"status": "failed", "message": "Refund amount exceeds payment amount"}
        
        # Simulate refund processing delay
        delay = random.uniform(3, 5)
        logger.info(f"Refund {refund_id}: Processing with delay {delay}s")
        time.sleep(delay)
        
        # Update refund status
        refund.status = "processed"
        refund.processed_at = datetime.utcnow()
        db.commit()
        
        logger.info(f"Refund {refund_id} processed")
        
        # Get merchant webhook config
        merchant = refund.merchant
        if merchant.webhook_url:
            # Enqueue webhook delivery job
            payload = {
                "event": "refund.processed",
                "timestamp": int(datetime.utcnow().timestamp()),
                "data": {
                    "refund": {
                        "id": refund.id,
                        "payment_id": refund.payment_id,
                        "amount": refund.amount,
                        "reason": refund.reason,
                        "status": refund.status,
                        "created_at": refund.created_at.isoformat() + "Z" if refund.created_at else None,
                        "processed_at": refund.processed_at.isoformat() + "Z" if refund.processed_at else None
                    }
                }
            }
            
            deliver_webhook_job.delay(
                str(merchant.id),
                "refund.processed",
                payload
            )
        
        return {"status": "completed", "refund_id": refund_id}
    
    except Exception as e:
        logger.error(f"Error processing refund {refund_id}: {str(e)}", exc_info=True)
        raise self.retry(exc=e, countdown=min(2 ** self.request.retries, 3600))
    finally:
        db.close()
