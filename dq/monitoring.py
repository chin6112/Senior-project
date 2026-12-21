"""
Sentry Error Tracking & Performance Monitoring

Provides comprehensive error tracking, exception handling, and performance
monitoring using Sentry. Includes automatic breadcrumb tracking, custom tags,
and integration with Streamlit/FastAPI apps.
"""

import os
import logging
from typing import Optional, Dict, Any
from functools import wraps
import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration

# Optional integrations - wrapped in try-except to handle missing dependencies
integrations_available = {}

try:
    from sentry_sdk.integrations.sqlalchemy import SqlAlchemyIntegration
    integrations_available['sqlalchemy'] = SqlAlchemyIntegration
except Exception:
    integrations_available['sqlalchemy'] = None

try:
    from sentry_sdk.integrations.redis import RedisIntegration
    integrations_available['redis'] = RedisIntegration
except Exception:
    integrations_available['redis'] = None

try:
    from sentry_sdk.integrations.celery import CeleryIntegration
    integrations_available['celery'] = CeleryIntegration
except Exception:
    integrations_available['celery'] = None


class SentryMonitor:
    """Sentry error tracking and performance monitoring"""

    _instance = None
    _initialized = False

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
        self.logger = logging.getLogger(__name__)
        self.sentry_enabled = False
        self._initialize_sentry()
        self.__class__._initialized = True

    def _initialize_sentry(self):
        """Initialize Sentry with environment configuration"""
        dsn = os.getenv("SENTRY_DSN")
        environment = os.getenv("ENVIRONMENT", "development")

        if not dsn:
            self.logger.warning("SENTRY_DSN not configured. Error tracking disabled.")
            self.sentry_enabled = False
            return

        try:
            logging_integration = LoggingIntegration(
                level=logging.INFO,  # Capture info and above
                event_level=logging.ERROR,  # Send errors as events
            )

            # Build integrations list (only add if available)
            integrations = [logging_integration]
            if integrations_available.get('sqlalchemy'):
                integrations.append(integrations_available['sqlalchemy']())
            if integrations_available.get('redis'):
                integrations.append(integrations_available['redis']())
            if integrations_available.get('celery'):
                integrations.append(integrations_available['celery']())

            sentry_sdk.init(
                dsn=dsn,
                environment=environment,
                traces_sample_rate=0.1,  # Sample 10% of transactions
                profiles_sample_rate=0.1,  # Sample 10% of profiles
                integrations=integrations,
                # Automatic error tracking
                attach_stacktrace=True,
                # Performance monitoring
                enable_tracing=True,
                # Send code context with errors
                include_source_context=True,
                # Include local variables in errors
                include_local_variables=True,
                # Maximum breadcrumb count
                max_breadcrumbs=100,
                # Ignore low-level errors
                ignore_errors=[
                    KeyboardInterrupt,
                    SystemExit,
                ],
            )

            self.sentry_enabled = True
            self.logger.info(
                f"✓ Sentry initialized ({environment} environment)"
            )
        except Exception as e:
            self.logger.error(f"Failed to initialize Sentry: {e}")
            self.sentry_enabled = False

    def capture_exception(self, exception: Exception, **kwargs):
        """Manually capture an exception with context"""
        if not self.sentry_enabled:
            self.logger.error(f"Exception: {exception}")
            return

        with sentry_sdk.push_scope() as scope:
            # Add custom tags
            for key, value in kwargs.items():
                scope.set_tag(key, value)
            sentry_sdk.capture_exception(exception)
            self.logger.error(f"Exception captured: {exception}")

    def capture_message(self, message: str, level: str = "info", **kwargs):
        """Manually capture a message with context"""
        if not self.sentry_enabled:
            self.logger.log(getattr(logging, level.upper()), message)
            return

        with sentry_sdk.push_scope() as scope:
            for key, value in kwargs.items():
                scope.set_tag(key, value)
            sentry_sdk.capture_message(message, level=level)

    def add_breadcrumb(self, message: str, category: str = "info", **kwargs):
        """Add a breadcrumb for debugging"""
        if not self.sentry_enabled:
            return

        sentry_sdk.add_breadcrumb(
            message=message,
            category=category,
            level="info",
            data=kwargs,
        )

    def set_user_context(self, user_id: str, email: str = None, username: str = None):
        """Set user context for error tracking"""
        if not self.sentry_enabled:
            return

        with sentry_sdk.push_scope() as scope:
            scope.set_user({
                "id": user_id,
                "email": email or "unknown",
                "username": username or "unknown",
            })

    def set_tags(self, **tags):
        """Set custom tags for all subsequent events"""
        if not self.sentry_enabled:
            return

        with sentry_sdk.push_scope() as scope:
            for key, value in tags.items():
                scope.set_tag(key, value)

    def set_context(self, name: str, context_dict: Dict[str, Any]):
        """Set custom context dictionary"""
        if not self.sentry_enabled:
            return

        with sentry_sdk.push_scope() as scope:
            scope.set_context(name, context_dict)

    def start_transaction(self, name: str, op: str = "task"):
        """Start a performance monitoring transaction"""
        if not self.sentry_enabled:
            return None

        return sentry_sdk.start_transaction(
            name=name,
            op=op,
            sampled=True,
        )


def monitor_errors(func):
    """Decorator to automatically monitor function errors"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        monitor = SentryMonitor()
        try:
            monitor.add_breadcrumb(
                message=f"Calling {func.__name__}",
                category="function",
                function=func.__name__,
            )
            result = func(*args, **kwargs)
            monitor.add_breadcrumb(
                message=f"Completed {func.__name__}",
                category="function",
                status="success",
            )
            return result
        except Exception as e:
            monitor.capture_exception(
                e,
                function=func.__name__,
                args=str(args),
                kwargs=str(kwargs),
            )
            raise

    return wrapper


def monitor_performance(func):
    """Decorator for performance monitoring"""
    @wraps(func)
    def wrapper(*args, **kwargs):
        monitor = SentryMonitor()
        transaction = monitor.start_transaction(
            name=func.__name__,
            op="function",
        )

        try:
            result = func(*args, **kwargs)
            if transaction:
                transaction.set_status("ok")
            return result
        except Exception as e:
            if transaction:
                transaction.set_status("error")
            raise
        finally:
            if transaction:
                transaction.finish()

    return wrapper


class SentryContextManager:
    """Context manager for Sentry error tracking"""

    def __init__(self, operation_name: str, **tags):
        self.operation_name = operation_name
        self.tags = tags
        self.transaction = None
        self.monitor = SentryMonitor()

    def __enter__(self):
        self.transaction = self.monitor.start_transaction(
            name=self.operation_name,
            op="context",
        )
        self.monitor.set_tags(**self.tags)
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            if self.transaction:
                self.transaction.set_status("error")
            self.monitor.capture_exception(
                exc_val,
                operation=self.operation_name,
                **self.tags,
            )
        else:
            if self.transaction:
                self.transaction.set_status("ok")

        if self.transaction:
            self.transaction.finish()

        return False


# Singleton instance
_monitor = None


def get_monitor() -> SentryMonitor:
    """Get or create Sentry monitor instance"""
    global _monitor
    if _monitor is None:
        _monitor = SentryMonitor()
    return _monitor
