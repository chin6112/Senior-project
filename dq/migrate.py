"""
Database migration utilities for migrating from SQLite to PostgreSQL
"""

import sqlite3
import logging
from typing import List, Dict, Any
from datetime import datetime

logger = logging.getLogger(__name__)


def export_sqlite_data(sqlite_path: str) -> Dict[str, List[Dict[str, Any]]]:
    """Export data from SQLite database"""
    logger.info(f"Exporting data from SQLite: {sqlite_path}")
    
    conn = sqlite3.connect(sqlite_path)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    data = {}
    
    # Export validation_runs table
    try:
        cursor.execute("SELECT * FROM history")
        rows = cursor.fetchall()
        data['validation_runs'] = [dict(row) for row in rows]
        logger.info(f"[OK] Exported {len(data['validation_runs'])} validation records")
    except sqlite3.OperationalError:
        logger.warning("No validation history table found")
        data['validation_runs'] = []
    
    conn.close()
    return data


def import_to_postgres(db, data: Dict[str, List[Dict[str, Any]]]):
    """Import exported data to PostgreSQL"""
    logger.info("Importing data to PostgreSQL")
    
    with db.get_session() as session:
        # Import validation runs
        for run_data in data['validation_runs']:
            from dq.postgres import ValidationRun
            
            run = ValidationRun(
                filename=run_data.get('filename', 'unknown'),
                rows_checked=run_data.get('rows_checked', 0),
                rows_failed=run_data.get('rows_failed', 0),
                status=run_data.get('status', 'UNKNOWN'),
                dataset=run_data.get('dataset'),
            )
            
            if 'upload_time' in run_data and run_data['upload_time']:
                try:
                    run.upload_time = datetime.fromisoformat(run_data['upload_time'])
                except (ValueError, TypeError):
                    run.upload_time = datetime.utcnow()
            
            session.add(run)
        
        logger.info(f"[OK] Imported {len(data['validation_runs'])} records")


def migrate_sqlite_to_postgres(sqlite_path: str, postgres_db):
    """Complete migration from SQLite to PostgreSQL"""
    logger.info("Starting SQLite to PostgreSQL migration...")
    
    # Step 1: Export SQLite data
    data = export_sqlite_data(sqlite_path)
    
    # Step 2: Import to PostgreSQL
    import_to_postgres(postgres_db, data)
    
    logger.info("[OK] Migration complete!")
    return data
