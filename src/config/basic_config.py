"""
Basic Configuration Manager - Windows 3.9.0 Compatible
Simple configuration without cryptography or problematic libraries
"""

import os
import logging
from typing import Dict, Any, Optional
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv
try:
    from src.config.simple_auth import SimpleAzureCredential
except ImportError:
    SimpleAzureCredential = None

logger = logging.getLogger(__name__)

@dataclass
class AzureConfig:
    """Azure configuration container"""
    subscription_id: str
    tenant_id: str
    client_id: str
    client_secret: str
    resource_group: str
    location: str
    monitor_vm_name: str

@dataclass
class KafkaConfig:
    """Kafka configuration container"""
    bootstrap_servers: str
    topic_metrics: str
    topic_decisions: str
    topic_predictions: str
    topic_actions: str
    group_monitoring: str
    group_decision: str
    group_prediction: str
    group_executor: str

@dataclass
class MLConfig:
    """Machine Learning configuration container"""
    model_path: str
    history_days: int
    forecast_hours: int

@dataclass
class MonitoringConfig:
    """Monitoring configuration container"""
    interval_seconds: int
    retention_days: int
    cpu_threshold_up: float
    cpu_threshold_down: float
    memory_threshold_up: float
    memory_threshold_down: float
    disk_threshold_up: float
    disk_threshold_down: float

class BasicConfigurationManager:
    """
    Basic configuration management with only environment variables
    No encryption, no problematic libraries
    """
    
    def __init__(self, env_file: Optional[str] = None):
        """
        Initialize configuration manager
        
        Args:
            env_file: Path to .env file (optional)
        """
        self._load_environment(env_file)
        
        # Initialize configurations
        self.azure = self._load_azure_config()
        self.kafka = self._load_kafka_config()
        self.ml = self._load_ml_config()
        self.monitoring = self._load_monitoring_config()
    
    def _load_environment(self, env_file: Optional[str]):
        """Load environment variables from .env file"""
        if env_file and Path(env_file).exists():
            load_dotenv(env_file)
            logger.info(f"Loaded environment from {env_file}")
        elif Path('.env').exists():
            load_dotenv('.env')
            logger.info("Loaded environment from .env file")
        else:
            logger.warning("No .env file found, using system environment variables")
    
    def _load_azure_config(self) -> AzureConfig:
        """Load Azure configuration from environment"""
        return AzureConfig(
            subscription_id=self._get_required_env('AZURE_SUBSCRIPTION_ID'),
            tenant_id=self._get_required_env('AZURE_TENANT_ID'),
            client_id=self._get_required_env('AZURE_CLIENT_ID'),
            client_secret=self._get_required_env('AZURE_CLIENT_SECRET'),
            resource_group=os.getenv('AZURE_RESOURCE_GROUP', 'PFE-Project-2025'),
            location=os.getenv('AZURE_LOCATION', 'uksouth'),
            monitor_vm_name=os.getenv('AZURE_MONITOR_VM_NAME', 'sma-monitor-vm')
        )
    
    def _load_kafka_config(self) -> KafkaConfig:
        """Load Kafka configuration from environment"""
        return KafkaConfig(
            bootstrap_servers=os.getenv('KAFKA_BOOTSTRAP_SERVERS', 'localhost:9092'),
            topic_metrics=os.getenv('KAFKA_TOPIC_METRICS', 'azure-metrics'),
            topic_decisions=os.getenv('KAFKA_TOPIC_DECISIONS', 'scaling-decisions'),
            topic_predictions=os.getenv('KAFKA_TOPIC_PREDICTIONS', 'resource-predictions'),
            topic_actions=os.getenv('KAFKA_TOPIC_ACTIONS', 'scaling-actions'),
            group_monitoring=os.getenv('KAFKA_GROUP_MONITORING', 'monitoring-group'),
            group_decision=os.getenv('KAFKA_GROUP_DECISION', 'decision-group'),
            group_prediction=os.getenv('KAFKA_GROUP_PREDICTION', 'prediction-group'),
            group_executor=os.getenv('KAFKA_GROUP_EXECUTOR', 'executor-group')
        )
    
    def _load_ml_config(self) -> MLConfig:
        """Load ML configuration from environment"""
        return MLConfig(
            model_path=os.getenv('PREDICTION_MODEL_PATH', './models/resource_predictor.pkl'),
            history_days=int(os.getenv('PREDICTION_HISTORY_DAYS', '7')),
            forecast_hours=int(os.getenv('PREDICTION_FORECAST_HOURS', '6'))
        )
    
    def _load_monitoring_config(self) -> MonitoringConfig:
        """Load monitoring configuration from environment"""
        return MonitoringConfig(
            interval_seconds=int(os.getenv('MONITORING_INTERVAL_SECONDS', '30')),
            retention_days=int(os.getenv('METRICS_RETENTION_DAYS', '30')),
            cpu_threshold_up=float(os.getenv('CPU_THRESHOLD_SCALE_UP', '75')),
            cpu_threshold_down=float(os.getenv('CPU_THRESHOLD_SCALE_DOWN', '25')),
            memory_threshold_up=float(os.getenv('MEMORY_THRESHOLD_SCALE_UP', '75')),
            memory_threshold_down=float(os.getenv('MEMORY_THRESHOLD_SCALE_DOWN', '25')),
            disk_threshold_up=float(os.getenv('DISK_THRESHOLD_SCALE_UP', '50')),
            disk_threshold_down=float(os.getenv('DISK_THRESHOLD_SCALE_DOWN', '10'))
        )
    
    def _get_required_env(self, key: str) -> str:
        """Get required environment variable or raise error"""
        value = os.getenv(key)
        if not value or value.startswith('your-'):
            raise ValueError(f"Required environment variable {key} is not set or has placeholder value")
        return value
    
    def get_azure_credential(self) -> SimpleAzureCredential:
        """Get Azure credential object for authentication"""
        return SimpleAzureCredential(
            tenant_id=self.azure.tenant_id,
            client_id=self.azure.client_id,
            client_secret=self.azure.client_secret
        )
    
    def validate_configuration(self) -> Dict[str, bool]:
        """
        Validate configuration completeness
        
        Returns:
            Dictionary with validation results for each component
        """
        results = {
            'azure': True,
            'kafka': True,
            'ml': True,
            'monitoring': True
        }
        
        # Validate Azure configuration
        try:
            required_azure_fields = ['subscription_id', 'tenant_id', 'client_id', 'client_secret']
            for field in required_azure_fields:
                value = getattr(self.azure, field)
                if not value or value.startswith('your-'):
                    results['azure'] = False
                    break
        except Exception:
            results['azure'] = False
        
        return results
    
    def get_configuration_summary(self) -> Dict[str, Any]:
        """Get configuration summary for logging/debugging"""
        return {
            'azure_resource_group': self.azure.resource_group,
            'azure_location': self.azure.location,
            'azure_vm_name': self.azure.monitor_vm_name,
            'kafka_bootstrap_servers': self.kafka.bootstrap_servers,
            'monitoring_interval': self.monitoring.interval_seconds,
            'ml_model_path': self.ml.model_path,
            'environment': os.getenv('ENVIRONMENT', 'development')
        }

# Global configuration instance
config_manager: Optional[BasicConfigurationManager] = None

def get_config() -> BasicConfigurationManager:
    """Get global configuration manager instance"""
    global config_manager
    if config_manager is None:
        config_manager = BasicConfigurationManager()
    return config_manager

def initialize_config(env_file: Optional[str] = None) -> BasicConfigurationManager:
    """Initialize configuration manager with specific env file"""
    global config_manager
    config_manager = BasicConfigurationManager(env_file)
    return config_manager