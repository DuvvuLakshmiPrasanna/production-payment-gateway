from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from uuid import UUID

class PaymentCreate(BaseModel):
    order_id: str
    method: str  # upi, card
    vpa: Optional[str] = None
    card_last_four: Optional[str] = None

class PaymentResponse(BaseModel):
    id: str
    order_id: str
    amount: int
    currency: str
    method: str
    vpa: Optional[str]
    status: str
    created_at: datetime

    class Config:
        from_attributes = True

class CapturePaymentRequest(BaseModel):
    amount: int = Field(gt=0)

class RefundCreate(BaseModel):
    amount: int = Field(gt=0)
    reason: Optional[str] = None

class RefundResponse(BaseModel):
    id: str
    payment_id: str
    amount: int
    reason: Optional[str]
    status: str
    created_at: datetime
    processed_at: Optional[datetime] = None

    class Config:
        from_attributes = True

class WebhookLogResponse(BaseModel):
    id: UUID
    event: str
    status: str
    attempts: int
    created_at: datetime
    last_attempt_at: Optional[datetime] = None
    response_code: Optional[int] = None

    class Config:
        from_attributes = True

class WebhookLogsListResponse(BaseModel):
    data: List[WebhookLogResponse]
    total: int
    limit: int
    offset: int

class WebhookRetryResponse(BaseModel):
    id: UUID
    status: str
    message: str

class JobStatusResponse(BaseModel):
    pending: int
    processing: int
    completed: int
    failed: int
    worker_status: str

class HealthResponse(BaseModel):
    status: str
    database: str
    redis: str
    worker: str
    timestamp: datetime
