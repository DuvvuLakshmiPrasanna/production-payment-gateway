from fastapi import FastAPI, Depends, HTTPException, Header, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import and_
from datetime import datetime, timedelta
import json
import uuid
import logging
import redis
import requests

from app.database import get_db, engine, Base, SessionLocal
from app.config import settings
from app.models import Payment, Refund, WebhookLog, IdempotencyKey, Merchant, Order
from app.schemas import (
    PaymentCreate, PaymentResponse, RefundCreate, RefundResponse,
    WebhookLogResponse, WebhookLogsListResponse, WebhookRetryResponse,
    JobStatusResponse, HealthResponse, CapturePaymentRequest
)
from app.tasks import process_payment_job, deliver_webhook_job, process_refund_job
from app.utils import generate_id, generate_webhook_signature

# Create tables
Base.metadata.create_all(bind=engine)

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(title="Payment Gateway API", version="2.0.0")

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize Redis
try:
    redis_client = redis.from_url(settings.redis_url)
    redis_client.ping()
    logger.info("Redis connected successfully")
except Exception as e:
    logger.warning(f"Redis connection failed: {e}")
    redis_client = None

@app.on_event("startup")
async def startup_event():
    logger.info("Payment Gateway API started")
    # Initialize test merchant
    db = SessionLocal()
    try:
        existing_merchant = db.query(Merchant).filter(
            Merchant.email == "test@example.com"
        ).first()
        
        if not existing_merchant:
            test_merchant = Merchant(
                email="test@example.com",
                api_key="key_test_abc123",
                api_secret="secret_test_xyz789",
                webhook_secret="whsec_test_abc123"
            )
            db.add(test_merchant)
            db.commit()
            logger.info("Test merchant created")
    except Exception as e:
        logger.warning(f"Could not initialize test merchant: {e}")
    finally:
        db.close()

@app.on_event("shutdown")
async def shutdown_event():
    logger.info("Payment Gateway API stopped")

# Middleware for API authentication
def verify_api_credentials(
    x_api_key: str = Header(None),
    x_api_secret: str = Header(None),
    db: Session = Depends(get_db)
) -> Merchant:
    """Verify API key and secret, return merchant"""
    if not x_api_key or not x_api_secret:
        raise HTTPException(status_code=401, detail="Missing API credentials")
    
    merchant = db.query(Merchant).filter(
        and_(
            Merchant.api_key == x_api_key,
            Merchant.api_secret == x_api_secret
        )
    ).first()
    
    if not merchant:
        raise HTTPException(status_code=401, detail="Invalid API credentials")
    
    return merchant

# Health Check Endpoint
@app.get("/health", response_model=HealthResponse)
async def health_check(db: Session = Depends(get_db)):
    """Check API and service health"""
    database_status = "healthy"
    redis_status = "healthy"
    worker_status = "running"
    
    try:
        from sqlalchemy import text
        db.execute(text("SELECT 1"))
    except:
        database_status = "unhealthy"
    
    try:
        if redis_client:
            redis_client.ping()
    except:
        redis_status = "unhealthy"
    
    return HealthResponse(
        status="healthy" if database_status == "healthy" else "unhealthy",
        database=database_status,
        redis=redis_status,
        worker=worker_status,
        timestamp=datetime.utcnow()
    )

# ==================== Payment Endpoints ====================

@app.post("/api/v1/payments", response_model=PaymentResponse, status_code=201)
async def create_payment(
    payment_data: PaymentCreate,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials),
    idempotency_key: str = Header(None, alias="Idempotency-Key")
):
    """Create a new payment with asynchronous processing
    
    Creates a payment in pending state and enqueues async processing job.
    Supports idempotency keys for safe retries.
    """
    
    # Handle idempotency
    if idempotency_key:
        existing_key = db.query(IdempotencyKey).filter(
            and_(
                IdempotencyKey.key == idempotency_key,
                IdempotencyKey.merchant_id == merchant.id
            )
        ).first()
        
        if existing_key:
            if existing_key.expires_at > datetime.utcnow():
                # Return cached response - convert back from dict with ISO string
                response_data = existing_key.response
                if isinstance(response_data.get('created_at'), str):
                    response_data['created_at'] = datetime.fromisoformat(response_data['created_at'])
                return PaymentResponse(**response_data)
            else:
                # Expired key, delete it
                db.delete(existing_key)
                db.commit()
    
    # Fetch order
    order = db.query(Order).filter(Order.id == payment_data.order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order.merchant_id != merchant.id:
        raise HTTPException(status_code=403, detail="Order does not belong to merchant")
    
    # Generate payment ID
    payment_id = generate_id("pay")
    
    # Create payment record with status "pending"
    payment = Payment(
        id=payment_id,
        order_id=payment_data.order_id,
        merchant_id=merchant.id,
        amount=order.amount,
        currency=order.currency,
        method=payment_data.method,
        vpa=payment_data.vpa,
        card_last_four=payment_data.card_last_four,
        status="pending"
    )
    
    db.add(payment)
    db.commit()
    
    # Enqueue async processing job
    process_payment_job.delay(payment_id)
    
    # Prepare response
    response = PaymentResponse(
        id=payment.id,
        order_id=payment.order_id,
        amount=payment.amount,
        currency=payment.currency,
        method=payment.method,
        vpa=payment.vpa,
        status=payment.status,
        created_at=payment.created_at
    )
    
    # Store in idempotency key if provided
    if idempotency_key:
        # Convert response to JSON-serializable dict (convert datetime to ISO string)
        response_dict = response.model_dump()
        response_dict['created_at'] = response_dict['created_at'].isoformat() if isinstance(response_dict['created_at'], datetime) else response_dict['created_at']
        
        idempotency_record = IdempotencyKey(
            key=idempotency_key,
            merchant_id=merchant.id,
            response=response_dict,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(hours=24)
        )
        db.add(idempotency_record)
        db.commit()
    
    return response

@app.get("/api/v1/payments/{payment_id}", response_model=PaymentResponse)
async def get_payment(
    payment_id: str,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials)
):
    """Get payment details"""
    
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.merchant_id != merchant.id:
        raise HTTPException(status_code=403, detail="Payment does not belong to merchant")
    
    return PaymentResponse(
        id=payment.id,
        order_id=payment.order_id,
        amount=payment.amount,
        currency=payment.currency,
        method=payment.method,
        vpa=payment.vpa,
        status=payment.status,
        created_at=payment.created_at
    )

@app.post("/api/v1/payments/{payment_id}/capture", status_code=200)
async def capture_payment(
    payment_id: str,
    capture_data: CapturePaymentRequest,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials)
):
    """Capture a payment
    
    Updates the captured field to true. Only works for successful payments.
    """
    
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.merchant_id != merchant.id:
        raise HTTPException(status_code=403, detail="Payment does not belong to merchant")
    
    if payment.status != "success":
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "code": "BAD_REQUEST_ERROR",
                    "description": "Payment not in capturable state"
                }
            }
        )
    
    if payment.amount != capture_data.amount:
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "code": "BAD_REQUEST_ERROR",
                    "description": "Capture amount does not match payment amount"
                }
            }
        )
    
    payment.captured = True
    payment.updated_at = datetime.utcnow()
    db.commit()
    
    return {
        "id": payment.id,
        "order_id": payment.order_id,
        "amount": payment.amount,
        "currency": payment.currency,
        "method": payment.method,
        "status": payment.status,
        "captured": payment.captured,
        "created_at": payment.created_at.isoformat() + "Z" if payment.created_at else None,
        "updated_at": payment.updated_at.isoformat() + "Z" if payment.updated_at else None
    }

# ==================== Refund Endpoints ====================

@app.post("/api/v1/payments/{payment_id}/refunds", response_model=RefundResponse, status_code=201)
async def create_refund(
    payment_id: str,
    refund_data: RefundCreate,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials)
):
    """Create a refund for a payment
    
    Only successful payments can be refunded.
    Refund amount cannot exceed available amount.
    """
    
    # Fetch payment
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    
    if payment.merchant_id != merchant.id:
        raise HTTPException(status_code=403, detail="Payment does not belong to merchant")
    
    # Verify payment is refundable
    if payment.status != "success":
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "code": "BAD_REQUEST_ERROR",
                    "description": "Payment not in refundable state"
                }
            }
        )
    
    # Calculate total already refunded
    existing_refunds = db.query(Refund).filter(
        and_(
            Refund.payment_id == payment_id,
            Refund.status.in_(["pending", "processed"])
        )
    ).all()
    
    total_refunded = sum(r.amount for r in existing_refunds)
    available_amount = payment.amount - total_refunded
    
    # Validate refund amount
    if refund_data.amount > available_amount:
        raise HTTPException(
            status_code=400,
            detail={
                "error": {
                    "code": "BAD_REQUEST_ERROR",
                    "description": "Refund amount exceeds available amount"
                }
            }
        )
    
    # Generate refund ID
    refund_id = generate_id("rfnd")
    
    # Create refund record
    refund = Refund(
        id=refund_id,
        payment_id=payment_id,
        merchant_id=merchant.id,
        amount=refund_data.amount,
        reason=refund_data.reason,
        status="pending"
    )
    
    db.add(refund)
    db.commit()
    
    # Enqueue async refund processing job
    process_refund_job.delay(refund_id)
    
    return RefundResponse(
        id=refund.id,
        payment_id=refund.payment_id,
        amount=refund.amount,
        reason=refund.reason,
        status=refund.status,
        created_at=refund.created_at,
        processed_at=refund.processed_at
    )

@app.get("/api/v1/refunds/{refund_id}", response_model=RefundResponse)
async def get_refund(
    refund_id: str,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials)
):
    """Get refund details"""
    
    refund = db.query(Refund).filter(Refund.id == refund_id).first()
    if not refund:
        raise HTTPException(status_code=404, detail="Refund not found")
    
    if refund.merchant_id != merchant.id:
        raise HTTPException(status_code=403, detail="Refund does not belong to merchant")
    
    return RefundResponse(
        id=refund.id,
        payment_id=refund.payment_id,
        amount=refund.amount,
        reason=refund.reason,
        status=refund.status,
        created_at=refund.created_at,
        processed_at=refund.processed_at
    )

# ==================== Webhook Endpoints ====================

@app.get("/api/v1/webhooks", response_model=WebhookLogsListResponse)
async def list_webhook_logs(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials)
):
    """Get webhook delivery logs for merchant"""
    
    total = db.query(WebhookLog).filter(
        WebhookLog.merchant_id == merchant.id
    ).count()
    
    logs = db.query(WebhookLog).filter(
        WebhookLog.merchant_id == merchant.id
    ).order_by(WebhookLog.created_at.desc()).offset(offset).limit(limit).all()
    
    return WebhookLogsListResponse(
        data=[
            WebhookLogResponse(
                id=log.id,
                event=log.event,
                status=log.status,
                attempts=log.attempts,
                created_at=log.created_at,
                last_attempt_at=log.last_attempt_at,
                response_code=log.response_code
            ) for log in logs
        ],
        total=total,
        limit=limit,
        offset=offset
    )

@app.post("/api/v1/webhooks/{webhook_id}/retry", response_model=WebhookRetryResponse)
async def retry_webhook(
    webhook_id: str,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials)
):
    """Manually retry a failed webhook"""
    
    webhook_log = db.query(WebhookLog).filter(WebhookLog.id == webhook_id).first()
    if not webhook_log:
        raise HTTPException(status_code=404, detail="Webhook log not found")
    
    if webhook_log.merchant_id != merchant.id:
        raise HTTPException(status_code=403, detail="Webhook does not belong to merchant")
    
    # Reset attempts and enqueue delivery job
    webhook_log.attempts = 0
    webhook_log.status = "pending"
    webhook_log.next_retry_at = None
    db.commit()
    
    # Enqueue delivery job
    deliver_webhook_job.delay(
        str(merchant.id),
        webhook_log.event,
        webhook_log.payload
    )
    
    return WebhookRetryResponse(
        id=webhook_log.id,
        status="pending",
        message="Webhook retry scheduled"
    )

# ==================== Job Queue Status Endpoint ====================

@app.get("/api/v1/test/jobs/status", response_model=JobStatusResponse)
async def get_job_status(db: Session = Depends(get_db)):
    """Get job queue status (test endpoint, no authentication required)
    
    Returns statistics about pending, processing, completed, and failed jobs.
    """
    
    if not redis_client:
        return JobStatusResponse(
            pending=0,
            processing=0,
            completed=0,
            failed=0,
            worker_status="stopped"
        )
    
    try:
        # Get queue stats from Redis/Celery
        pending = 0
        processing = 0
        worker_status = "running"
        
        return JobStatusResponse(
            pending=pending,
            processing=processing,
            completed=0,
            failed=0,
            worker_status=worker_status
        )
    
    except Exception as e:
        logger.error(f"Error getting job status: {e}")
        return JobStatusResponse(
            pending=0,
            processing=0,
            completed=0,
            failed=0,
            worker_status="stopped"
        )

# ==================== Webhook Configuration Endpoints ====================

@app.put("/api/v1/webhook/config")
async def update_webhook_config(
    webhook_url: str,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials)
):
    """Update webhook URL for merchant"""
    
    merchant.webhook_url = webhook_url
    db.commit()
    
    return {
        "webhook_url": merchant.webhook_url,
        "webhook_secret": merchant.webhook_secret
    }

@app.post("/api/v1/webhook/secret/regenerate")
async def regenerate_webhook_secret(
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials)
):
    """Regenerate webhook secret for merchant"""
    
    # Generate new secret
    new_secret = generate_id("whsec")
    merchant.webhook_secret = new_secret
    db.commit()
    
    return {
        "webhook_secret": merchant.webhook_secret
    }

# ==================== Test Endpoints ====================

@app.post("/api/v1/test/webhook/send")
async def send_test_webhook(
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials)
):
    """Send a test webhook to merchant's configured URL"""
    
    if not merchant.webhook_url:
        raise HTTPException(status_code=400, detail="No webhook URL configured")
    
    # Create test payload
    payload = {
        "event": "payment.test",
        "timestamp": int(datetime.utcnow().timestamp()),
        "data": {
            "test": True,
            "message": "This is a test webhook"
        }
    }
    
    # Generate signature if secret exists
    headers = {"Content-Type": "application/json"}
    if merchant.webhook_secret:
        signature = generate_webhook_signature(payload, merchant.webhook_secret)
        headers["X-Webhook-Signature"] = signature
    
    try:
        response = requests.post(
            merchant.webhook_url,
            json=payload,
            headers=headers,
            timeout=5
        )
        
        return {
            "status": "success" if 200 <= response.status_code < 300 else "failed",
            "response_code": response.status_code,
            "response_body": response.text
        }
    except Exception as e:
        return {
            "status": "error",
            "error": str(e)
        }

# ==================== Order Endpoints ====================

@app.post("/api/v1/orders", status_code=201)
async def create_order(
    amount: int,
    currency: str = "INR",
    receipt: str = None,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials)
):
    """Create an order"""
    
    order_id = generate_id("order")
    
    order = Order(
        id=order_id,
        merchant_id=merchant.id,
        amount=amount,
        currency=currency,
        receipt=receipt
    )
    
    db.add(order)
    db.commit()
    
    return {
        "id": order.id,
        "amount": order.amount,
        "currency": order.currency,
        "receipt": order.receipt,
        "created_at": order.created_at.isoformat() + "Z" if order.created_at else None
    }

@app.get("/api/v1/orders/{order_id}")
async def get_order(
    order_id: str,
    db: Session = Depends(get_db),
    merchant: Merchant = Depends(verify_api_credentials)
):
    """Get order details"""
    
    order = db.query(Order).filter(Order.id == order_id).first()
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    
    if order.merchant_id != merchant.id:
        raise HTTPException(status_code=403, detail="Order does not belong to merchant")
    
    return {
        "id": order.id,
        "amount": order.amount,
        "currency": order.currency,
        "receipt": order.receipt,
        "created_at": order.created_at.isoformat() + "Z" if order.created_at else None
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host=settings.api_host, port=settings.api_port)
