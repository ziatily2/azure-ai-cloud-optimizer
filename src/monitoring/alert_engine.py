#!/usr/bin/env python3
"""
Advanced Alert Engine
Intelligent alerting system with ML-based anomaly detection and escalation
"""

import logging
import asyncio
import smtplib
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from email.mime.text import MimeText
from email.mime.multipart import MimeMultipart
import uuid

# Third-party integrations
import requests
from slack_sdk import WebClient
from slack_sdk.errors import SlackApiError

from ..config.basic_config import get_config
from ..ml.intelligent_automation_engine import get_intelligent_automation_engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class AlertRule:
    """Alert rule definition"""
    rule_id: str
    name: str
    description: str
    condition: Dict[str, Any]
    severity: str  # 'info', 'warning', 'error', 'critical'
    channels: List[str]  # 'email', 'slack', 'webhook', 'dashboard'
    escalation_time: int  # minutes before escalation
    cooldown_time: int  # minutes before same alert can fire again
    is_active: bool
    tags: List[str]
    created_at: datetime
    last_triggered: Optional[datetime] = None
    trigger_count: int = 0

@dataclass
class Alert:
    """Alert instance"""
    alert_id: str
    rule_id: str
    title: str
    message: str
    severity: str
    status: str  # 'active', 'acknowledged', 'resolved', 'escalated'
    source_data: Dict[str, Any]
    created_at: datetime
    acknowledged_at: Optional[datetime] = None
    resolved_at: Optional[datetime] = None
    acknowledged_by: Optional[str] = None
    escalation_level: int = 0
    notification_history: List[Dict[str, Any]] = None

    def __post_init__(self):
        if self.notification_history is None:
            self.notification_history = []

@dataclass
class NotificationChannel:
    """Notification channel configuration"""
    channel_id: str
    channel_type: str  # 'email', 'slack', 'webhook', 'teams'
    config: Dict[str, Any]
    is_active: bool
    retry_count: int = 3
    retry_delay: int = 60  # seconds

@dataclass
class EscalationPolicy:
    """Alert escalation policy"""
    policy_id: str
    name: str
    escalation_levels: List[Dict[str, Any]]
    is_active: bool

class AlertEngine:
    """Advanced alert engine with intelligent notifications"""
    
    def __init__(self):
        self.config = get_config()
        self.automation_engine = get_intelligent_automation_engine()
        
        # Alert state
        self.alert_rules: Dict[str, AlertRule] = {}
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: List[Alert] = []
        self.notification_channels: Dict[str, NotificationChannel] = {}
        self.escalation_policies: Dict[str, EscalationPolicy] = {}
        
        # ML-based alert intelligence
        self.alert_patterns = {}
        self.false_positive_tracker = {}
        
        # Background tasks
        self.monitoring_task = None
        self.is_running = False
        
        # Initialize default configurations
        self._initialize_default_rules()
        self._initialize_notification_channels()
        self._initialize_escalation_policies()
        
        logger.info("Alert Engine initialized")
    
    def _initialize_default_rules(self):
        """Initialize default alert rules"""
        default_rules = [
            AlertRule(
                rule_id="high_cpu_usage",
                name="High CPU Usage",
                description="CPU usage exceeds threshold",
                condition={
                    "metric": "cpu_usage",
                    "operator": ">",
                    "threshold": 85,
                    "duration": 300  # 5 minutes
                },
                severity="warning",
                channels=["dashboard", "email"],
                escalation_time=15,
                cooldown_time=10,
                is_active=True,
                tags=["performance", "cpu"],
                created_at=datetime.now()
            ),
            AlertRule(
                rule_id="critical_cpu_usage",
                name="Critical CPU Usage",
                description="CPU usage reaches critical level",
                condition={
                    "metric": "cpu_usage",
                    "operator": ">",
                    "threshold": 95,
                    "duration": 120  # 2 minutes
                },
                severity="critical",
                channels=["dashboard", "email", "slack"],
                escalation_time=5,
                cooldown_time=5,
                is_active=True,
                tags=["performance", "cpu", "critical"],
                created_at=datetime.now()
            ),
            AlertRule(
                rule_id="high_memory_usage",
                name="High Memory Usage",
                description="Memory usage exceeds threshold",
                condition={
                    "metric": "memory_usage",
                    "operator": ">",
                    "threshold": 90,
                    "duration": 300
                },
                severity="warning",
                channels=["dashboard", "email"],
                escalation_time=15,
                cooldown_time=10,
                is_active=True,
                tags=["performance", "memory"],
                created_at=datetime.now()
            ),
            AlertRule(
                rule_id="system_health_degraded",
                name="System Health Degraded",
                description="Overall system health score is low",
                condition={
                    "metric": "health_score",
                    "operator": "<",
                    "threshold": 70,
                    "duration": 180
                },
                severity="warning",
                channels=["dashboard", "email"],
                escalation_time=20,
                cooldown_time=15,
                is_active=True,
                tags=["health", "system"],
                created_at=datetime.now()
            ),
            AlertRule(
                rule_id="automation_failure",
                name="AI Automation Failure",
                description="AI automation success rate has dropped significantly",
                condition={
                    "metric": "automation_success_rate",
                    "operator": "<",
                    "threshold": 0.8,
                    "duration": 600  # 10 minutes
                },
                severity="error",
                channels=["dashboard", "email", "slack"],
                escalation_time=10,
                cooldown_time=30,
                is_active=True,
                tags=["automation", "ai", "failure"],
                created_at=datetime.now()
            ),
            AlertRule(
                rule_id="anomaly_detected",
                name="System Anomaly Detected",
                description="ML model has detected unusual system behavior",
                condition={
                    "metric": "anomaly_score",
                    "operator": ">",
                    "threshold": 0.8,
                    "duration": 60
                },
                severity="warning",
                channels=["dashboard", "email"],
                escalation_time=20,
                cooldown_time=15,
                is_active=True,
                tags=["anomaly", "ml", "detection"],
                created_at=datetime.now()
            ),
            AlertRule(
                rule_id="cost_spike",
                name="Unexpected Cost Spike",
                description="Cloud costs have increased significantly",
                condition={
                    "metric": "hourly_cost",
                    "operator": ">",
                    "threshold": 0.1,  # $0.10 per hour
                    "duration": 3600  # 1 hour
                },
                severity="warning",
                channels=["dashboard", "email"],
                escalation_time=30,
                cooldown_time=60,
                is_active=True,
                tags=["cost", "budget"],
                created_at=datetime.now()
            )
        ]
        
        for rule in default_rules:
            self.alert_rules[rule.rule_id] = rule
    
    def _initialize_notification_channels(self):
        """Initialize notification channels"""
        # Email channel
        email_config = {
            "smtp_server": "smtp.gmail.com",
            "smtp_port": 587,
            "username": "alerts@company.com",
            "password": "app_password",
            "from_email": "alerts@company.com",
            "to_emails": ["admin@company.com", "ops@company.com"]
        }
        
        self.notification_channels["email"] = NotificationChannel(
            channel_id="email",
            channel_type="email",
            config=email_config,
            is_active=False  # Disabled by default - requires configuration
        )
        
        # Slack channel
        slack_config = {
            "bot_token": "xoxb-your-bot-token",
            "channel": "#alerts",
            "username": "Azure AI Optimizer"
        }
        
        self.notification_channels["slack"] = NotificationChannel(
            channel_id="slack",
            channel_type="slack",
            config=slack_config,
            is_active=False  # Disabled by default
        )
        
        # Webhook channel
        webhook_config = {
            "url": "https://your-webhook-endpoint.com/alerts",
            "headers": {"Content-Type": "application/json"},
            "method": "POST"
        }
        
        self.notification_channels["webhook"] = NotificationChannel(
            channel_id="webhook",
            channel_type="webhook",
            config=webhook_config,
            is_active=False  # Disabled by default
        )
        
        # Dashboard channel (always active)
        self.notification_channels["dashboard"] = NotificationChannel(
            channel_id="dashboard",
            channel_type="dashboard",
            config={},
            is_active=True
        )
    
    def _initialize_escalation_policies(self):
        """Initialize escalation policies"""
        default_policy = EscalationPolicy(
            policy_id="default",
            name="Default Escalation Policy",
            escalation_levels=[
                {
                    "level": 1,
                    "delay_minutes": 15,
                    "channels": ["email"],
                    "message_template": "Alert has not been acknowledged for 15 minutes"
                },
                {
                    "level": 2,
                    "delay_minutes": 30,
                    "channels": ["email", "slack"],
                    "message_template": "ESCALATED: Alert has not been acknowledged for 30 minutes"
                },
                {
                    "level": 3,
                    "delay_minutes": 60,
                    "channels": ["email", "slack", "webhook"],
                    "message_template": "CRITICAL ESCALATION: Alert has not been acknowledged for 1 hour"
                }
            ],
            is_active=True
        )
        
        self.escalation_policies["default"] = default_policy
    
    async def start_monitoring(self):
        """Start the alert monitoring system"""
        if self.is_running:
            return
        
        self.is_running = True
        self.monitoring_task = asyncio.create_task(self._monitoring_loop())
        logger.info("Alert Engine monitoring started")
    
    async def stop_monitoring(self):
        """Stop the alert monitoring system"""
        self.is_running = False
        if self.monitoring_task:
            self.monitoring_task.cancel()
        logger.info("Alert Engine monitoring stopped")
    
    async def _monitoring_loop(self):
        """Main monitoring loop"""
        while self.is_running:
            try:
                # Check alert conditions
                await self._check_alert_conditions()
                
                # Process escalations
                await self._process_escalations()
                
                # Clean up old alerts
                await self._cleanup_old_alerts()
                
                # Update ML patterns
                await self._update_alert_patterns()
                
                await asyncio.sleep(30)  # Check every 30 seconds
                
            except Exception as e:
                logger.error(f"Error in alert monitoring loop: {e}")
                await asyncio.sleep(60)
    
    async def _check_alert_conditions(self):
        """Check all alert rule conditions"""
        try:
            # Get current metrics (in real implementation, this would come from metrics collector)
            current_metrics = await self._get_current_metrics()
            
            for rule_id, rule in self.alert_rules.items():
                if not rule.is_active:
                    continue
                
                # Check if rule condition is met
                condition_met = await self._evaluate_condition(rule, current_metrics)
                
                if condition_met:
                    # Check cooldown period
                    if self._is_in_cooldown(rule):
                        continue
                    
                    # Check if we already have an active alert for this rule
                    existing_alert = self._get_active_alert_for_rule(rule_id)
                    
                    if not existing_alert:
                        # Create new alert
                        alert = await self._create_alert(rule, current_metrics)
                        await self._trigger_alert(alert)
                    else:
                        # Update existing alert
                        await self._update_existing_alert(existing_alert, current_metrics)
                
                else:
                    # Check if we should resolve any active alerts for this rule
                    existing_alert = self._get_active_alert_for_rule(rule_id)
                    if existing_alert and existing_alert.status == 'active':
                        await self._resolve_alert(existing_alert.alert_id, "Condition no longer met")
            
        except Exception as e:
            logger.error(f"Error checking alert conditions: {e}")
    
    async def _get_current_metrics(self) -> Dict[str, Any]:
        """Get current system metrics"""
        # In a real implementation, this would interface with the metrics collector
        # For now, return sample data that would trigger some alerts occasionally
        
        import random
        import numpy as np
        
        # Simulate some realistic metrics with occasional spikes
        base_time = datetime.now()
        
        # Add some randomness to trigger alerts occasionally
        cpu_spike_chance = random.random() < 0.05  # 5% chance of CPU spike
        memory_spike_chance = random.random() < 0.03  # 3% chance of memory spike
        
        metrics = {
            'cpu_usage': 90 + random.uniform(0, 10) if cpu_spike_chance else random.uniform(40, 80),
            'memory_usage': 95 + random.uniform(0, 5) if memory_spike_chance else random.uniform(50, 85),
            'health_score': random.uniform(60, 95) if random.random() < 0.1 else random.uniform(80, 98),
            'automation_success_rate': random.uniform(0.7, 0.9) if random.random() < 0.05 else random.uniform(0.85, 0.98),
            'anomaly_score': random.uniform(0.8, 1.0) if random.random() < 0.02 else random.uniform(0.0, 0.6),
            'hourly_cost': random.uniform(0.12, 0.20) if random.random() < 0.03 else random.uniform(0.04, 0.08)
        }
        
        return metrics
    
    async def _evaluate_condition(self, rule: AlertRule, metrics: Dict[str, Any]) -> bool:
        """Evaluate if an alert rule condition is met"""
        try:
            condition = rule.condition
            metric_name = condition.get("metric")
            operator = condition.get("operator")
            threshold = condition.get("threshold")
            duration = condition.get("duration", 0)
            
            if metric_name not in metrics:
                return False
            
            current_value = metrics[metric_name]
            
            # Check threshold condition
            condition_met = False
            if operator == ">":
                condition_met = current_value > threshold
            elif operator == ">=":
                condition_met = current_value >= threshold
            elif operator == "<":
                condition_met = current_value < threshold
            elif operator == "<=":
                condition_met = current_value <= threshold
            elif operator == "==":
                condition_met = current_value == threshold
            elif operator == "!=":
                condition_met = current_value != threshold
            
            if not condition_met:
                return False
            
            # If duration is specified, check if condition has been met for the required duration
            if duration > 0:
                # In a real implementation, we'd track the duration
                # For now, simulate duration checking
                return self._check_duration_condition(rule.rule_id, duration)
            
            return True
            
        except Exception as e:
            logger.error(f"Error evaluating condition for rule {rule.rule_id}: {e}")
            return False
    
    def _check_duration_condition(self, rule_id: str, required_duration: int) -> bool:
        """Check if condition has been met for required duration"""
        # Simplified duration check - in reality, this would track condition states over time
        # For demo purposes, assume 70% chance that duration requirement is met
        import random
        return random.random() < 0.7
    
    def _is_in_cooldown(self, rule: AlertRule) -> bool:
        """Check if alert rule is in cooldown period"""
        if not rule.last_triggered:
            return False
        
        cooldown_period = timedelta(minutes=rule.cooldown_time)
        return datetime.now() - rule.last_triggered < cooldown_period
    
    def _get_active_alert_for_rule(self, rule_id: str) -> Optional[Alert]:
        """Get active alert for a specific rule"""
        for alert in self.active_alerts.values():
            if alert.rule_id == rule_id and alert.status == 'active':
                return alert
        return None
    
    async def _create_alert(self, rule: AlertRule, metrics: Dict[str, Any]) -> Alert:
        """Create a new alert"""
        alert_id = str(uuid.uuid4())
        
        # Generate alert message
        condition = rule.condition
        metric_name = condition.get("metric")
        current_value = metrics.get(metric_name, "unknown")
        threshold = condition.get("threshold")
        
        if isinstance(current_value, (int, float)):
            if metric_name in ['automation_success_rate']:
                message = f"{rule.description}. Current value: {current_value:.1%} (threshold: {threshold:.1%})"
            elif '%' in str(threshold) or 'usage' in metric_name or 'score' in metric_name:
                message = f"{rule.description}. Current value: {current_value:.1f}% (threshold: {threshold}%)"
            else:
                message = f"{rule.description}. Current value: {current_value:.4f} (threshold: {threshold})"
        else:
            message = f"{rule.description}. Current value: {current_value} (threshold: {threshold})"
        
        alert = Alert(
            alert_id=alert_id,
            rule_id=rule.rule_id,
            title=rule.name,
            message=message,
            severity=rule.severity,
            status='active',
            source_data=metrics.copy(),
            created_at=datetime.now()
        )
        
        return alert
    
    async def _trigger_alert(self, alert: Alert):
        """Trigger a new alert"""
        try:
            # Add to active alerts
            self.active_alerts[alert.alert_id] = alert
            
            # Update rule trigger info
            rule = self.alert_rules[alert.rule_id]
            rule.last_triggered = datetime.now()
            rule.trigger_count += 1
            
            # Send notifications
            await self._send_notifications(alert)
            
            # Log alert
            logger.warning(f"Alert triggered: {alert.title} - {alert.message}")
            
            # Add to history
            self.alert_history.append(alert)
            
        except Exception as e:
            logger.error(f"Error triggering alert {alert.alert_id}: {e}")
    
    async def _update_existing_alert(self, alert: Alert, metrics: Dict[str, Any]):
        """Update an existing alert with new data"""
        try:
            # Update source data
            alert.source_data.update(metrics)
            
            # Check if we should send update notification
            time_since_created = (datetime.now() - alert.created_at).total_seconds()
            
            # Send update notification every 30 minutes for critical alerts
            if (alert.severity == 'critical' and 
                time_since_created > 1800 and  # More than 30 minutes
                time_since_created % 1800 < 60):  # Close to 30-minute mark
                
                await self._send_notifications(alert, notification_type="update")
            
        except Exception as e:
            logger.error(f"Error updating alert {alert.alert_id}: {e}")
    
    async def _send_notifications(self, alert: Alert, notification_type: str = "new"):
        """Send alert notifications to configured channels"""
        try:
            rule = self.alert_rules[alert.rule_id]
            
            for channel_name in rule.channels:
                if channel_name in self.notification_channels:
                    channel = self.notification_channels[channel_name]
                    
                    if channel.is_active:
                        success = await self._send_to_channel(alert, channel, notification_type)
                        
                        # Record notification attempt
                        notification_record = {
                            "timestamp": datetime.now().isoformat(),
                            "channel": channel_name,
                            "type": notification_type,
                            "success": success
                        }
                        alert.notification_history.append(notification_record)
            
        except Exception as e:
            logger.error(f"Error sending notifications for alert {alert.alert_id}: {e}")
    
    async def _send_to_channel(self, alert: Alert, channel: NotificationChannel, 
                             notification_type: str) -> bool:
        """Send alert to specific notification channel"""
        try:
            if channel.channel_type == "email":
                return await self._send_email_notification(alert, channel, notification_type)
            elif channel.channel_type == "slack":
                return await self._send_slack_notification(alert, channel, notification_type)
            elif channel.channel_type == "webhook":
                return await self._send_webhook_notification(alert, channel, notification_type)
            elif channel.channel_type == "dashboard":
                return await self._send_dashboard_notification(alert, channel, notification_type)
            else:
                logger.warning(f"Unknown channel type: {channel.channel_type}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending to channel {channel.channel_id}: {e}")
            return False
    
    async def _send_email_notification(self, alert: Alert, channel: NotificationChannel,
                                     notification_type: str) -> bool:
        """Send email notification"""
        try:
            config = channel.config
            
            # Create email message
            msg = MimeMultipart()
            msg['From'] = config['from_email']
            msg['To'] = ', '.join(config['to_emails'])
            msg['Subject'] = f"[{alert.severity.upper()}] {alert.title}"
            
            # Email body
            body = f"""
Alert Details:
- Title: {alert.title}
- Severity: {alert.severity.upper()}
- Status: {alert.status}
- Created: {alert.created_at.strftime('%Y-%m-%d %H:%M:%S')}
- Message: {alert.message}

Alert ID: {alert.alert_id}
Rule ID: {alert.rule_id}

This is an automated alert from Azure AI Cloud Optimizer.
            """
            
            msg.attach(MimeText(body, 'plain'))
            
            # Send email
            server = smtplib.SMTP(config['smtp_server'], config['smtp_port'])
            server.starttls()
            server.login(config['username'], config['password'])
            server.send_message(msg)
            server.quit()
            
            logger.info(f"Email notification sent for alert {alert.alert_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error sending email notification: {e}")
            return False
    
    async def _send_slack_notification(self, alert: Alert, channel: NotificationChannel,
                                     notification_type: str) -> bool:
        """Send Slack notification"""
        try:
            config = channel.config
            client = WebClient(token=config['bot_token'])
            
            # Determine color based on severity
            color_map = {
                'info': '#36a64f',
                'warning': '#ff9900',
                'error': '#ff6600',
                'critical': '#ff0000'
            }
            
            color = color_map.get(alert.severity, '#36a64f')
            
            # Create Slack message
            blocks = [
                {
                    "type": "header",
                    "text": {
                        "type": "plain_text",
                        "text": f"🚨 {alert.title}"
                    }
                },
                {
                    "type": "section",
                    "fields": [
                        {
                            "type": "mrkdwn",
                            "text": f"*Severity:* {alert.severity.upper()}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Status:* {alert.status}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Created:* {alert.created_at.strftime('%Y-%m-%d %H:%M:%S')}"
                        },
                        {
                            "type": "mrkdwn",
                            "text": f"*Alert ID:* {alert.alert_id[:8]}..."
                        }
                    ]
                },
                {
                    "type": "section",
                    "text": {
                        "type": "mrkdwn",
                        "text": f"*Message:* {alert.message}"
                    }
                }
            ]
            
            response = client.chat_postMessage(
                channel=config['channel'],
                username=config['username'],
                blocks=blocks,
                attachments=[{
                    "color": color,
                    "text": ""
                }]
            )
            
            logger.info(f"Slack notification sent for alert {alert.alert_id}")
            return True
            
        except SlackApiError as e:
            logger.error(f"Error sending Slack notification: {e}")
            return False
    
    async def _send_webhook_notification(self, alert: Alert, channel: NotificationChannel,
                                       notification_type: str) -> bool:
        """Send webhook notification"""
        try:
            config = channel.config
            
            # Prepare payload
            payload = {
                "alert_id": alert.alert_id,
                "rule_id": alert.rule_id,
                "title": alert.title,
                "message": alert.message,
                "severity": alert.severity,
                "status": alert.status,
                "created_at": alert.created_at.isoformat(),
                "notification_type": notification_type,
                "source_data": alert.source_data
            }
            
            # Send webhook
            response = requests.post(
                config['url'],
                json=payload,
                headers=config.get('headers', {}),
                timeout=30
            )
            
            if response.status_code == 200:
                logger.info(f"Webhook notification sent for alert {alert.alert_id}")
                return True
            else:
                logger.error(f"Webhook notification failed with status {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"Error sending webhook notification: {e}")
            return False
    
    async def _send_dashboard_notification(self, alert: Alert, channel: NotificationChannel,
                                         notification_type: str) -> bool:
        """Send dashboard notification (always succeeds)"""
        # Dashboard notifications are handled by the real-time dashboard
        # This just confirms the notification was processed
        logger.debug(f"Dashboard notification processed for alert {alert.alert_id}")
        return True
    
    async def _process_escalations(self):
        """Process alert escalations"""
        try:
            current_time = datetime.now()
            
            for alert in self.active_alerts.values():
                if alert.status != 'active':
                    continue
                
                rule = self.alert_rules.get(alert.rule_id)
                if not rule:
                    continue
                
                # Check if alert needs escalation
                time_since_created = (current_time - alert.created_at).total_seconds() / 60  # minutes
                
                # Simple escalation logic - escalate every 15 minutes for critical, 30 for others
                escalation_interval = 15 if alert.severity == 'critical' else 30
                
                if (time_since_created > escalation_interval and 
                    time_since_created % escalation_interval < 1):  # Within 1 minute of escalation time
                    
                    await self._escalate_alert(alert)
            
        except Exception as e:
            logger.error(f"Error processing escalations: {e}")
    
    async def _escalate_alert(self, alert: Alert):
        """Escalate an alert"""
        try:
            alert.escalation_level += 1
            alert.status = 'escalated'
            
            # Send escalation notification
            await self._send_notifications(alert, notification_type="escalation")
            
            logger.warning(f"Alert escalated: {alert.title} (Level {alert.escalation_level})")
            
        except Exception as e:
            logger.error(f"Error escalating alert {alert.alert_id}: {e}")
    
    async def acknowledge_alert(self, alert_id: str, acknowledged_by: str = "system") -> bool:
        """Acknowledge an alert"""
        try:
            if alert_id in self.active_alerts:
                alert = self.active_alerts[alert_id]
                alert.status = 'acknowledged'
                alert.acknowledged_at = datetime.now()
                alert.acknowledged_by = acknowledged_by
                
                logger.info(f"Alert acknowledged: {alert.title} by {acknowledged_by}")
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error acknowledging alert {alert_id}: {e}")
            return False
    
    async def _resolve_alert(self, alert_id: str, resolution_reason: str = ""):
        """Resolve an alert"""
        try:
            if alert_id in self.active_alerts:
                alert = self.active_alerts[alert_id]
                alert.status = 'resolved'
                alert.resolved_at = datetime.now()
                
                # Move to history
                del self.active_alerts[alert_id]
                
                logger.info(f"Alert resolved: {alert.title} - {resolution_reason}")
                
        except Exception as e:
            logger.error(f"Error resolving alert {alert_id}: {e}")
    
    async def _cleanup_old_alerts(self):
        """Clean up old resolved alerts"""
        try:
            # Remove alerts older than 24 hours from history
            cutoff_time = datetime.now() - timedelta(hours=24)
            self.alert_history = [
                alert for alert in self.alert_history 
                if alert.created_at > cutoff_time
            ]
            
        except Exception as e:
            logger.error(f"Error cleaning up old alerts: {e}")
    
    async def _update_alert_patterns(self):
        """Update ML patterns for intelligent alerting"""
        # Placeholder for ML-based alert pattern learning
        # This would analyze false positives, alert frequencies, etc.
        pass
    
    def get_alert_status(self) -> Dict[str, Any]:
        """Get comprehensive alert system status"""
        try:
            active_by_severity = {}
            for alert in self.active_alerts.values():
                severity = alert.severity
                active_by_severity[severity] = active_by_severity.get(severity, 0) + 1
            
            return {
                "alert_engine_status": {
                    "is_running": self.is_running,
                    "active_rules": len([r for r in self.alert_rules.values() if r.is_active]),
                    "total_rules": len(self.alert_rules),
                    "active_alerts": len(self.active_alerts),
                    "alerts_today": len([a for a in self.alert_history if a.created_at.date() == datetime.now().date()])
                },
                "active_alerts_by_severity": active_by_severity,
                "notification_channels": {
                    name: {"active": channel.is_active, "type": channel.channel_type}
                    for name, channel in self.notification_channels.items()
                },
                "recent_alerts": [
                    {
                        "alert_id": alert.alert_id,
                        "title": alert.title,
                        "severity": alert.severity,
                        "status": alert.status,
                        "created_at": alert.created_at.isoformat()
                    }
                    for alert in list(self.active_alerts.values())[-5:]
                ]
            }
            
        except Exception as e:
            logger.error(f"Error getting alert status: {e}")
            return {"error": str(e)}


# Global alert engine instance
alert_engine: Optional[AlertEngine] = None

def get_alert_engine() -> AlertEngine:
    """Get global alert engine instance"""
    global alert_engine
    if alert_engine is None:
        alert_engine = AlertEngine()
    return alert_engine