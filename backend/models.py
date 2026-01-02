"""
SQLAlchemy models for the UPI fraud detection system
"""

from sqlalchemy import Column, Integer, String, Float, DateTime, Boolean, Text, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.sql import func
from datetime import datetime

Base = declarative_base()

class TransactionRaw(Base):
    """
    Model for raw incoming webhook data
    """
    __tablename__ = 'transactions_raw'
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, unique=True, index=True)
    amount = Column(Float)
    merchant_id = Column(String, index=True)
    device_id = Column(String, index=True)
    payment_method = Column(String)
    customer_hash = Column(String)
    timestamp = Column(DateTime, default=func.now())
    status = Column(String)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

class TransactionScored(Base):
    """
    Model for transactions with fraud predictions
    """
    __tablename__ = 'transactions_scored'
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, unique=True, index=True)
    amount = Column(Float)
    merchant_id = Column(String, index=True)
    device_id = Column(String, index=True)
    behavior_score = Column(Float)
    time = Column(DateTime)
    fraud_probability = Column(Float)
    prediction = Column(String)  # 'Fraud' or 'Legit'
    model_version = Column(String)
    features_ranked = Column(Text)  # JSON string of feature rankings
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

class Feedback(Base):
    """
    Model for user feedback on predictions
    """
    __tablename__ = 'feedback'
    
    id = Column(Integer, primary_key=True, index=True)
    transaction_id = Column(String, index=True)
    true_label = Column(String)  # 'Fraud' or 'Legit'
    user_id = Column(String, nullable=True)  # Optional user identifier
    feedback_timestamp = Column(DateTime, default=func.now())
    created_at = Column(DateTime, default=func.now())

class User(Base):
    """
    Model for stored users
    """
    __tablename__ = 'users'
    
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    password_hash = Column(String)
    full_name = Column(String)
    created_at = Column(DateTime, default=func.now())
    is_active = Column(Boolean, default=True)

class ModelMetadata(Base):
    """
    Model for storing model metadata
    """
    __tablename__ = 'models_metadata'
    
    id = Column(Integer, primary_key=True, index=True)
    model_version = Column(String, unique=True, index=True)
    accuracy = Column(Float)
    precision = Column(Float, nullable=True)
    recall = Column(Float, nullable=True)
    f1_score = Column(Float, nullable=True)
    training_date = Column(DateTime, default=func.now())
    training_data_size = Column(Integer)
    features_used = Column(Text)  # JSON string of features
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

# Helper function to create tables
def create_tables(engine):
    """
    Create all tables in the database
    
    Args:
        engine: SQLAlchemy engine instance
    """
    Base.metadata.create_all(bind=engine)

# Helper function to get database session
from sqlalchemy.orm import sessionmaker

def get_db_session(engine):
    """
    Get a database session
    
    Args:
        engine: SQLAlchemy engine instance
        
    Returns:
        Session: Database session
    """
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal()