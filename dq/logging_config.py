"""
Structured Logging Configuration

Provides comprehensive logging setup with:
- JSON-formatted logs for log aggregation
- Rotating file handlers
- Structured fields (timestamp, level, module, function, line)
- Performance metrics logging
- Request/response logging
"""

import os
import logging
import logging.handlers
import json
from datetime import datetime
from typing import Optional, Dict, Any


class JSONFormatter(logging.Formatter):
    """Format logs as JSON for easy aggregation and analysis"""

    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON"""
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno,
            "message": record.getMessage(),
            "process_id": record.process,
            "thread_id": record.thread,
        }

        # Add exception info if present
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)

        # Add extra fields
        if hasattr(record, "extra_data"):
            log_data.update(record.extra_data)

        return json.dumps(log_data)


class StructuredLogger:
    """Structured logging with contextual fields"""

    def __init__(self, name: str):
        self.logger = logging.getLogger(name)
        self.context_data = {}

    def set_context(self, **kwargs):
        """Set context fields for all subsequent logs"""
        self.context_data.update(kwargs)

    def clear_context(self):
        """Clear context fields"""
        self.context_data.clear()

    def _log_with_context(
        self,
        level: int,
        message: str,
        **extra_data,
    ):
        """Internal method to log with context data"""
        all_data = {**self.context_data, **extra_data}

        # Create a custom LogRecord
        record = self.logger.makeRecord(
            self.logger.name,
            level,
            "(unknown file)",
            0,
            message,
            (),
            None,
        )

        # Attach extra data
        record.extra_data = all_data

        # Log the record
        self.logger.handle(record)

    def debug(self, message: str, **kwargs):
        """Log debug message"""
        self._log_with_context(logging.DEBUG, message, **kwargs)

    def info(self, message: str, **kwargs):
        """Log info message"""
        self._log_with_context(logging.INFO, message, **kwargs)

    def warning(self, message: str, **kwargs):
        """Log warning message"""
        self._log_with_context(logging.WARNING, message, **kwargs)

    def error(self, message: str, **kwargs):
        """Log error message"""
        self._log_with_context(logging.ERROR, message, **kwargs)

    def critical(self, message: str, **kwargs):
        """Log critical message"""
        self._log_with_context(logging.CRITICAL, message, **kwargs)


class LoggerFactory:
    """Factory for creating loggers with consistent configuration"""

    _loggers = {}
    _configured = False

    @classmethod
    def configure(
        cls,
        log_level: str = "INFO",
        log_file: Optional[str] = None,
        json_format: bool = True,
    ):
        """Configure logging for the entire application"""
        if cls._configured:
            return

        log_level_obj = getattr(logging, log_level.upper(), logging.INFO)

        # Root logger
        root_logger = logging.getLogger()
        root_logger.setLevel(log_level_obj)

        # Console handler
        console_handler = logging.StreamHandler()
        console_handler.setLevel(log_level_obj)

        if json_format:
            formatter = JSONFormatter()
        else:
            formatter = logging.Formatter(
                "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
            )

        console_handler.setFormatter(formatter)
        root_logger.addHandler(console_handler)

        # File handler with rotation
        if log_file:
            os.makedirs(os.path.dirname(log_file) or ".", exist_ok=True)
            file_handler = logging.handlers.RotatingFileHandler(
                log_file,
                maxBytes=10 * 1024 * 1024,  # 10 MB
                backupCount=5,  # Keep 5 backup files
            )
            file_handler.setLevel(log_level_obj)
            file_handler.setFormatter(formatter)
            root_logger.addHandler(file_handler)

        cls._configured = True
        logging.info(f"✓ Logging configured (level={log_level}, json={json_format})")

    @classmethod
    def get_logger(cls, name: str) -> StructuredLogger:
        """Get or create a structured logger"""
        if name not in cls._loggers:
            cls._loggers[name] = StructuredLogger(name)
        return cls._loggers[name]


class PerformanceLogger:
    """Log performance metrics"""

    def __init__(self, name: str):
        self.logger = LoggerFactory.get_logger(name)

    def log_duration(
        self,
        operation: str,
        duration_ms: float,
        status: str = "success",
        **metadata,
    ):
        """Log operation duration"""
        self.logger.info(
            f"{operation} completed",
            operation=operation,
            duration_ms=round(duration_ms, 2),
            status=status,
            **metadata,
        )

    def log_file_processing(
        self,
        filename: str,
        rows: int,
        duration_ms: float,
        status: str = "success",
        error: Optional[str] = None,
    ):
        """Log file processing metrics"""
        self.logger.info(
            f"File processing: {filename}",
            filename=filename,
            rows=rows,
            duration_ms=round(duration_ms, 2),
            rows_per_second=round(rows / (duration_ms / 1000), 2),
            status=status,
            error=error,
        )

    def log_api_request(
        self,
        method: str,
        endpoint: str,
        status_code: int,
        duration_ms: float,
        **metadata,
    ):
        """Log API request metrics"""
        self.logger.info(
            f"API {method} {endpoint}",
            method=method,
            endpoint=endpoint,
            status_code=status_code,
            duration_ms=round(duration_ms, 2),
            **metadata,
        )

    def log_database_query(
        self,
        query_type: str,
        table: str,
        duration_ms: float,
        rows_affected: int = 0,
        **metadata,
    ):
        """Log database query metrics"""
        self.logger.info(
            f"Database {query_type} on {table}",
            query_type=query_type,
            table=table,
            duration_ms=round(duration_ms, 2),
            rows_affected=rows_affected,
            **metadata,
        )

    def log_cache_operation(
        self,
        operation: str,
        cache_type: str,
        hit: bool,
        duration_ms: float,
        **metadata,
    ):
        """Log cache operation metrics"""
        self.logger.info(
            f"Cache {operation}",
            operation=operation,
            cache_type=cache_type,
            hit=hit,
            duration_ms=round(duration_ms, 2),
            **metadata,
        )

    def log_error_with_context(
        self,
        error: Exception,
        operation: str,
        **context,
    ):
        """Log error with contextual information"""
        self.logger.error(
            f"Error in {operation}: {str(error)}",
            operation=operation,
            error_type=type(error).__name__,
            error_message=str(error),
            **context,
        )


# Convenience functions
def get_logger(name: str) -> StructuredLogger:
    """Get a structured logger by name"""
    return LoggerFactory.get_logger(name)


def configure_logging(
    log_level: str = "INFO",
    log_file: Optional[str] = None,
    json_format: bool = True,
):
    """Configure logging for the application"""
    LoggerFactory.configure(
        log_level=log_level,
        log_file=log_file,
        json_format=json_format,
    )
