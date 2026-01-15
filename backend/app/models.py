from sqlalchemy import Column, String, Integer, Float, DateTime, Boolean, Text, Enum, ForeignKey, JSON, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID
from datetime import datetime
import enum
import uuid
from app.database import Base

class PaymentStatus(str, enum.Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"

class RefundStatus(str, enum.Enum):
    PENDING = "pending"
    PROCESSED = "processed"

class WebhookEventStatus(str, enum.Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"

class Merchant(Base):
    __tablename__ = "merchants"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    api_key = Column(String(64), unique=True, nullable=False, index=True)
    api_secret = Column(String(64), nullable=False)
    webhook_url = Column(String(255), nullable=True)
    webhook_secret = Column(String(64), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    payments = relationship("Payment", back_populates="merchant")
    refunds = relationship("Refund", back_populates="merchant")
    webhook_logs = relationship("WebhookLog", back_populates="merchant")

class Order(Base):
    __tablename__ = "orders"
    
    id = Column(String(64), primary_key=True)
    merchant_id = Column(UUID(as_uuid=True), ForeignKey("merchants.id"), nullable=False, index=True)
    amount = Column(Integer, nullable=False)  # in smallest currency unit
    currency = Column(String(3), default="INR")
    receipt = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Payment(Base):
    __tablename__ = "payments"
    
    id = Column(String(64), primary_key=True)
    order_id = Column(String(64), ForeignKey("orders.id"), nullable=False, index=True)
    merchant_id = Column(UUID(as_uuid=True), ForeignKey("merchants.id"), nullable=False, index=True)
    amount = Column(Integer, nullable=False)  # in smallest currency unit
    currency = Column(String(3), default="INR")
    method = Column(String(20), nullable=False)
    vpa = Column(String(255), nullable=True)
    card_last_four = Column(String(4), nullable=True)
    status = Column(String(20), default="pending", index=True)  # pending, success, failed
    error_code = Column(String(50), nullable=True)
    error_description = Column(String(255), nullable=True)
    captured = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    merchant = relationship("Merchant", back_populates="payments")
    refunds = relationship("Refund", back_populates="payment")
    webhook_logs = relationship("WebhookLog", back_populates="payment")

class Refund(Base):
    __tablename__ = "refunds"
    
    id = Column(String(64), primary_key=True)
    payment_id = Column(String(64), ForeignKey("payments.id"), nullable=False, index=True)
    merchant_id = Column(UUID(as_uuid=True), ForeignKey("merchants.id"), nullable=False, index=True)
    amount = Column(Integer, nullable=False)  # in smallest currency unit
    reason = Column(Text, nullable=True)
    status = Column(String(20), default="pending")  # pending, processed
    created_at = Column(DateTime, default=datetime.utcnow)
    processed_at = Column(DateTime, nullable=True)
    
    payment = relationship("Payment", back_populates="refunds")
    merchant = relationship("Merchant", back_populates="refunds")

class WebhookLog(Base):
    __tablename__ = "webhook_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    merchant_id = Column(UUID(as_uuid=True), ForeignKey("merchants.id"), nullable=False, index=True)
    payment_id = Column(String(64), ForeignKey("payments.id"), nullable=True)
    event = Column(String(50), nullable=False)
    payload = Column(JSON, nullable=False)
    status = Column(String(20), default="pending", index=True)  # pending, success, failed
    attempts = Column(Integer, default=0)
    last_attempt_at = Column(DateTime, nullable=True)
    next_retry_at = Column(DateTime, nullable=True, index=True)
    response_code = Column(Integer, nullable=True)
    response_body = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    merchant = relationship("Merchant", back_populates="webhook_logs")
    payment = relationship("Payment", back_populates="webhook_logs")
    
    __table_args__ = (
        Index('idx_webhook_logs_status_retry', 'status', 'next_retry_at'),
        Index('idx_webhook_logs_merchant', 'merchant_id'),
    )

class IdempotencyKey(Base):
    __tablename__ = "idempotency_keys"
    
    key = Column(String(255), primary_key=True)
    merchant_id = Column(UUID(as_uuid=True), nullable=False)
    response = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, nullable=False)
