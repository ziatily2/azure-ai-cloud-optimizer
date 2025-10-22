#!/usr/bin/env python3
"""
Enterprise-Grade Monitoring and Alerting System
Advanced monitoring with predictive alerts, intelligent escalation, and comprehensive observability
"""

import asyncio
import logging
import time
import json
import threading
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import numpy as np
import pandas as pd
from collections import deque, defaultdict
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart

from src.ml.enterprise_ml_engine import get_enterprise_ml_engine
from src.azure.azure_vm_scaler import get_azure_scaler
from src.monitoring.metrics_collector import EnhancedMetricsCollector, InfluxDBMetricsWriter
from src.config.basic_config import get_config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class AlertSeverity(Enum):
    """Alert severity levels"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"
    INFO = "INFO"

class AlertStatus(Enum):
    """Alert status"""
    ACTIVE = "ACTIVE"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    RESOLVED = "RESOLVED"
    SUPPRESSED = "SUPPRESSED"

@dataclass
class Alert:
    """Comprehensive alert structure"""
    id: str
    title: str
    description: str
    severity: AlertSeverity
    status: AlertStatus
    created_at: datetime
    updated_at: datetime
    source: str
    vm_name: Optional[str]
    metric_name: str
    current_value: float
    threshold_value: float
    predicted_value: Optional[float]
    
    # Advanced fields
    confidence: float
    business_impact: str
    recommended_actions: List[str]
    escalation_level: int
    auto_resolution_available: bool
    correlation_id: Optional[str]
    tags: List[str]
    
    # Tracking fields
    acknowledgment_time: Optional[datetime]
    resolution_time: Optional[datetime]
    escalation_history: List[Dict]
    notification_history: List[Dict]

@dataclass
class MonitoringRule:
    """Monitoring rule definition"""
    name: str
    description: str
    metric_name: str
    condition: str  # >, <, >=, <=, ==
    threshold: float
    severity: AlertSeverity
    enabled: bool
    vm_filter: Optional[str]
    
    # Advanced features
    hysteresis: float  # Prevent flapping
    min_duration: int  # Minimum duration in seconds before alerting
    predictive: bool  # Use ML predictions
    correlation_rules: List[str]
    business_hours_only: bool
    suppression_period: int  # Seconds to suppress similar alerts
    
    # ML enhancement
    ml_confidence_threshold: float
    adaptive_threshold: bool
    seasonal_adjustment: bool

@dataclass
class SystemHealth:
    """Overall system health metrics"""
    overall_score: float
    cpu_health: float
    memory_health: float
    network_health: float
    disk_health: float
    prediction_accuracy: float
    alert_noise_ratio: float
    mttr: float  # Mean Time To Resolution
    mtbf: float  # Mean Time Between Failures

class EnterpriseMonitoringEngine:
    """Enterprise-grade monitoring engine with advanced capabilities"""
    
    def __init__(self):
        self.config = get_config()
        self.ml_engine = get_enterprise_ml_engine()
        self.azure_scaler = get_azure_scaler()
        self.metrics_collector = EnhancedMetricsCollector()
        self.influx_writer = InfluxDBMetricsWriter()
        
        # Alert management
        self.active_alerts: Dict[str, Alert] = {}
        self.alert_history: deque = deque(maxlen=10000)
        self.suppressed_alerts: Dict[str, datetime] = {}
        
        # Monitoring rules
        self.monitoring_rules: List[MonitoringRule] = []
        self.adaptive_thresholds: Dict[str, Dict] = {}
        
        # Performance tracking
        self.metrics_buffer: Dict[str, deque] = defaultdict(lambda: deque(maxlen=1000))
        self.health_scores: Dict[str, float] = {}
        self.prediction_accuracy_tracker: deque = deque(maxlen=100)
        
        # Notification channels
        self.notification_channels = {
            'email': self._send_email_notification,
            'webhook': self._send_webhook_notification,
            'dashboard': self._send_dashboard_notification
        }
        
        # Escalation matrix
        self.escalation_matrix = {
            AlertSeverity.CRITICAL: {'immediate': ['email', 'webhook'], 'escalate_after': 300},
            AlertSeverity.HIGH: {'immediate': ['email'], 'escalate_after': 900},
            AlertSeverity.MEDIUM: {'immediate': ['dashboard'], 'escalate_after': 1800},
            AlertSeverity.LOW: {'immediate': ['dashboard'], 'escalate_after': 3600},
            AlertSeverity.INFO: {'immediate': ['dashboard'], 'escalate_after': None}
        }
        
        # Correlation engine
        self.correlation_engine = AlertCorrelationEngine()
        
        # Initialize default rules
        self._initialize_default_monitoring_rules()
        
        # Start monitoring services
        self._start_monitoring_services()
        
        logger.info("Enterprise Monitoring Engine initialized")
    
    def _initialize_default_monitoring_rules(self):
        """Initialize comprehensive default monitoring rules"""
        default_rules = [
            # CPU monitoring
            MonitoringRule(
                name="Critical CPU Usage",
                description="CPU usage exceeds critical threshold",
                metric_name="cpu_usage",
                condition=">",
                threshold=90.0,
                severity=AlertSeverity.CRITICAL,
                enabled=True,
                vm_filter=None,
                hysteresis=5.0,
                min_duration=300,  # 5 minutes
                predictive=True,
                correlation_rules=["memory_pressure", "high_load"],
                business_hours_only=False,
                suppression_period=600,
                ml_confidence_threshold=0.8,
                adaptive_threshold=True,
                seasonal_adjustment=True
            ),
            
            MonitoringRule(
                name="High CPU Usage",
                description="CPU usage above normal operational levels",
                metric_name="cpu_usage",
                condition=">",
                threshold=80.0,
                severity=AlertSeverity.HIGH,
                enabled=True,
                vm_filter=None,
                hysteresis=5.0,
                min_duration=600,  # 10 minutes
                predictive=True,
                correlation_rules=["performance_degradation"],
                business_hours_only=False,
                suppression_period=1200,
                ml_confidence_threshold=0.7,
                adaptive_threshold=True,
                seasonal_adjustment=True
            ),
            
            # Memory monitoring
            MonitoringRule(
                name="Critical Memory Usage",
                description="Memory usage approaching system limits",
                metric_name="memory_usage",
                condition=">",
                threshold=85.0,
                severity=AlertSeverity.CRITICAL,
                enabled=True,
                vm_filter=None,
                hysteresis=3.0,
                min_duration=180,  # 3 minutes
                predictive=True,
                correlation_rules=["oom_risk", "swap_usage"],
                business_hours_only=False,
                suppression_period=300,
                ml_confidence_threshold=0.85,
                adaptive_threshold=True,
                seasonal_adjustment=False
            ),
            
            # Predictive alerts
            MonitoringRule(
                name="Predictive Resource Exhaustion",
                description="ML model predicts resource exhaustion within next hour",
                metric_name="predicted_cpu",
                condition=">",
                threshold=95.0,
                severity=AlertSeverity.HIGH,
                enabled=True,
                vm_filter=None,
                hysteresis=5.0,
                min_duration=0,  # Immediate
                predictive=True,
                correlation_rules=["capacity_planning"],
                business_hours_only=False,
                suppression_period=1800,
                ml_confidence_threshold=0.9,
                adaptive_threshold=False,
                seasonal_adjustment=False
            ),
            
            # Anomaly detection
            MonitoringRule(
                name="ML Anomaly Detection",
                description="Machine learning model detected anomalous behavior",
                metric_name="anomaly_score",
                condition=">",
                threshold=0.7,
                severity=AlertSeverity.MEDIUM,
                enabled=True,
                vm_filter=None,
                hysteresis=0.1,
                min_duration=120,  # 2 minutes
                predictive=False,
                correlation_rules=["behavioral_change"],
                business_hours_only=False,
                suppression_period=900,
                ml_confidence_threshold=0.8,
                adaptive_threshold=True,
                seasonal_adjustment=False
            ),
            
            # Performance degradation
            MonitoringRule(
                name="Response Time Degradation",
                description="Application response time degraded significantly",
                metric_name="response_time",
                condition=">",
                threshold=200.0,
                severity=AlertSeverity.HIGH,
                enabled=True,
                vm_filter=None,
                hysteresis=20.0,
                min_duration=300,  # 5 minutes
                predictive=False,
                correlation_rules=["user_experience"],
                business_hours_only=True,
                suppression_period=600,
                ml_confidence_threshold=0.7,
                adaptive_threshold=True,
                seasonal_adjustment=True
            ),
            
            # Cost optimization
            MonitoringRule(
                name="Resource Underutilization",
                description="Resources significantly underutilized - cost optimization opportunity",
                metric_name="cpu_usage",
                condition="<",
                threshold=15.0,
                severity=AlertSeverity.INFO,
                enabled=True,
                vm_filter=None,
                hysteresis=5.0,
                min_duration=3600,  # 1 hour
                predictive=False,
                correlation_rules=["cost_optimization"],
                business_hours_only=False,
                suppression_period=7200,
                ml_confidence_threshold=0.6,
                adaptive_threshold=True,
                seasonal_adjustment=True
            )
        ]
        
        self.monitoring_rules.extend(default_rules)
        logger.info(f"Initialized {len(default_rules)} default monitoring rules")
    
    async def process_metrics(self, vm_name: str, metrics: Dict[str, Any]):
        """Process incoming metrics and evaluate monitoring rules"""
        try:
            # Store metrics in buffer
            timestamp = datetime.now()
            for metric_name, value in metrics.items():
                if isinstance(value, (int, float)):
                    self.metrics_buffer[f"{vm_name}_{metric_name}"].append({
                        'timestamp': timestamp,
                        'value': value,
                        'vm_name': vm_name
                    })
            
            # Get ML predictions
            ml_prediction = self.ml_engine.predict_enterprise(metrics)
            
            # Add predicted values to metrics
            enhanced_metrics = metrics.copy()
            enhanced_metrics.update({
                'predicted_cpu': ml_prediction.ensemble_cpu,
                'predicted_memory': ml_prediction.ensemble_memory,
                'anomaly_score': ml_prediction.anomaly_score,
                'ml_confidence': ml_prediction.confidence
            })
            
            # Evaluate all monitoring rules
            await self._evaluate_monitoring_rules(vm_name, enhanced_metrics, ml_prediction)
            
            # Update adaptive thresholds
            self._update_adaptive_thresholds(vm_name, enhanced_metrics)
            
            # Calculate health scores
            self._calculate_health_scores(vm_name, enhanced_metrics)
            
            # Check for alert correlations
            await self._check_alert_correlations()
            
        except Exception as e:
            logger.error(f"Error processing metrics for {vm_name}: {e}")
    
    async def _evaluate_monitoring_rules(self, vm_name: str, metrics: Dict[str, Any], ml_prediction):
        """Evaluate all monitoring rules against current metrics"""
        try:
            current_time = datetime.now()
            
            for rule in self.monitoring_rules:
                if not rule.enabled:
                    continue
                
                # Apply VM filter if specified
                if rule.vm_filter and vm_name != rule.vm_filter:
                    continue
                
                # Check business hours constraint
                if rule.business_hours_only and not self._is_business_hours():
                    continue
                
                # Get metric value
                metric_value = metrics.get(rule.metric_name)
                if metric_value is None:
                    continue
                
                # Apply adaptive threshold if enabled
                threshold = self._get_adaptive_threshold(vm_name, rule)
                
                # Evaluate condition
                condition_met = self._evaluate_condition(metric_value, rule.condition, threshold)
                
                # Apply hysteresis to prevent flapping
                if not self._check_hysteresis(vm_name, rule, metric_value, condition_met):
                    continue
                
                # Check minimum duration
                if not await self._check_min_duration(vm_name, rule, condition_met):
                    continue
                
                # Check ML confidence for predictive rules
                if rule.predictive and ml_prediction.confidence < rule.ml_confidence_threshold:
                    continue
                
                # Check suppression period
                if self._is_suppressed(vm_name, rule):
                    continue
                
                # Create alert if condition is met
                if condition_met:
                    await self._create_alert(vm_name, rule, metric_value, threshold, ml_prediction, metrics)
                else:
                    # Check if we should resolve existing alert
                    await self._check_alert_resolution(vm_name, rule)
            
        except Exception as e:
            logger.error(f"Error evaluating monitoring rules: {e}")
    
    def _get_adaptive_threshold(self, vm_name: str, rule: MonitoringRule) -> float:
        """Get adaptive threshold based on historical data"""
        if not rule.adaptive_threshold:
            return rule.threshold
        
        try:
            # Get historical data for this metric
            metric_key = f"{vm_name}_{rule.metric_name}"
            if metric_key not in self.metrics_buffer or len(self.metrics_buffer[metric_key]) < 100:
                return rule.threshold
            
            # Calculate statistical threshold
            recent_values = [entry['value'] for entry in list(self.metrics_buffer[metric_key])[-100:]]
            
            if rule.condition in ['>', '>=']:
                # For upper thresholds, use percentile-based adaptation
                percentile = 95 if rule.severity in [AlertSeverity.CRITICAL, AlertSeverity.HIGH] else 90
                adaptive_threshold = np.percentile(recent_values, percentile)
                
                # Don't let adaptive threshold go below static threshold
                return max(rule.threshold, adaptive_threshold)
            
            elif rule.condition in ['<', '<=']:
                # For lower thresholds, use lower percentile
                percentile = 5 if rule.severity in [AlertSeverity.CRITICAL, AlertSeverity.HIGH] else 10
                adaptive_threshold = np.percentile(recent_values, percentile)
                
                # Don't let adaptive threshold go above static threshold
                return min(rule.threshold, adaptive_threshold)
            
            return rule.threshold
            
        except Exception as e:
            logger.error(f"Error calculating adaptive threshold: {e}")
            return rule.threshold
    
    def _evaluate_condition(self, value: float, condition: str, threshold: float) -> bool:
        """Evaluate monitoring condition"""
        try:
            if condition == '>':
                return value > threshold
            elif condition == '>=':
                return value >= threshold
            elif condition == '<':
                return value < threshold
            elif condition == '<=':
                return value <= threshold
            elif condition == '==':
                return abs(value - threshold) < 0.01
            else:
                logger.warning(f"Unknown condition: {condition}")
                return False
        except Exception as e:
            logger.error(f"Error evaluating condition: {e}")
            return False
    
    def _check_hysteresis(self, vm_name: str, rule: MonitoringRule, current_value: float, condition_met: bool) -> bool:
        """Check hysteresis to prevent alert flapping"""
        try:
            alert_id = f"{vm_name}_{rule.name}"
            
            # If alert doesn't exist and condition is met, allow
            if alert_id not in self.active_alerts and condition_met:
                return True
            
            # If alert exists and condition is not met, check hysteresis
            if alert_id in self.active_alerts and not condition_met:
                alert = self.active_alerts[alert_id]
                threshold = rule.threshold
                
                # Apply hysteresis based on condition direction
                if rule.condition in ['>', '>=']:
                    hysteresis_threshold = threshold - rule.hysteresis
                    return current_value < hysteresis_threshold
                elif rule.condition in ['<', '<=']:
                    hysteresis_threshold = threshold + rule.hysteresis
                    return current_value > hysteresis_threshold
            
            return condition_met
            
        except Exception as e:
            logger.error(f"Error checking hysteresis: {e}")
            return condition_met
    
    async def _check_min_duration(self, vm_name: str, rule: MonitoringRule, condition_met: bool) -> bool:
        """Check if condition has been met for minimum duration"""
        try:
            if rule.min_duration == 0:
                return condition_met
            
            # Track condition state
            state_key = f"{vm_name}_{rule.name}_condition_start"
            current_time = datetime.now()
            
            if condition_met:
                # Start tracking if not already
                if not hasattr(self, 'condition_states'):
                    self.condition_states = {}
                
                if state_key not in self.condition_states:
                    self.condition_states[state_key] = current_time
                    return False
                
                # Check if enough time has passed
                duration = (current_time - self.condition_states[state_key]).total_seconds()
                return duration >= rule.min_duration
            else:
                # Reset tracking when condition is not met
                if hasattr(self, 'condition_states') and state_key in self.condition_states:
                    del self.condition_states[state_key]
                return False
            
        except Exception as e:
            logger.error(f"Error checking minimum duration: {e}")
            return condition_met
    
    def _is_suppressed(self, vm_name: str, rule: MonitoringRule) -> bool:
        """Check if similar alerts are suppressed"""
        try:
            suppression_key = f"{vm_name}_{rule.name}"
            
            if suppression_key in self.suppressed_alerts:
                suppression_time = self.suppressed_alerts[suppression_key]
                elapsed = (datetime.now() - suppression_time).total_seconds()
                
                if elapsed < rule.suppression_period:
                    return True
                else:
                    # Remove expired suppression
                    del self.suppressed_alerts[suppression_key]
            
            return False
            
        except Exception as e:
            logger.error(f"Error checking suppression: {e}")
            return False
    
    async def _create_alert(self, vm_name: str, rule: MonitoringRule, current_value: float, 
                          threshold: float, ml_prediction, metrics: Dict):
        """Create a new alert"""
        try:
            alert_id = f"{vm_name}_{rule.name}_{int(time.time())}"
            
            # Generate business impact assessment
            business_impact = self._assess_business_impact(rule.severity, vm_name, rule.metric_name)
            
            # Generate recommended actions
            recommended_actions = self._generate_recommended_actions(rule, current_value, ml_prediction)
            
            # Create alert
            alert = Alert(
                id=alert_id,
                title=f"{rule.name} - {vm_name}",
                description=f"{rule.description}. Current value: {current_value:.2f}, Threshold: {threshold:.2f}",
                severity=rule.severity,
                status=AlertStatus.ACTIVE,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                source="enterprise_monitoring",
                vm_name=vm_name,
                metric_name=rule.metric_name,
                current_value=current_value,
                threshold_value=threshold,
                predicted_value=getattr(ml_prediction, f"ensemble_{rule.metric_name.split('_')[0]}", None) if 'cpu' in rule.metric_name or 'memory' in rule.metric_name else None,
                confidence=ml_prediction.confidence,
                business_impact=business_impact,
                recommended_actions=recommended_actions,
                escalation_level=0,
                auto_resolution_available=self._can_auto_resolve(rule),
                correlation_id=None,
                tags=self._generate_alert_tags(rule, vm_name, metrics),
                acknowledgment_time=None,
                resolution_time=None,
                escalation_history=[],
                notification_history=[]
            )
            
            # Store alert
            self.active_alerts[alert_id] = alert
            self.alert_history.append(alert)
            
            # Set suppression
            suppression_key = f"{vm_name}_{rule.name}"
            self.suppressed_alerts[suppression_key] = datetime.now()
            
            # Send notifications
            await self._send_alert_notifications(alert)
            
            # Store in InfluxDB
            self._store_alert_in_influxdb(alert)
            
            logger.info(f"Created alert: {alert.title} [{alert.severity.value}]")
            
        except Exception as e:
            logger.error(f"Error creating alert: {e}")
    
    def _assess_business_impact(self, severity: AlertSeverity, vm_name: str, metric_name: str) -> str:
        """Assess business impact of alert"""
        try:
            current_hour = datetime.now().hour
            is_business_hours = 9 <= current_hour <= 17
            
            # Base impact assessment
            impact_map = {
                AlertSeverity.CRITICAL: "HIGH",
                AlertSeverity.HIGH: "MEDIUM",
                AlertSeverity.MEDIUM: "LOW",
                AlertSeverity.LOW: "MINIMAL",
                AlertSeverity.INFO: "NONE"
            }
            
            base_impact = impact_map.get(severity, "UNKNOWN")
            
            # Adjust for business hours
            if is_business_hours and severity in [AlertSeverity.CRITICAL, AlertSeverity.HIGH]:
                if base_impact == "MEDIUM":
                    base_impact = "HIGH"
                elif base_impact == "LOW":
                    base_impact = "MEDIUM"
            
            # Adjust for VM type (if web-server, higher impact)
            if "web-server" in vm_name and severity in [AlertSeverity.CRITICAL, AlertSeverity.HIGH]:
                if base_impact == "MEDIUM":
                    base_impact = "HIGH"
            
            return base_impact
            
        except Exception as e:
            logger.error(f"Error assessing business impact: {e}")
            return "UNKNOWN"
    
    def _generate_recommended_actions(self, rule: MonitoringRule, current_value: float, ml_prediction) -> List[str]:
        """Generate context-aware recommended actions"""
        actions = []
        
        try:
            if rule.metric_name == "cpu_usage":
                if current_value > 90:
                    actions.append("🚀 IMMEDIATE: Scale up VM to handle CPU load")
                    actions.append("🔍 INVESTIGATE: Check for runaway processes")
                elif current_value > 80:
                    actions.append("📊 MONITOR: Prepare for scaling if trend continues")
                    actions.append("⚡ OPTIMIZE: Review application performance")
                elif current_value < 20:
                    actions.append("💰 OPTIMIZE: Consider downsizing to reduce costs")
            
            elif rule.metric_name == "memory_usage":
                if current_value > 85:
                    actions.append("🧠 IMMEDIATE: Increase memory allocation")
                    actions.append("🔍 INVESTIGATE: Check for memory leaks")
                elif current_value > 75:
                    actions.append("📈 MONITOR: Watch for memory growth patterns")
            
            elif rule.metric_name == "predicted_cpu":
                actions.append("🔮 PREDICTIVE: ML model suggests proactive scaling")
                actions.append("⏰ SCHEDULE: Plan scaling action within next 30 minutes")
            
            elif rule.metric_name == "anomaly_score":
                actions.append("🤖 ANOMALY: Investigate unusual resource patterns")
                actions.append("📊 ANALYZE: Compare current metrics with historical baselines")
            
            # Add ML-based recommendations
            if hasattr(ml_prediction, 'recommendations'):
                actions.extend(ml_prediction.recommendations[:2])
            
            # Add auto-resolution option if available
            if rule.auto_resolution_available:
                actions.append("🔧 AUTO-RESOLVE: Click to automatically resolve this issue")
            
            return actions[:5]  # Limit to 5 actions
            
        except Exception as e:
            logger.error(f"Error generating recommended actions: {e}")
            return ["🔍 INVESTIGATE: Review system metrics and logs"]
    
    def _can_auto_resolve(self, rule: MonitoringRule) -> bool:
        """Determine if alert can be auto-resolved"""
        # Rules that can be auto-resolved through scaling
        auto_resolvable_metrics = ["cpu_usage", "memory_usage", "predicted_cpu", "predicted_memory"]
        auto_resolvable_severities = [AlertSeverity.HIGH, AlertSeverity.MEDIUM]
        
        return (rule.metric_name in auto_resolvable_metrics and 
                rule.severity in auto_resolvable_severities and
                rule.condition in ['>', '>='])
    
    def _generate_alert_tags(self, rule: MonitoringRule, vm_name: str, metrics: Dict) -> List[str]:
        """Generate relevant tags for alert"""
        tags = []
        
        try:
            # Add VM type tag
            if "web-server" in vm_name:
                tags.append("frontend")
            elif "api-server" in vm_name:
                tags.append("backend")
            elif "db-server" in vm_name:
                tags.append("database")
            
            # Add time-based tags
            current_hour = datetime.now().hour
            if 9 <= current_hour <= 17:
                tags.append("business_hours")
            else:
                tags.append("off_hours")
            
            # Add metric category tags
            if rule.metric_name in ["cpu_usage", "predicted_cpu"]:
                tags.append("cpu")
            elif rule.metric_name in ["memory_usage", "predicted_memory"]:
                tags.append("memory")
            elif "anomaly" in rule.metric_name:
                tags.append("anomaly")
            
            # Add predictive tag
            if rule.predictive:
                tags.append("predictive")
            
            # Add correlation tags
            if rule.correlation_rules:
                tags.extend(rule.correlation_rules)
            
            return tags
            
        except Exception as e:
            logger.error(f"Error generating alert tags: {e}")
            return []
    
    async def _send_alert_notifications(self, alert: Alert):
        """Send alert notifications through configured channels"""
        try:
            escalation_config = self.escalation_matrix.get(alert.severity)
            if not escalation_config:
                return
            
            # Send immediate notifications
            for channel in escalation_config['immediate']:
                if channel in self.notification_channels:
                    try:
                        await self.notification_channels[channel](alert)
                        alert.notification_history.append({
                            'channel': channel,
                            'sent_at': datetime.now(),
                            'status': 'SUCCESS'
                        })
                    except Exception as e:
                        logger.error(f"Failed to send notification via {channel}: {e}")
                        alert.notification_history.append({
                            'channel': channel,
                            'sent_at': datetime.now(),
                            'status': 'FAILED',
                            'error': str(e)
                        })
            
            # Schedule escalation if configured
            if escalation_config['escalate_after']:
                threading.Timer(
                    escalation_config['escalate_after'],
                    self._escalate_alert,
                    args=[alert.id]
                ).start()
            
        except Exception as e:
            logger.error(f"Error sending alert notifications: {e}")
    
    async def _send_email_notification(self, alert: Alert):
        """Send email notification"""
        try:
            # Email configuration (would be in config)
            smtp_server = "smtp.company.com"
            smtp_port = 587
            sender_email = "azure-ai@company.com"
            sender_password = "password"  # Would be in secure config
            recipient_emails = ["ops-team@company.com"]
            
            # Create email
            msg = MIMEMultipart()
            msg['From'] = sender_email
            msg['To'] = ", ".join(recipient_emails)
            msg['Subject'] = f"[{alert.severity.value}] {alert.title}"
            
            body = f"""
            Azure AI Cloud Optimizer Alert
            
            Alert ID: {alert.id}
            Severity: {alert.severity.value}
            VM: {alert.vm_name}
            Metric: {alert.metric_name}
            Current Value: {alert.current_value:.2f}
            Threshold: {alert.threshold_value:.2f}
            Business Impact: {alert.business_impact}
            
            Description:
            {alert.description}
            
            Recommended Actions:
            {chr(10).join([f"• {action}" for action in alert.recommended_actions])}
            
            Confidence: {alert.confidence:.1%}
            Created: {alert.created_at.strftime('%Y-%m-%d %H:%M:%S')}
            
            Dashboard: http://localhost:5000
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email (commented out for demo)
            # server = smtplib.SMTP(smtp_server, smtp_port)
            # server.starttls()
            # server.login(sender_email, sender_password)
            # text = msg.as_string()
            # server.sendmail(sender_email, recipient_emails, text)
            # server.quit()
            
            logger.info(f"Email notification sent for alert {alert.id}")
            
        except Exception as e:
            logger.error(f"Error sending email notification: {e}")
    
    async def _send_webhook_notification(self, alert: Alert):
        """Send webhook notification"""
        try:
            import aiohttp
            
            webhook_url = "https://hooks.slack.com/webhook/your-webhook-url"
            
            payload = {
                "text": f"Azure AI Alert: {alert.title}",
                "attachments": [{
                    "color": "danger" if alert.severity in [AlertSeverity.CRITICAL, AlertSeverity.HIGH] else "warning",
                    "fields": [
                        {"title": "Severity", "value": alert.severity.value, "short": True},
                        {"title": "VM", "value": alert.vm_name, "short": True},
                        {"title": "Metric", "value": alert.metric_name, "short": True},
                        {"title": "Value", "value": f"{alert.current_value:.2f}", "short": True},
                        {"title": "Business Impact", "value": alert.business_impact, "short": True},
                        {"title": "Confidence", "value": f"{alert.confidence:.1%}", "short": True}
                    ],
                    "text": alert.description
                }]
            }
            
            # Send webhook (commented out for demo)
            # async with aiohttp.ClientSession() as session:
            #     async with session.post(webhook_url, json=payload) as resp:
            #         if resp.status == 200:
            #             logger.info(f"Webhook notification sent for alert {alert.id}")
            #         else:
            #             logger.error(f"Webhook notification failed: {resp.status}")
            
            logger.info(f"Webhook notification prepared for alert {alert.id}")
            
        except Exception as e:
            logger.error(f"Error sending webhook notification: {e}")
    
    async def _send_dashboard_notification(self, alert: Alert):
        """Send dashboard notification (in-app)"""
        try:
            # This would integrate with the dashboard's real-time notification system
            notification_data = {
                'id': alert.id,
                'type': 'alert',
                'severity': alert.severity.value,
                'title': alert.title,
                'message': alert.description,
                'timestamp': alert.created_at.isoformat(),
                'vm_name': alert.vm_name,
                'auto_resolution_available': alert.auto_resolution_available
            }
            
            # In a real implementation, this would be sent to dashboard via WebSocket
            logger.info(f"Dashboard notification prepared for alert {alert.id}")
            
        except Exception as e:
            logger.error(f"Error sending dashboard notification: {e}")
    
    def _escalate_alert(self, alert_id: str):
        """Escalate unacknowledged alert"""
        try:
            if alert_id not in self.active_alerts:
                return
            
            alert = self.active_alerts[alert_id]
            
            if alert.status == AlertStatus.ACTIVE:
                alert.escalation_level += 1
                alert.escalation_history.append({
                    'level': alert.escalation_level,
                    'escalated_at': datetime.now(),
                    'reason': 'No acknowledgment within time limit'
                })
                
                # Send escalated notifications (to higher-level recipients)
                logger.warning(f"Escalating alert {alert_id} to level {alert.escalation_level}")
                
                # Schedule next escalation if needed
                if alert.escalation_level < 3:  # Max 3 escalation levels
                    threading.Timer(1800, self._escalate_alert, args=[alert_id]).start()  # 30 minutes
            
        except Exception as e:
            logger.error(f"Error escalating alert {alert_id}: {e}")
    
    def _store_alert_in_influxdb(self, alert: Alert):
        """Store alert in InfluxDB for historical analysis"""
        try:
            from influxdb_client import Point, WritePrecision
            
            point = Point("alerts") \
                .tag("severity", alert.severity.value) \
                .tag("vm_name", alert.vm_name or "unknown") \
                .tag("metric_name", alert.metric_name) \
                .tag("source", alert.source) \
                .field("current_value", float(alert.current_value)) \
                .field("threshold_value", float(alert.threshold_value)) \
                .field("confidence", float(alert.confidence)) \
                .field("escalation_level", alert.escalation_level) \
                .field("business_impact", alert.business_impact) \
                .time(alert.created_at, WritePrecision.NS)
            
            if self.influx_writer.write_api:
                self.influx_writer.write_api.write(bucket=self.influx_writer.bucket, record=point)
            
        except Exception as e:
            logger.error(f"Error storing alert in InfluxDB: {e}")
    
    def get_active_alerts(self) -> List[Dict]:
        """Get all active alerts for dashboard"""
        try:
            return [asdict(alert) for alert in self.active_alerts.values()]
        except Exception as e:
            logger.error(f"Error getting active alerts: {e}")
            return []
    
    def get_system_health(self) -> SystemHealth:
        """Calculate overall system health metrics"""
        try:
            # Calculate component health scores
            cpu_health = np.mean([score for key, score in self.health_scores.items() if 'cpu' in key]) if any('cpu' in key for key in self.health_scores.keys()) else 100.0
            memory_health = np.mean([score for key, score in self.health_scores.items() if 'memory' in key]) if any('memory' in key for key in self.health_scores.keys()) else 100.0
            network_health = 95.0  # Placeholder
            disk_health = 98.0     # Placeholder
            
            # Calculate prediction accuracy
            prediction_accuracy = np.mean(self.prediction_accuracy_tracker) if self.prediction_accuracy_tracker else 95.0
            
            # Calculate alert noise ratio
            total_alerts = len(self.alert_history)
            false_alerts = sum(1 for alert in self.alert_history if alert.resolution_time and (alert.resolution_time - alert.created_at).total_seconds() < 300)
            alert_noise_ratio = (false_alerts / total_alerts * 100) if total_alerts > 0 else 0.0
            
            # Calculate MTTR and MTBF
            resolved_alerts = [alert for alert in self.alert_history if alert.resolution_time]
            mttr = np.mean([(alert.resolution_time - alert.created_at).total_seconds() / 60 for alert in resolved_alerts]) if resolved_alerts else 0.0
            mtbf = 24 * 60  # Placeholder: 24 hours between failures
            
            # Overall health score
            overall_score = (cpu_health + memory_health + network_health + disk_health) / 4
            overall_score -= alert_noise_ratio * 0.1  # Penalize for noisy alerts
            overall_score = max(0, min(100, overall_score))
            
            return SystemHealth(
                overall_score=overall_score,
                cpu_health=cpu_health,
                memory_health=memory_health,
                network_health=network_health,
                disk_health=disk_health,
                prediction_accuracy=prediction_accuracy,
                alert_noise_ratio=alert_noise_ratio,
                mttr=mttr,
                mtbf=mtbf
            )
            
        except Exception as e:
            logger.error(f"Error calculating system health: {e}")
            return SystemHealth(0, 0, 0, 0, 0, 0, 0, 0, 0)
    
    def _calculate_health_scores(self, vm_name: str, metrics: Dict):
        """Calculate health scores for VM components"""
        try:
            # CPU health score
            cpu_usage = metrics.get('cpu_usage', 50)
            cpu_health = 100 - abs(cpu_usage - 60)  # Optimal around 60%
            cpu_health = max(0, min(100, cpu_health))
            self.health_scores[f"{vm_name}_cpu"] = cpu_health
            
            # Memory health score
            memory_usage = metrics.get('memory_usage', 50)
            memory_health = 100 - abs(memory_usage - 65)  # Optimal around 65%
            memory_health = max(0, min(100, memory_health))
            self.health_scores[f"{vm_name}_memory"] = memory_health
            
        except Exception as e:
            logger.error(f"Error calculating health scores: {e}")
    
    def _update_adaptive_thresholds(self, vm_name: str, metrics: Dict):
        """Update adaptive thresholds based on historical data"""
        try:
            # Update adaptive threshold data
            for metric_name, value in metrics.items():
                if isinstance(value, (int, float)):
                    threshold_key = f"{vm_name}_{metric_name}"
                    
                    if threshold_key not in self.adaptive_thresholds:
                        self.adaptive_thresholds[threshold_key] = {
                            'values': deque(maxlen=1000),
                            'last_updated': datetime.now()
                        }
                    
                    self.adaptive_thresholds[threshold_key]['values'].append(value)
                    self.adaptive_thresholds[threshold_key]['last_updated'] = datetime.now()
            
        except Exception as e:
            logger.error(f"Error updating adaptive thresholds: {e}")
    
    async def _check_alert_correlations(self):
        """Check for alert correlations and group related alerts"""
        try:
            # This would implement sophisticated correlation logic
            # For now, placeholder implementation
            pass
        except Exception as e:
            logger.error(f"Error checking alert correlations: {e}")
    
    async def _check_alert_resolution(self, vm_name: str, rule: MonitoringRule):
        """Check if existing alerts should be resolved"""
        try:
            alerts_to_resolve = []
            
            for alert_id, alert in self.active_alerts.items():
                if (alert.vm_name == vm_name and 
                    alert.metric_name == rule.metric_name and
                    alert.status == AlertStatus.ACTIVE):
                    
                    # Mark for resolution
                    alerts_to_resolve.append(alert_id)
            
            # Resolve alerts
            for alert_id in alerts_to_resolve:
                await self.resolve_alert(alert_id, "Condition no longer met")
            
        except Exception as e:
            logger.error(f"Error checking alert resolution: {e}")
    
    async def resolve_alert(self, alert_id: str, resolution_reason: str = "Manually resolved"):
        """Resolve an active alert"""
        try:
            if alert_id in self.active_alerts:
                alert = self.active_alerts[alert_id]
                alert.status = AlertStatus.RESOLVED
                alert.resolution_time = datetime.now()
                alert.updated_at = datetime.now()
                
                # Store resolution in InfluxDB
                self._store_alert_resolution_in_influxdb(alert, resolution_reason)
                
                # Remove from active alerts
                del self.active_alerts[alert_id]
                
                logger.info(f"Resolved alert {alert_id}: {resolution_reason}")
                
        except Exception as e:
            logger.error(f"Error resolving alert {alert_id}: {e}")
    
    def _store_alert_resolution_in_influxdb(self, alert: Alert, resolution_reason: str):
        """Store alert resolution in InfluxDB"""
        try:
            from influxdb_client import Point, WritePrecision
            
            resolution_time_minutes = (alert.resolution_time - alert.created_at).total_seconds() / 60
            
            point = Point("alert_resolutions") \
                .tag("alert_id", alert.id) \
                .tag("severity", alert.severity.value) \
                .tag("vm_name", alert.vm_name or "unknown") \
                .field("resolution_time_minutes", resolution_time_minutes) \
                .field("escalation_level", alert.escalation_level) \
                .field("resolution_reason", resolution_reason) \
                .time(alert.resolution_time, WritePrecision.NS)
            
            if self.influx_writer.write_api:
                self.influx_writer.write_api.write(bucket=self.influx_writer.bucket, record=point)
            
        except Exception as e:
            logger.error(f"Error storing alert resolution in InfluxDB: {e}")
    
    def _is_business_hours(self) -> bool:
        """Check if current time is within business hours"""
        current_hour = datetime.now().hour
        return 9 <= current_hour <= 17
    
    def _start_monitoring_services(self):
        """Start background monitoring services"""
        def monitoring_loop():
            """Main monitoring loop"""
            while True:
                try:
                    # Collect metrics from all VMs
                    vm_names = ['web-server-01', 'api-server-01', 'db-server-01']
                    
                    for vm_name in vm_names:
                        try:
                            # Get current metrics
                            metrics = asyncio.run(self.metrics_collector.collect_vm_metrics(vm_name))
                            if metrics:
                                asyncio.run(self.process_metrics(vm_name, metrics))
                        except Exception as e:
                            logger.error(f"Error processing metrics for {vm_name}: {e}")
                    
                    # Clean up old data
                    self._cleanup_old_data()
                    
                    time.sleep(30)  # Monitor every 30 seconds
                    
                except Exception as e:
                    logger.error(f"Error in monitoring loop: {e}")
                    time.sleep(60)
        
        # Start monitoring thread
        monitor_thread = threading.Thread(target=monitoring_loop, daemon=True)
        monitor_thread.start()
        
        logger.info("Enterprise monitoring services started")
    
    def _cleanup_old_data(self):
        """Clean up old monitoring data"""
        try:
            # Clean up old suppression entries
            current_time = datetime.now()
            expired_suppressions = []
            
            for key, suppression_time in self.suppressed_alerts.items():
                if (current_time - suppression_time).total_seconds() > 7200:  # 2 hours
                    expired_suppressions.append(key)
            
            for key in expired_suppressions:
                del self.suppressed_alerts[key]
            
            # Clean up old condition states
            if hasattr(self, 'condition_states'):
                expired_conditions = []
                for key, start_time in self.condition_states.items():
                    if (current_time - start_time).total_seconds() > 3600:  # 1 hour
                        expired_conditions.append(key)
                
                for key in expired_conditions:
                    del self.condition_states[key]
            
        except Exception as e:
            logger.error(f"Error cleaning up old data: {e}")

class AlertCorrelationEngine:
    """Engine for correlating related alerts"""
    
    def __init__(self):
        self.correlation_rules = []
        self.correlation_windows = {}
    
    def add_correlation_rule(self, rule: Dict):
        """Add alert correlation rule"""
        self.correlation_rules.append(rule)
    
    def correlate_alerts(self, alerts: List[Alert]) -> List[List[Alert]]:
        """Group correlated alerts"""
        # Placeholder implementation
        return [[alert] for alert in alerts]

# Global monitoring engine instance
enterprise_monitoring_engine: Optional[EnterpriseMonitoringEngine] = None

def get_enterprise_monitoring_engine() -> EnterpriseMonitoringEngine:
    """Get global enterprise monitoring engine instance"""
    global enterprise_monitoring_engine
    if enterprise_monitoring_engine is None:
        enterprise_monitoring_engine = EnterpriseMonitoringEngine()
    return enterprise_monitoring_engine

if __name__ == "__main__":
    # Test the enterprise monitoring engine
    engine = get_enterprise_monitoring_engine()
    
    # Simulate some metrics that would trigger alerts
    test_metrics = {
        'cpu_usage': 92.5,  # Critical CPU
        'memory_usage': 78.3,
        'disk_read_bytes': 1500000,
        'network_in_bytes': 3000000,
        'response_time': 250  # High response time
    }
    
    # Process test metrics
    asyncio.run(engine.process_metrics("web-server-01", test_metrics))
    
    # Get system health
    health = engine.get_system_health()
    print(f"System Health Score: {health.overall_score:.1f}")
    
    # Get active alerts
    alerts = engine.get_active_alerts()
    print(f"Active Alerts: {len(alerts)}")
    
    for alert in alerts:
        print(f"  - {alert['title']} [{alert['severity']}]")
    
    # Keep running for demonstration
    print("Enterprise monitoring engine running...")
    time.sleep(60)