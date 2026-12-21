#!/usr/bin/env python
"""
Phase 4 Demonstration: Error Tracking & Structured Logging

This script demonstrates the monitoring and logging capabilities.
"""

import os
import time
import sys

# Ensure parent directory is in path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dq.logging_config import configure_logging, get_logger, PerformanceLogger
from dq.monitoring import get_monitor, monitor_errors, monitor_performance, SentryContextManager


def demo_basic_logging():
    """Demo 1: Basic structured logging"""
    print("\n" + "="*60)
    print("DEMO 1: Structured Logging")
    print("="*60)
    
    logger = get_logger("demo_app")
    logger.info("Application started", version="1.0", environment="test")
    logger.info("File uploaded", filename="test.csv", size_mb=5.2)
    logger.warning("Unusual pattern detected", pattern="missing_values", percentage=12.5)


def demo_performance_logging():
    """Demo 2: Performance metrics logging"""
    print("\n" + "="*60)
    print("DEMO 2: Performance Logging")
    print("="*60)
    
    perf_logger = PerformanceLogger("demo_processor")
    
    # Simulate file processing
    start = time.time()
    time.sleep(0.1)
    duration_ms = (time.time() - start) * 1000
    
    perf_logger.log_file_processing(
        filename="orders.csv",
        rows=1000,
        duration_ms=duration_ms,
        status="success",
    )


@monitor_errors
def demo_error_tracking():
    """Demo 3: Error tracking with decorator"""
    print("\n" + "="*60)
    print("DEMO 3: Error Tracking (Decorator)")
    print("="*60)
    
    logger = get_logger("demo_processor")
    logger.info("Starting risky operation")
    
    # Simulate an error
    try:
        value = 1 / 0
    except ZeroDivisionError as e:
        logger.error("Division by zero caught", operation="divide")
        # In production, this would be tracked by Sentry
        print(f"[ERROR] Caught: {e}")


@monitor_performance
def demo_performance_decorator():
    """Demo 4: Performance monitoring with decorator"""
    print("\n" + "="*60)
    print("DEMO 4: Performance Monitoring (Decorator)")
    print("="*60)
    
    logger = get_logger("demo_processor")
    logger.info("Starting expensive operation")
    
    # Simulate expensive work
    time.sleep(0.1)
    
    logger.info("Operation completed", status="success")


def demo_context_manager():
    """Demo 5: Context manager for operations"""
    print("\n" + "="*60)
    print("DEMO 5: Context Manager")
    print("="*60)
    
    logger = get_logger("demo_processor")
    
    with SentryContextManager("batch_processing", batch_id="batch_001"):
        logger.info("Processing batch", files_count=10)
        
        for i in range(3):
            logger.info(f"Processing file {i+1}/3", filename=f"file_{i}.csv")
            time.sleep(0.05)
        
        logger.info("Batch processing completed", status="success")


def demo_monitoring_setup():
    """Demo 6: Monitoring initialization"""
    print("\n" + "="*60)
    print("DEMO 6: Monitoring Setup")
    print("="*60)
    
    monitor = get_monitor()
    logger = get_logger("demo_app")
    
    if monitor.sentry_enabled:
        logger.info("Sentry is enabled")
        print("[INFO] Sentry initialized - errors will be tracked")
    else:
        logger.info("Sentry is not configured (SENTRY_DSN not set)")
        print("[INFO] Sentry disabled - set SENTRY_DSN to enable")


def main():
    """Run all demonstrations"""
    print("\n" + "#"*60)
    print("# PHASE 4: Error Tracking & Structured Logging Demo")
    print("#"*60)
    
    # Configure logging
    configure_logging(
        log_level="INFO",
        log_file=None,  # Don't create file for demo
        json_format=False,  # Human-readable format
    )
    
    # Run demos
    demo_monitoring_setup()
    demo_basic_logging()
    demo_performance_logging()
    demo_error_tracking()
    demo_performance_decorator()
    demo_context_manager()
    
    print("\n" + "#"*60)
    print("# All demonstrations completed!")
    print("#"*60)
    print("\nNext steps:")
    print("1. Set SENTRY_DSN environment variable to enable Sentry")
    print("2. Run: streamlit run app.py")
    print("3. Upload a CSV file to see monitoring in action")
    print("4. Check logs/app.log for JSON-formatted logs")
    print("5. View errors in Sentry dashboard")
    print()


if __name__ == "__main__":
    main()
