"""
Custom Webhook module for user-defined alert integrations
"""

import json
import logging
from typing import Dict, List, Optional, Callable, Any
from dataclasses import dataclass, asdict
from pathlib import Path
from datetime import datetime
import requests

logger = logging.getLogger(__name__)


@dataclass
class WebhookConfig:
    """Webhook configuration"""
    webhook_id: str
    name: str
    url: str
    enabled: bool = True
    trigger_events: List[str] = None  # validation_failure, anomaly_detected, etc.
    headers: Dict[str, str] = None
    timeout: int = 30
    retry_count: int = 3
    retry_delay: int = 5
    created_at: str = ""
    last_triggered: Optional[str] = None
    failure_count: int = 0

    def __post_init__(self):
        if self.trigger_events is None:
            self.trigger_events = ["validation_failure", "anomaly_detected"]
        if self.headers is None:
            self.headers = {"Content-Type": "application/json"}
        if not self.created_at:
            self.created_at = datetime.now().isoformat()

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)


@dataclass
class WebhookDelivery:
    """Record of webhook delivery attempt"""
    delivery_id: str
    webhook_id: str
    event_type: str
    payload: Dict
    status_code: Optional[int] = None
    response: Optional[str] = None
    error: Optional[str] = None
    timestamp: str = ""
    duration_ms: int = 0

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now().isoformat()

    def to_dict(self) -> Dict:
        """Convert to dictionary"""
        return asdict(self)


class WebhookManager:
    """Manage custom webhooks"""

    def __init__(self, storage_dir: str = "./webhooks"):
        """Initialize webhook manager
        
        Args:
            storage_dir: Directory to store webhook configurations
        """
        self.storage_dir = Path(storage_dir)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        
        self.webhooks: Dict[str, WebhookConfig] = {}
        self.deliveries: List[WebhookDelivery] = []
        self._load_webhooks()

    def _load_webhooks(self):
        """Load existing webhooks from storage"""
        webhook_dir = self.storage_dir / "configs"
        if not webhook_dir.exists():
            return

        for webhook_file in webhook_dir.glob("*.json"):
            try:
                with open(webhook_file, 'r') as f:
                    config_data = json.load(f)
                    config = WebhookConfig(**config_data)
                    self.webhooks[config.webhook_id] = config
            except Exception as e:
                logger.error(f"Failed to load webhook {webhook_file}: {e}")

    def _save_webhook(self, config: WebhookConfig):
        """Save webhook configuration to storage"""
        webhook_dir = self.storage_dir / "configs"
        webhook_dir.mkdir(parents=True, exist_ok=True)

        webhook_file = webhook_dir / f"{config.webhook_id}.json"
        with open(webhook_file, 'w') as f:
            json.dump(config.to_dict(), f, indent=2, default=str)

    def _save_delivery(self, delivery: WebhookDelivery):
        """Save delivery record"""
        delivery_dir = self.storage_dir / "deliveries"
        delivery_dir.mkdir(parents=True, exist_ok=True)

        delivery_file = delivery_dir / f"{delivery.delivery_id}.json"
        with open(delivery_file, 'w') as f:
            json.dump(delivery.to_dict(), f, indent=2, default=str)

    def create_webhook(
        self,
        name: str,
        url: str,
        trigger_events: Optional[List[str]] = None,
        headers: Optional[Dict[str, str]] = None,
        timeout: int = 30,
        retry_count: int = 3
    ) -> WebhookConfig:
        """Create a new webhook
        
        Args:
            name: Webhook name
            url: Webhook URL
            trigger_events: Events that trigger this webhook
            headers: Custom HTTP headers
            timeout: Request timeout in seconds
            retry_count: Number of retries on failure
            
        Returns:
            Created WebhookConfig
        """
        from uuid import uuid4
        webhook_id = str(uuid4())

        config = WebhookConfig(
            webhook_id=webhook_id,
            name=name,
            url=url,
            trigger_events=trigger_events or ["validation_failure", "anomaly_detected"],
            headers=headers or {"Content-Type": "application/json"},
            timeout=timeout,
            retry_count=retry_count
        )

        self.webhooks[webhook_id] = config
        self._save_webhook(config)
        logger.info(f"Created webhook: {name} ({webhook_id})")
        return config

    def update_webhook(self, webhook_id: str, **kwargs) -> Optional[WebhookConfig]:
        """Update webhook configuration
        
        Args:
            webhook_id: Webhook ID
            **kwargs: Fields to update
            
        Returns:
            Updated WebhookConfig or None
        """
        if webhook_id not in self.webhooks:
            return None

        config = self.webhooks[webhook_id]
        
        # Update allowed fields
        for key, value in kwargs.items():
            if hasattr(config, key) and key not in ['webhook_id', 'created_at']:
                setattr(config, key, value)

        self._save_webhook(config)
        logger.info(f"Updated webhook: {webhook_id}")
        return config

    def delete_webhook(self, webhook_id: str) -> bool:
        """Delete a webhook
        
        Args:
            webhook_id: Webhook ID
            
        Returns:
            True if deleted, False if not found
        """
        if webhook_id not in self.webhooks:
            return False

        config = self.webhooks[webhook_id]
        webhook_file = self.storage_dir / "configs" / f"{webhook_id}.json"
        if webhook_file.exists():
            webhook_file.unlink()

        del self.webhooks[webhook_id]
        logger.info(f"Deleted webhook: {webhook_id}")
        return True

    def get_webhook(self, webhook_id: str) -> Optional[WebhookConfig]:
        """Get webhook by ID"""
        return self.webhooks.get(webhook_id)

    def list_webhooks(self, enabled_only: bool = False) -> List[WebhookConfig]:
        """List all webhooks
        
        Args:
            enabled_only: Only return enabled webhooks
            
        Returns:
            List of WebhookConfig
        """
        webhooks = list(self.webhooks.values())
        if enabled_only:
            webhooks = [w for w in webhooks if w.enabled]
        return sorted(webhooks, key=lambda x: x.created_at, reverse=True)

    def trigger_webhooks(
        self,
        event_type: str,
        payload: Dict[str, Any],
        webhook_ids: Optional[List[str]] = None
    ) -> List[WebhookDelivery]:
        """Trigger webhooks for an event
        
        Args:
            event_type: Type of event
            payload: Event payload
            webhook_ids: Specific webhook IDs to trigger (None = all matching)
            
        Returns:
            List of delivery records
        """
        deliveries = []
        
        # Find matching webhooks
        for webhook_id, config in self.webhooks.items():
            # Skip if specific IDs provided and this isn't one
            if webhook_ids and webhook_id not in webhook_ids:
                continue

            # Skip if disabled or doesn't match event type
            if not config.enabled or event_type not in config.trigger_events:
                continue

            # Trigger webhook
            delivery = self._send_webhook(config, event_type, payload)
            deliveries.append(delivery)

        return deliveries

    def _send_webhook(
        self,
        config: WebhookConfig,
        event_type: str,
        payload: Dict[str, Any]
    ) -> WebhookDelivery:
        """Send webhook request
        
        Args:
            config: Webhook configuration
            event_type: Event type
            payload: Event payload
            
        Returns:
            WebhookDelivery record
        """
        from uuid import uuid4
        import time

        delivery_id = str(uuid4())
        delivery = WebhookDelivery(
            delivery_id=delivery_id,
            webhook_id=config.webhook_id,
            event_type=event_type,
            payload=payload
        )

        # Prepare request
        webhook_payload = {
            'event_type': event_type,
            'timestamp': datetime.now().isoformat(),
            'data': payload
        }

        # Retry logic
        last_error = None
        for attempt in range(1, config.retry_count + 1):
            try:
                start_time = time.time()
                
                response = requests.post(
                    config.url,
                    json=webhook_payload,
                    headers=config.headers,
                    timeout=config.timeout
                )

                duration_ms = int((time.time() - start_time) * 1000)
                delivery.status_code = response.status_code
                delivery.response = response.text[:500]  # Limit response length
                delivery.duration_ms = duration_ms

                if response.status_code in [200, 201, 202, 204]:
                    config.last_triggered = datetime.now().isoformat()
                    config.failure_count = 0
                    self._save_webhook(config)
                    logger.info(
                        f"Webhook {config.webhook_id} sent successfully "
                        f"({delivery.status_code}, {duration_ms}ms)"
                    )
                    break
                else:
                    raise Exception(f"HTTP {response.status_code}: {response.text[:100]}")

            except Exception as e:
                last_error = str(e)
                logger.warning(
                    f"Webhook {config.webhook_id} attempt {attempt}/{config.retry_count} failed: {e}"
                )

                if attempt < config.retry_count:
                    import time
                    time.sleep(config.retry_delay * attempt)  # Exponential backoff

        # If all retries failed
        if delivery.status_code is None:
            delivery.error = last_error
            config.failure_count += 1
            config.last_triggered = datetime.now().isoformat()
            self._save_webhook(config)
            logger.error(f"Webhook {config.webhook_id} failed after {config.retry_count} attempts")

        # Save delivery record
        self._save_delivery(delivery)
        return delivery

    def get_deliveries(
        self,
        webhook_id: Optional[str] = None,
        event_type: Optional[str] = None,
        limit: int = 100
    ) -> List[WebhookDelivery]:
        """Get delivery records
        
        Args:
            webhook_id: Filter by webhook ID
            event_type: Filter by event type
            limit: Maximum records to return
            
        Returns:
            List of delivery records
        """
        deliveries = self.deliveries
        
        if webhook_id:
            deliveries = [d for d in deliveries if d.webhook_id == webhook_id]
        if event_type:
            deliveries = [d for d in deliveries if d.event_type == event_type]

        # Sort by timestamp descending
        deliveries = sorted(deliveries, key=lambda x: x.timestamp, reverse=True)
        return deliveries[:limit]

    def get_webhook_stats(self, webhook_id: str) -> Dict[str, Any]:
        """Get statistics for a webhook
        
        Args:
            webhook_id: Webhook ID
            
        Returns:
            Statistics dictionary
        """
        config = self.get_webhook(webhook_id)
        if not config:
            return {}

        # Load all deliveries for this webhook
        delivery_dir = self.storage_dir / "deliveries"
        total_deliveries = 0
        successful = 0
        failed = 0

        if delivery_dir.exists():
            for delivery_file in delivery_dir.glob("*.json"):
                try:
                    with open(delivery_file, 'r') as f:
                        data = json.load(f)
                        if data.get('webhook_id') == webhook_id:
                            total_deliveries += 1
                            if data.get('status_code') and 200 <= data.get('status_code') < 300:
                                successful += 1
                            elif data.get('error'):
                                failed += 1
                except:
                    pass

        return {
            'webhook_id': webhook_id,
            'name': config.name,
            'url': config.url,
            'enabled': config.enabled,
            'total_deliveries': total_deliveries,
            'successful': successful,
            'failed': failed,
            'success_rate': f"{(successful/total_deliveries*100):.1f}%" if total_deliveries > 0 else "0%",
            'last_triggered': config.last_triggered,
            'created_at': config.created_at
        }

    def test_webhook(self, webhook_id: str) -> Dict[str, Any]:
        """Test a webhook with sample payload
        
        Args:
            webhook_id: Webhook ID
            
        Returns:
            Test result dictionary
        """
        config = self.get_webhook(webhook_id)
        if not config:
            return {'success': False, 'error': 'Webhook not found'}

        test_payload = {
            'test': True,
            'timestamp': datetime.now().isoformat(),
            'message': 'This is a test webhook delivery'
        }

        delivery = self._send_webhook(config, 'test_event', test_payload)

        return {
            'webhook_id': webhook_id,
            'success': delivery.status_code and 200 <= delivery.status_code < 300,
            'status_code': delivery.status_code,
            'response': delivery.response,
            'error': delivery.error,
            'duration_ms': delivery.duration_ms
        }

    def cleanup_old_deliveries(self, days: int = 30) -> int:
        """Clean up old delivery records
        
        Args:
            days: Days to keep
            
        Returns:
            Number of deliveries deleted
        """
        from datetime import datetime, timedelta

        cutoff_time = datetime.now() - timedelta(days=days)
        deleted_count = 0

        delivery_dir = self.storage_dir / "deliveries"
        if not delivery_dir.exists():
            return 0

        for delivery_file in delivery_dir.glob("*.json"):
            try:
                file_time = datetime.fromtimestamp(delivery_file.stat().st_mtime)
                if file_time < cutoff_time:
                    delivery_file.unlink()
                    deleted_count += 1
            except:
                pass

        return deleted_count
