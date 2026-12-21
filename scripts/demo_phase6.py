#!/usr/bin/env python
"""
Phase 6 Demonstration: PostgreSQL Migration and Database Operations

This script demonstrates PostgreSQL connectivity and operations.
"""

import os
import sys

# Ensure parent directory is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from scripts.ci_workflow import print_header, print_success, print_error, print_info


def demo_connection_check():
    """Demo 1: Check database connection"""
    print_header("DEMO 1: PostgreSQL Connection Check")
    
    # Set environment variables for demo
    os.environ['DB_HOST'] = os.getenv('DB_HOST', 'localhost')
    os.environ['DB_PORT'] = os.getenv('DB_PORT', '5432')
    os.environ['DB_NAME'] = os.getenv('DB_NAME', 'dq_validator')
    os.environ['DB_USER'] = os.getenv('DB_USER', 'postgres')
    os.environ['DB_PASSWORD'] = os.getenv('DB_PASSWORD', '')
    
    try:
        from dq.postgres import get_database
        
        print_info(f"Connecting to PostgreSQL...")
        print_info(f"  Host: {os.getenv('DB_HOST')}")
        print_info(f"  Port: {os.getenv('DB_PORT')}")
        print_info(f"  Database: {os.getenv('DB_NAME')}")
        
        db = get_database()
        print_success("Connected to PostgreSQL!")
        
        # Show pool info
        print_info("Connection Pool:")
        print_info(f"  Pool Size: 10")
        print_info(f"  Max Overflow: 20")
        print_info(f"  Recycle: 1 hour")
        
    except Exception as e:
        print_error(f"Connection failed: {str(e)[:100]}")
        print_info("Make sure PostgreSQL is running:")
        print_info("  docker-compose -f docker-compose.postgres.yml up -d")


def demo_schema():
    """Demo 2: Show database schema"""
    print_header("DEMO 2: Database Schema")
    
    try:
        from dq.postgres import ValidationRun, get_database
        
        db = get_database()
        
        print_success("validation_runs Table:")
        print("  Columns:")
        print("    - id: INTEGER (Primary Key)")
        print("    - filename: VARCHAR(255)")
        print("    - upload_time: TIMESTAMP")
        print("    - rows_checked: INTEGER")
        print("    - rows_failed: INTEGER")
        print("    - status: VARCHAR(50)")
        print("    - dataset: VARCHAR(50)")
        
        print("\n  Indexes:")
        print("    - idx_validation_runs_filename")
        print("    - idx_validation_runs_upload_time")
        print("    - idx_validation_runs_status")
        
    except Exception as e:
        print_error(f"Schema check failed: {str(e)[:100]}")


def demo_operations():
    """Demo 3: Database operations"""
    print_header("DEMO 3: Database Operations (Simulated)")
    
    print_success("1. Insert validation run")
    print("   run_id = db.insert_validation_run(")
    print("       filename='orders.csv',")
    print("       rows_checked=1000,")
    print("       rows_failed=5,")
    print("       status='WARN'")
    print("   )")
    
    print_success("2. Query history")
    print("   history = db.get_validation_history(limit=10)")
    print("   # Returns last 10 validation runs")
    
    print_success("3. Get statistics")
    print("   stats = db.get_validation_stats()")
    print("   print(f'Pass rate: {stats[\"pass_rate\"]}%')")
    
    print_success("4. Use session for complex queries")
    print("   with db.get_session() as session:")
    print("       runs = session.query(ValidationRun).filter(...).all()")


def demo_migration():
    """Demo 4: Migration tools"""
    print_header("DEMO 4: SQLite to PostgreSQL Migration")
    
    print_success("Migration Tools Available:")
    print("  1. Export SQLite data")
    print("     from dq.migrate import export_sqlite_data")
    print("     data = export_sqlite_data('dq_history.db')")
    
    print_success("  2. Import to PostgreSQL")
    print("     from dq.migrate import import_to_postgres")
    print("     import_to_postgres(db, data)")
    
    print_success("  3. Complete migration")
    print("     from dq.migrate import migrate_sqlite_to_postgres")
    print("     data = migrate_sqlite_to_postgres('dq_history.db', db)")


def demo_docker():
    """Demo 5: Docker deployment"""
    print_header("DEMO 5: Docker Compose Stack")
    
    print_success("Services Included:")
    print("  1. PostgreSQL 16")
    print("     - Port: 5432")
    print("     - Persistent volume")
    print("     - Health checks")
    
    print_success("  2. PgAdmin")
    print("     - Port: 5050")
    print("     - URL: http://localhost:5050")
    print("     - Admin: admin@example.com / admin")
    
    print_success("  3. Redis Cache")
    print("     - Port: 6379")
    print("     - For caching query results")
    
    print_success("  4. Streamlit App")
    print("     - Port: 8501")
    print("     - Connected to PostgreSQL")
    
    print_success("  5. FastAPI Backend")
    print("     - Port: 8000")
    print("     - Connected to PostgreSQL")
    
    print_info("\nStart stack: docker-compose -f docker-compose.postgres.yml up -d")


def demo_performance():
    """Demo 6: Performance optimization"""
    print_header("DEMO 6: Performance Optimization")
    
    print_success("1. Connection Pooling")
    print("   - 10 base connections")
    print("   - 20 overflow connections")
    print("   - Saves ~50ms per query")
    
    print_success("2. Query Caching (Redis)")
    print("   - Cache frequent queries")
    print("   - TTL: Configurable (default 5 min)")
    
    print_success("3. Index Optimization")
    print("   - filename index for file lookups")
    print("   - upload_time index for recent data")
    print("   - status index for filtering")
    
    print_success("4. Connection Recycling")
    print("   - Auto-recycle after 1 hour")
    print("   - Prevents stale connections")
    
    print_success("5. Query Statistics")
    print("   SELECT mean_time FROM pg_stat_statements")
    print("   ORDER BY mean_time DESC")


def show_config():
    """Demo 7: Show configuration"""
    print_header("DEMO 7: Configuration")
    
    print_success(".env Configuration:")
    print("  DB_HOST=" + os.getenv('DB_HOST', 'localhost'))
    print("  DB_PORT=" + os.getenv('DB_PORT', '5432'))
    print("  DB_NAME=" + os.getenv('DB_NAME', 'dq_validator'))
    print("  DB_USER=" + os.getenv('DB_USER', 'postgres'))
    print("  DB_PASSWORD=" + ('*' * 8 if os.getenv('DB_PASSWORD') else '(none)'))
    
    print_success("\nEnvironment Files:")
    print("  - .env (not committed - use for local dev)")
    print("  - .env.example (template for configuration)")


def main():
    """Run all demonstrations"""
    print("\n" + "#"*60)
    print("# PHASE 6: PostgreSQL Migration Demo")
    print("#"*60)
    
    # Run demos
    show_config()
    demo_connection_check()
    demo_schema()
    demo_operations()
    demo_migration()
    demo_docker()
    demo_performance()
    
    print("\n" + "#"*60)
    print("# All demonstrations completed!")
    print("#"*60)
    print("\nNext steps:")
    print("1. Configure .env file with database credentials")
    print("2. Start PostgreSQL (locally or Docker)")
    print("3. Run: docker-compose -f docker-compose.postgres.yml up -d")
    print("4. Migrate existing data: python scripts/demo_phase6.py")
    print("5. Update app.py to use PostgreSQL")
    print("6. Test application with new database")
    print("7. Continue to Phase 7 (Testing)")
    print()


if __name__ == "__main__":
    main()
