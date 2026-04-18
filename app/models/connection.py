from sqlalchemy import Column, String, DateTime, ForeignKey, func, Boolean
from sqlalchemy.dialects.postgresql import UUID
import uuid
from app.db.session import Base


class DatabaseConnection(Base):
    """Stores user-provided database connections. Connection string is AES-encrypted at rest."""
    __tablename__ = "database_connections"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    name = Column(String(100), nullable=False)               # friendly name e.g. "Production DB"
    db_type = Column(String(20), nullable=False, default="postgresql")  # postgresql | mysql
    encrypted_url = Column(String(1000), nullable=False)     # AES-256 encrypted connection string
    schema_name = Column(String(100), nullable=False, default="public")
    is_active = Column(Boolean, default=True)
    last_tested_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
