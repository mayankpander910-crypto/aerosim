from sqlalchemy import Column, Integer, String, Float, DateTime, Text, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
from app.database.connection import Base

def utcnow():
    return datetime.now(timezone.utc)

class Aircraft(Base):
    __tablename__ = "aircraft"
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(120), nullable=False, unique=True, index=True)
    category = Column(String(80), nullable=False, default="Custom")
    config = Column(Text, nullable=False)
    is_default = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=utcnow)
    updated_at = Column(DateTime, default=utcnow, onupdate=utcnow)

class FlightSession(Base):
    __tablename__ = "flight_sessions"
    id = Column(Integer, primary_key=True)
    aircraft_id = Column(Integer, ForeignKey("aircraft.id", ondelete="SET NULL"), nullable=True)
    aircraft_name = Column(String(120), nullable=False)
    started_at = Column(DateTime, default=utcnow)
    ended_at = Column(DateTime, nullable=True)
    duration = Column(Float, default=0.0)
    status = Column(String(30), default="running")

class Recording(Base):
    __tablename__ = "recordings"
    id = Column(Integer, primary_key=True)
    name = Column(String(160), nullable=False)
    aircraft_id = Column(Integer, ForeignKey("aircraft.id", ondelete="SET NULL"), nullable=True)
    aircraft_name = Column(String(120), nullable=False)
    created_at = Column(DateTime, default=utcnow)
    duration = Column(Float, default=0.0)
    sample_count = Column(Integer, default=0)
    sample_interval = Column(Float, default=0.1)
    file_path = Column(String(500), nullable=False)
    summary = Column(Text, default="{}")
    aircraft = relationship("Aircraft")

class Experiment(Base):
    __tablename__ = "experiments"
    id = Column(Integer, primary_key=True)
    name = Column(String(160), nullable=False)
    kind = Column(String(80), nullable=False)
    config = Column(Text, nullable=False)
    results = Column(Text, default="{}")
    created_at = Column(DateTime, default=utcnow)

class Setting(Base):
    __tablename__ = "settings"
    key = Column(String(80), primary_key=True)
    value = Column(Text, nullable=False)