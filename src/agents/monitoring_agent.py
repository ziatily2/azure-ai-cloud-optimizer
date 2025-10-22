"""
Enhanced Monitoring Agent for Azure Cloud Management System
Collects comprehensive metrics from Azure VMs and sends via Kafka
"""

import asyncio
import logging
import json
import traceback
import time
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional
from dataclasses import dataclass
import statistics

# Azure imports - using simple auth
from src.config.simple_auth import SimpleAzureCredential, SimpleAzureComputeClient, SimpleAzureMonitorClient

# Core imports
from src.config.basic_config import get_config
from src.core import AgentKafkaInterface, get_kafka_manager, Message

# Configure enhanced logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add performance tracking
class PerformanceTracker:
    """Track agent performance metrics"""
    def __init__(self):
        self.start_time = time.time()
        self.metrics_collected = 0
        self.errors_encountered = 0
        self.last_success_time = None
        
    def record_success(self):
        self.metrics_collected += 1
        self.last_success_time = time.time()
        
    def record_error(self):
        self.errors_encountered += 1
        
    def get_stats(self):
        uptime = time.time() - self.start_time
        return {
            'uptime_seconds': uptime,
            'metrics_collected': self.metrics_collected,
            'errors_encountered': self.errors_encountered,
            'success_rate': self.metrics_collected / max(1, self.metrics_collected + self.errors_encountered),
            'last_success_time': self.last_success_time
        }

@dataclass
class VMMetrics:
    """Comprehensive VM metrics container"""
    vm_name: str
    vm_size: str
    timestamp: datetime
    cpu_usage: float
    memory_usage: float
    memory_available_mb: float
    disk_read_bytes: float
    disk_write_bytes: float
    disk_read_ops: float
    disk_write_ops: float
    network_in_bytes: float
    network_out_bytes: float
    network_in_packets: float
    network_out_packets: float
    
    # Additional derived metrics
    disk_io_total_mb: float = 0.0
    network_io_total_mb: float = 0.0
    cpu_trend: str = "stable"
    memory_trend: str = "stable"
    
    def __post_init__(self):
        """Calculate derived metrics"""
        self.disk_io_total_mb = (self.disk_read_bytes + self.disk_write_bytes) / (1024 * 1024)
        self.network_io_total_mb = (self.network_in_bytes + self.network_out_bytes) / (1024 * 1024)

@dataclass
class VMHealthStatus:
    """VM health assessment"""
    vm_name: str
    overall_health: str  # healthy, warning, critical
    health_score: float  # 0-100
    issues: List[str]
    recommendations: List[str]

class MetricsCollector:
    """
    Advanced metrics collection from Azure Monitor
    """
    
    def __init__(self, config):
        self.config = config
        self.credential = config.get_azure_credential()
        
        # Azure clients - using simple auth
        self.metrics_client = SimpleAzureMonitorClient(self.credential)
        self.compute_client = SimpleAzureComputeClient(self.credential, config.azure.subscription_id)
        
        # VM size to memory mapping (in MB)
        self.vm_memory_map = {
            "Standard_B1s": 1024,     # 1 GB
            "Standard_B2s": 4096,     # 4 GB
            "Standard_B4ms": 16384,   # 16 GB
            "Standard_D2s_v3": 8192,  # 8 GB
            "Standard_D4s_v3": 16384, # 16 GB
        }
        
        # Historical data for trend analysis
        self.metrics_history: Dict[str, List[VMMetrics]] = {}
    
    async def get_vm_list(self) -> List[Dict[str, str]]:
        """Get list of VMs in the resource group"""
        try:
            vm_list = self.compute_client.list_vms(self.config.azure.resource_group)
            
            vms = []
            for vm in vm_list:
                vms.append({
                    'name': vm.name,
                    'size': vm.hardware_profile.vm_size,
                    'location': vm.location,
                    'power_state': vm.power_state
                })
            
            logger.info(f"Found {len(vms)} VMs in resource group {self.config.azure.resource_group}")
            return vms
            
        except Exception as e:
            logger.error(f"Failed to get VM list: {e}")
            return []
    
    async def get_vm_power_state(self, vm_name: str) -> str:
        """Get the current power state of a VM"""
        try:
            vm = self.compute_client.get_vm(self.config.azure.resource_group, vm_name)
            return vm.power_state
            
        except Exception as e:
            logger.error(f"Failed to get power state for {vm_name}: {e}")
            return 'unknown'
    
    async def collect_vm_metrics(self, vm_name: str, vm_size: str) -> Optional[VMMetrics]:
        """Collect comprehensive metrics for a single VM"""
        try:
            # Check if VM is running
            power_state = await self.get_vm_power_state(vm_name)
            if power_state != 'running':
                logger.info(f"VM {vm_name} is not running (state: {power_state}), skipping metrics collection")
                return None
            
            resource_uri = f"/subscriptions/{self.config.azure.subscription_id}/resourceGroups/{self.config.azure.resource_group}/providers/Microsoft.Compute/virtualMachines/{vm_name}"
            
            # Define metrics to collect
            metric_names = [
                "Percentage CPU",
                "Available Memory Bytes",
                "Disk Read Bytes",
                "Disk Write Bytes", 
                "Disk Read Operations/Sec",
                "Disk Write Operations/Sec",
                "Network In Total",
                "Network Out Total",
                "Inbound Flows",
                "Outbound Flows"
            ]
            
            # Query metrics for the last 5 minutes
            end_time = datetime.now(timezone.utc)
            start_time = end_time - timedelta(minutes=5)
            
            response = self.metrics_client.query_resource(
                resource_uri=resource_uri,
                metric_names=metric_names,
                timespan=(start_time, end_time),
                granularity=timedelta(minutes=1)
            )
            
            # Initialize metrics with defaults
            metrics_data = {
                'cpu_usage': 0.0,
                'memory_available_bytes': 0.0,
                'disk_read_bytes': 0.0,
                'disk_write_bytes': 0.0,
                'disk_read_ops': 0.0,
                'disk_write_ops': 0.0,
                'network_in_bytes': 0.0,
                'network_out_bytes': 0.0,
                'network_in_packets': 0.0,
                'network_out_packets': 0.0
            }
            
            # Process each metric
            for metric in response.metrics:
                if not metric.timeseries or not metric.timeseries[0].data:
                    continue
                
                # Get the latest data points and calculate average
                data_points = metric.timeseries[0].data
                latest_points = data_points[-3:] if len(data_points) >= 3 else data_points
                
                if metric.name.value == "Percentage CPU":
                    values = [dp.average for dp in latest_points if dp.average is not None]
                    metrics_data['cpu_usage'] = statistics.mean(values) if values else 0.0
                
                elif metric.name.value == "Available Memory Bytes":
                    values = [dp.average for dp in latest_points if dp.average is not None]
                    metrics_data['memory_available_bytes'] = statistics.mean(values) if values else 0.0
                
                elif metric.name.value == "Disk Read Bytes":
                    values = [dp.total for dp in latest_points if dp.total is not None]
                    metrics_data['disk_read_bytes'] = statistics.mean(values) if values else 0.0
                
                elif metric.name.value == "Disk Write Bytes":
                    values = [dp.total for dp in latest_points if dp.total is not None]
                    metrics_data['disk_write_bytes'] = statistics.mean(values) if values else 0.0
                
                elif metric.name.value == "Disk Read Operations/Sec":
                    values = [dp.average for dp in latest_points if dp.average is not None]
                    metrics_data['disk_read_ops'] = statistics.mean(values) if values else 0.0
                
                elif metric.name.value == "Disk Write Operations/Sec":
                    values = [dp.average for dp in latest_points if dp.average is not None]
                    metrics_data['disk_write_ops'] = statistics.mean(values) if values else 0.0
                
                elif metric.name.value == "Network In Total":
                    values = [dp.total for dp in latest_points if dp.total is not None]
                    metrics_data['network_in_bytes'] = statistics.mean(values) if values else 0.0
                
                elif metric.name.value == "Network Out Total":
                    values = [dp.total for dp in latest_points if dp.total is not None]
                    metrics_data['network_out_bytes'] = statistics.mean(values) if values else 0.0
                
                elif metric.name.value == "Inbound Flows":
                    values = [dp.average for dp in latest_points if dp.average is not None]
                    metrics_data['network_in_packets'] = statistics.mean(values) if values else 0.0
                
                elif metric.name.value == "Outbound Flows":
                    values = [dp.average for dp in latest_points if dp.average is not None]
                    metrics_data['network_out_packets'] = statistics.mean(values) if values else 0.0
            
            # Calculate memory usage percentage
            total_memory_mb = self.vm_memory_map.get(vm_size, 1024)
            available_memory_mb = metrics_data['memory_available_bytes'] / (1024 * 1024)
            memory_usage_percent = ((total_memory_mb - available_memory_mb) / total_memory_mb) * 100
            memory_usage_percent = max(0, min(100, memory_usage_percent))
            
            # Create VMMetrics object
            vm_metrics = VMMetrics(
                vm_name=vm_name,
                vm_size=vm_size,
                timestamp=datetime.now(timezone.utc),
                cpu_usage=metrics_data['cpu_usage'],
                memory_usage=memory_usage_percent,
                memory_available_mb=available_memory_mb,
                disk_read_bytes=metrics_data['disk_read_bytes'],
                disk_write_bytes=metrics_data['disk_write_bytes'],
                disk_read_ops=metrics_data['disk_read_ops'],
                disk_write_ops=metrics_data['disk_write_ops'],
                network_in_bytes=metrics_data['network_in_bytes'],
                network_out_bytes=metrics_data['network_out_bytes'],
                network_in_packets=metrics_data['network_in_packets'],
                network_out_packets=metrics_data['network_out_packets']
            )
            
            # Add trend analysis
            self._add_trend_analysis(vm_metrics)
            
            # Store in history
            if vm_name not in self.metrics_history:
                self.metrics_history[vm_name] = []
            
            self.metrics_history[vm_name].append(vm_metrics)
            
            # Keep only last 50 measurements per VM
            if len(self.metrics_history[vm_name]) > 50:
                self.metrics_history[vm_name] = self.metrics_history[vm_name][-50:]
            
            logger.info(f"Collected metrics for {vm_name}: CPU={vm_metrics.cpu_usage:.1f}%, Memory={vm_metrics.memory_usage:.1f}%")
            return vm_metrics
            
        except AzureError as e:
            logger.error(f"Azure error collecting metrics for {vm_name}: {e}")
            return None
        except Exception as e:
            logger.error(f"Failed to collect metrics for {vm_name}: {e}")
            return None
    
    def _add_trend_analysis(self, current_metrics: VMMetrics):
        """Add trend analysis to current metrics"""
        vm_name = current_metrics.vm_name
        
        if vm_name not in self.metrics_history or len(self.metrics_history[vm_name]) < 3:
            return  # Need at least 3 historical points for trend
        
        history = self.metrics_history[vm_name][-3:]  # Last 3 measurements
        
        # CPU trend analysis
        cpu_values = [m.cpu_usage for m in history]
        if cpu_values[-1] > cpu_values[0] + 10:
            current_metrics.cpu_trend = "increasing"
        elif cpu_values[-1] < cpu_values[0] - 10:
            current_metrics.cpu_trend = "decreasing"
        else:
            current_metrics.cpu_trend = "stable"
        
        # Memory trend analysis
        memory_values = [m.memory_usage for m in history]
        if memory_values[-1] > memory_values[0] + 10:
            current_metrics.memory_trend = "increasing"
        elif memory_values[-1] < memory_values[0] - 10:
            current_metrics.memory_trend = "decreasing"
        else:
            current_metrics.memory_trend = "stable"
    
    async def assess_vm_health(self, vm_metrics: VMMetrics) -> VMHealthStatus:
        """Assess overall VM health based on metrics"""
        issues = []
        recommendations = []
        health_score = 100.0
        
        # CPU health assessment
        if vm_metrics.cpu_usage > 90:
            issues.append("Very high CPU usage")
            recommendations.append("Consider scaling up or optimizing workload")
            health_score -= 30
        elif vm_metrics.cpu_usage > 80:
            issues.append("High CPU usage")
            recommendations.append("Monitor CPU usage trends")
            health_score -= 15
        elif vm_metrics.cpu_usage < 5:
            issues.append("Very low CPU usage")
            recommendations.append("Consider scaling down to save costs")
            health_score -= 5
        
        # Memory health assessment
        if vm_metrics.memory_usage > 90:
            issues.append("Very high memory usage")
            recommendations.append("Consider scaling up or reducing memory-intensive processes")
            health_score -= 25
        elif vm_metrics.memory_usage > 80:
            issues.append("High memory usage")
            recommendations.append("Monitor memory usage trends")
            health_score -= 10
        elif vm_metrics.memory_usage < 10:
            issues.append("Very low memory usage")
            recommendations.append("Consider scaling down to save costs")
            health_score -= 5
        
        # Disk I/O health assessment
        if vm_metrics.disk_io_total_mb > 1000:  # > 1GB I/O per minute
            issues.append("Very high disk I/O")
            recommendations.append("Consider using faster storage or optimizing disk usage")
            health_score -= 15
        elif vm_metrics.disk_io_total_mb > 500:
            issues.append("High disk I/O")
            health_score -= 10
        
        # Network I/O health assessment
        if vm_metrics.network_io_total_mb > 5000:  # > 5GB network I/O per minute
            issues.append("Very high network I/O")
            recommendations.append("Monitor network usage and consider bandwidth optimization")
            health_score -= 10
        
        # Trend-based assessments
        if vm_metrics.cpu_trend == "increasing" and vm_metrics.cpu_usage > 70:
            issues.append("CPU usage trending upward")
            recommendations.append("Prepare for potential scaling up")
            health_score -= 10
        
        if vm_metrics.memory_trend == "increasing" and vm_metrics.memory_usage > 70:
            issues.append("Memory usage trending upward")
            recommendations.append("Prepare for potential scaling up")
            health_score -= 10
        
        # Determine overall health
        if health_score >= 90:
            overall_health = "healthy"
        elif health_score >= 70:
            overall_health = "warning"
        else:
            overall_health = "critical"
        
        return VMHealthStatus(
            vm_name=vm_metrics.vm_name,
            overall_health=overall_health,
            health_score=max(0, health_score),
            issues=issues,
            recommendations=recommendations
        )

class MonitoringAgent:
    """
    Enhanced monitoring agent with comprehensive Azure metrics collection
    """
    
    def __init__(self):
        self.config = get_config()
        self.kafka_interface = AgentKafkaInterface("monitoring_agent", get_kafka_manager())
        self.metrics_collector = MetricsCollector(self.config)
        self.running = False
        self.performance_tracker = PerformanceTracker()
        
        # Enhanced error tracking
        self.error_counts = {
            'azure_auth_errors': 0,
            'azure_api_errors': 0,
            'kafka_errors': 0,
            'network_errors': 0,
            'unexpected_errors': 0
        }
        
        # Retry configuration
        self.max_retries = 3
        self.retry_delay = 5  # seconds
        
        # Performance tracking
        self.collection_stats = {
            'total_collections': 0,
            'successful_collections': 0,
            'failed_collections': 0,
            'average_collection_time': 0.0,
            'last_successful_collection': None,
            'consecutive_failures': 0
        }
    
    async def start(self):
        """Start the monitoring agent"""
        logger.info("Starting Enhanced Monitoring Agent...")
        self.running = True
        
        # Initialize Kafka producer
        kafka_manager = get_kafka_manager()
        if not kafka_manager.producer:
            if not kafka_manager.initialize_producer():
                logger.error("Failed to initialize Kafka producer")
                return
        
        # Start monitoring loop
        await self.monitoring_loop()
    
    async def monitoring_loop(self):
        """Main monitoring loop"""
        while self.running:
            collection_start_time = datetime.now()
            
            try:
                # Get list of VMs
                vms = await self.metrics_collector.get_vm_list()
                
                if not vms:
                    logger.warning("No VMs found or failed to get VM list")
                    await asyncio.sleep(self.config.monitoring.interval_seconds)
                    continue
                
                # Collect metrics for each VM with retry logic
                for vm in vms:
                    vm_success = False
                    for attempt in range(self.max_retries):
                        try:
                            vm_metrics = await self.metrics_collector.collect_vm_metrics(
                                vm['name'], 
                                vm['size']
                            )
                            
                            if vm_metrics:
                                # Assess VM health
                                health_status = await self.metrics_collector.assess_vm_health(vm_metrics)
                                
                                # Send metrics via Kafka with retry
                                await self._send_metrics_with_retry(vm_metrics, health_status)
                                
                                self.collection_stats['successful_collections'] += 1
                                self.collection_stats['consecutive_failures'] = 0
                                self.collection_stats['last_successful_collection'] = datetime.now().isoformat()
                                self.performance_tracker.record_success()
                                vm_success = True
                                break
                            else:
                                logger.warning(f"No metrics collected for VM {vm['name']} on attempt {attempt + 1}")
                                if attempt < self.max_retries - 1:
                                    await asyncio.sleep(self.retry_delay)
                    
                        except Exception as e:
                            self._categorize_and_count_error(e)
                            logger.error(f"Error processing VM {vm['name']} (attempt {attempt + 1}): {e}")
                            if attempt < self.max_retries - 1:
                                await asyncio.sleep(self.retry_delay)
                            else:
                                logger.error(f"Failed to process VM {vm['name']} after {self.max_retries} attempts")
                    
                    if not vm_success:
                        self.collection_stats['failed_collections'] += 1
                        self.collection_stats['consecutive_failures'] += 1
                        self.performance_tracker.record_error()
                
                # Update collection statistics
                collection_end_time = datetime.now()
                collection_time = (collection_end_time - collection_start_time).total_seconds()
                
                self.collection_stats['total_collections'] += 1
                self.collection_stats['average_collection_time'] = (
                    (self.collection_stats['average_collection_time'] * (self.collection_stats['total_collections'] - 1) + collection_time) /
                    self.collection_stats['total_collections']
                )
                
                # Log collection summary
                success_rate = (self.collection_stats['successful_collections'] / 
                               max(1, self.collection_stats['successful_collections'] + self.collection_stats['failed_collections'])) * 100
                
                logger.info(f"Collection cycle completed in {collection_time:.2f}s. "
                           f"Success rate: {success_rate:.1f}% "
                           f"({self.collection_stats['successful_collections']}/{self.collection_stats['successful_collections'] + self.collection_stats['failed_collections']})")
                
                # Wait for next collection cycle
                await asyncio.sleep(self.config.monitoring.interval_seconds)
                
            except Exception as e:
                logger.error(f"Error in monitoring loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    async def send_metrics(self, vm_metrics: VMMetrics, health_status: VMHealthStatus):
        """Send VM metrics and health status via Kafka"""
        try:
            # Prepare metrics payload
            metrics_data = {
                'vm_size': vm_metrics.vm_size,
                'cpu_usage': vm_metrics.cpu_usage,
                'memory_usage': vm_metrics.memory_usage,
                'memory_available_mb': vm_metrics.memory_available_mb,
                'disk_read_mb': vm_metrics.disk_read_bytes / (1024 * 1024),
                'disk_write_mb': vm_metrics.disk_write_bytes / (1024 * 1024),
                'disk_io_total_mb': vm_metrics.disk_io_total_mb,
                'disk_read_ops': vm_metrics.disk_read_ops,
                'disk_write_ops': vm_metrics.disk_write_ops,
                'network_in_mb': vm_metrics.network_in_bytes / (1024 * 1024),
                'network_out_mb': vm_metrics.network_out_bytes / (1024 * 1024),
                'network_io_total_mb': vm_metrics.network_io_total_mb,
                'network_in_packets': vm_metrics.network_in_packets,
                'network_out_packets': vm_metrics.network_out_packets,
                'cpu_trend': vm_metrics.cpu_trend,
                'memory_trend': vm_metrics.memory_trend,
                'health_score': health_status.health_score,
                'overall_health': health_status.overall_health,
                'health_issues': health_status.issues,
                'health_recommendations': health_status.recommendations
            }
            
            # Send via Kafka
            success = self.kafka_interface.send_metrics(metrics_data, vm_metrics.vm_name)
            
            if success:
                logger.debug(f"Sent metrics for {vm_metrics.vm_name} - Health: {health_status.overall_health}")
            else:
                logger.error(f"Failed to send metrics for {vm_metrics.vm_name}")
                
        except Exception as e:
            logger.error(f"Error sending metrics for {vm_metrics.vm_name}: {e}")
    
    def _categorize_and_count_error(self, error: Exception):
        """Categorize and count different types of errors"""
        error_str = str(error).lower()
        if 'authentication' in error_str or 'unauthorized' in error_str:
            self.error_counts['azure_auth_errors'] += 1
        elif 'azure' in error_str or 'api' in error_str:
            self.error_counts['azure_api_errors'] += 1
        elif 'kafka' in error_str:
            self.error_counts['kafka_errors'] += 1
        elif 'network' in error_str or 'timeout' in error_str or 'connection' in error_str:
            self.error_counts['network_errors'] += 1
        else:
            self.error_counts['unexpected_errors'] += 1

    async def _send_metrics_with_retry(self, vm_metrics: VMMetrics, health_status):
        """Send metrics with retry logic"""
        for attempt in range(self.max_retries):
            try:
                await self.send_metrics(vm_metrics, health_status)
                return True
            except Exception as e:
                logger.warning(f"Failed to send metrics (attempt {attempt + 1}): {e}")
                if attempt < self.max_retries - 1:
                    await asyncio.sleep(self.retry_delay)
                else:
                    self.error_counts['kafka_errors'] += 1
                    raise

    def get_collection_statistics(self) -> Dict[str, Any]:
        """Get comprehensive collection and performance statistics"""
        stats = self.collection_stats.copy()
        stats.update({
            'performance_tracker': self.performance_tracker.get_stats(),
            'error_counts': self.error_counts.copy(),
            'health_status': self._get_agent_health_status()
        })
        return stats
    
    def _get_agent_health_status(self) -> str:
        """Determine agent health based on recent performance"""
        if self.collection_stats['consecutive_failures'] > 5:
            return "CRITICAL"
        elif self.collection_stats['consecutive_failures'] > 2:
            return "WARNING"
        elif self.performance_tracker.last_success_time and (time.time() - self.performance_tracker.last_success_time) > 300:
            return "WARNING"
        else:
            return "HEALTHY"
    
    def stop(self):
        """Stop the monitoring agent"""
        logger.info("Stopping Monitoring Agent...")
        self.running = False

async def main():
    """Main function for running the monitoring agent"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('monitoring_agent.log'),
            logging.StreamHandler()
        ]
    )
    
    agent = MonitoringAgent()
    
    try:
        await agent.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        agent.stop()

if __name__ == "__main__":
    asyncio.run(main())