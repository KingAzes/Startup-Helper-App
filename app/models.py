from datetime import datetime, timezone
from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship
from app.database import Base


def utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    full_name = Column(String(120), nullable=False)
    email = Column(String(160), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(20), nullable=False, default="user")  # 'user' or 'admin'
    company_name = Column(String(140), nullable=True, default="")
    bio = Column(Text, nullable=True, default="")
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    predictions = relationship(
        "Prediction", back_populates="user", cascade="all, delete-orphan"
    )
    reset_requests = relationship(
        "PasswordResetRequest",
        foreign_keys="PasswordResetRequest.user_id",
        back_populates="user",
        cascade="all, delete-orphan",
    )


class Prediction(Base):
    __tablename__ = "predictions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    startup_name = Column(String(140), nullable=False, default="Untitled Venture")
    rd_spend = Column(Float, nullable=False)
    administration = Column(Float, nullable=False)
    marketing_spend = Column(Float, nullable=False)
    state = Column(String(40), nullable=False)
    predicted_profit = Column(Float, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="predictions")


class PasswordResetRequest(Base):
    __tablename__ = "password_reset_requests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String(160), nullable=False, index=True)
    reason = Column(Text, nullable=False, default="Forgot account password")
    status = Column(String(20), nullable=False, default="pending")  # pending, approved, rejected
    generated_temp_password = Column(String(80), nullable=True)
    reviewed_by = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    admin_note = Column(Text, nullable=True, default="")
    email_sent = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow, nullable=False)
    reviewed_at = Column(DateTime, nullable=True)

    user = relationship("User", foreign_keys=[user_id], back_populates="reset_requests")
    reviewer = relationship("User", foreign_keys=[reviewed_by])


class EmailLog(Base):
    __tablename__ = "email_logs"

    id = Column(Integer, primary_key=True, index=True)
    recipient_email = Column(String(160), nullable=False, index=True)
    subject = Column(String(220), nullable=False)
    body = Column(Text, nullable=False)
    delivery_mode = Column(String(30), nullable=False, default="local_outbox")  # smtp or local_outbox
    status = Column(String(30), nullable=False, default="sent")
    created_at = Column(DateTime, default=utcnow, nullable=False)
