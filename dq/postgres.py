"""
PostgreSQL Database Connection and ORM Management

Provides connection pooling, database operations, and schema management
using SQLAlchemy and psycopg2 for PostgreSQL.
"""

import os
from typing import Optional, List, Dict, Any
from contextlib import contextmanager
from sqlalchemy import create_engine, text, MetaData, Table, Column, String, DateTime, Integer, Float, Boolean
from sqlalchemy.orm import sessionmaker, Session, declarative_base
from sqlalchemy.pool import QueuePool
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

Base = declarative_base()


class ValidationRun(Base):
    """Validation run record"""
    __tablename__ = 'validation_runs'

    id = Column(Integer, primary_key=True, autoincrement=True)
    filename = Column(String(255), nullable=False, index=True)
    upload_time = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    rows_checked = Column(Integer, nullable=False)
    rows_failed = Column(Integer, nullable=False)
    status = Column(String(50), nullable=False, index=True)
    dataset = Column(String(50))
    
    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'upload_time': self.upload_time.isoformat() if self.upload_time else None,
            'rows_checked': self.rows_checked,
            'rows_failed': self.rows_failed,
            'status': self.status,
            'dataset': self.dataset,
        }


class PostgresDatabase:
    """PostgreSQL database connection manager with connection pooling"""

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        
        self.engine = None
        self.Session = None
        self._initialize()
        self.__class__._initialized = True

    def _initialize(self):
        """Initialize database connection"""
        # PostgreSQL connection string
        db_host = os.getenv('DB_HOST', 'localhost')
        db_port = os.getenv('DB_PORT', '5432')
        db_name = os.getenv('DB_NAME', 'dq_validator')
        db_user = os.getenv('DB_USER', 'postgres')
        db_password = os.getenv('DB_PASSWORD', '')

        # Build connection string
        if db_password:
            connection_string = f"postgresql+psycopg2://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
        else:
            connection_string = f"postgresql+psycopg2://{db_user}@{db_host}:{db_port}/{db_name}"

        try:
            # Create engine with connection pooling
            self.engine = create_engine(
                connection_string,
                poolclass=QueuePool,
                pool_size=10,  # Connections in pool
                max_overflow=20,  # Additional connections allowed
                pool_recycle=3600,  # Recycle connections after 1 hour
                pool_pre_ping=True,  # Test connections before using
                echo=os.getenv('DB_ECHO', 'False').lower() == 'true',
            )

            # Create session factory
            self.Session = sessionmaker(bind=self.engine)

            # Test connection
            with self.engine.connect() as conn:
                conn.execute(text("SELECT 1"))
                logger.info(f"[OK] PostgreSQL connected: {db_host}:{db_port}/{db_name}")

            # Create tables
            self._create_tables()

        except Exception as e:
            logger.error(f"[ERROR] Failed to connect to PostgreSQL: {e}")
            raise

    def _create_tables(self):
        """Create database tables"""
        try:
            Base.metadata.create_all(self.engine)
            logger.info("[OK] Database tables created/verified")
        except Exception as e:
            logger.error(f"[ERROR] Failed to create tables: {e}")
            raise

    @contextmanager
    def get_session(self):
        """Get database session with automatic cleanup"""
        session = self.Session()
        try:
            yield session
            session.commit()
        except Exception as e:
            session.rollback()
            logger.error(f"[ERROR] Session error: {e}")
            raise
        finally:
            session.close()

    def insert_validation_run(
        self,
        filename: str,
        rows_checked: int,
        rows_failed: int,
        status: str,
        dataset: Optional[str] = None,
    ) -> int:
        """Insert validation run record"""
        with self.get_session() as session:
            run = ValidationRun(
                filename=filename,
                rows_checked=rows_checked,
                rows_failed=rows_failed,
                status=status,
                dataset=dataset,
            )
            session.add(run)
            session.flush()
            return run.id

    def get_validation_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Get validation history"""
        with self.get_session() as session:
            runs = session.query(ValidationRun).order_by(
                ValidationRun.upload_time.desc()
            ).limit(limit).all()
            return [run.to_dict() for run in runs]

    def get_validation_stats(self) -> Dict[str, Any]:
        """Get validation statistics"""
        with self.get_session() as session:
            total_runs = session.query(ValidationRun).count()
            passed_runs = session.query(ValidationRun).filter(
                ValidationRun.status == 'PASS'
            ).count()
            failed_runs = session.query(ValidationRun).filter(
                ValidationRun.status == 'FAIL'
            ).count()
            warning_runs = session.query(ValidationRun).filter(
                ValidationRun.status == 'WARN'
            ).count()

            total_rows = session.query(ValidationRun).with_entities(
                session.query(ValidationRun.rows_checked).scalar()
            ).count() if total_runs > 0 else 0

            return {
                'total_runs': total_runs,
                'passed': passed_runs,
                'warned': warning_runs,
                'failed': failed_runs,
                'pass_rate': (passed_runs / total_runs * 100) if total_runs > 0 else 0,
            }

    def close(self):
        """Close database connections"""
        if self.engine:
            self.engine.dispose()
            logger.info("[OK] Database connections closed")


# Singleton instance
_db = None


def get_database() -> PostgresDatabase:
    """Get or create database instance"""
    global _db
    if _db is None:
        _db = PostgresDatabase()
    return _db


def init_database():
    """Initialize database (call once at startup)"""
    return get_database()
