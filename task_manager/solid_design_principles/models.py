from __future__ import annotations
from enum import Enum
from sqlalchemy import Column, Integer, DateTime, func, text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.types import Enum as SAEnum

Base = declarative_base()


class TaskStatus(str, Enum):
    Created = "Created"
    Completed = "Completed"


class SOLIDDesignPrinciples(Base):
    __tablename__ = "solid_design_principles"

    id = Column(UUID(as_uuid=True), primary_key=True,
                server_default=text("uuid_generate_v4()"))
    difficulty = Column(Integer, nullable=False)
    work_volume = Column(Integer, nullable=False)
    status = Column(
        SAEnum(TaskStatus, name="task_status", create_type=False),
        nullable=False,              
    )
    created_at = Column(DateTime(timezone=True),
                        server_default=func.now(),
                        nullable=False)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    user_id = Column(UUID(as_uuid=True), nullable=False)