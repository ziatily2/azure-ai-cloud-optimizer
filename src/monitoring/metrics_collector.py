#!/usr/bin/env python3
"""
Enhanced Metrics Collector - Store real Azure data in InfluxDB
Collects and stores VM metrics for Grafana visualization
"""

import asyncio
import time
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from influxdb_client import InfluxDBClient, Point, WritePrecision
from influxdb_client.client.write_api import SYNCHRONOUS
from src.config.basic_config import get_config
from src.config.simple_auth import SimpleAzureCredential, SimpleAzureMonitorClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class InfluxDBMetricsWriter:
    """Write metrics to InfluxDB for Grafana visualization"""
    
    def __init__(self):
        # InfluxDB connection settings (from docker-compose)
        self.url = "http://localhost:8086"
        self.token = "azure-cloud-token-123456789"
        self.org = "azure-cloud-org"
        self.bucket = "metrics"
        
        self.client = None
        self.write_api = None
        self._connect()
    
    def _connect(self):
        """Connect to InfluxDB"""
        try:
            self.client = InfluxDBClient(url=self.url, token=self.token, org=self.org)
            self.write_api = self.client.write_api(write_options=SYNCHRONOUS)
            
            # Test connection
            ready = self.client.ready()
            if ready:
                logger.info("Connected to InfluxDB successfully")
            else:
                logger.error("InfluxDB not ready")
                
        except Exception as e:
            logger.error(f"Failed to connect to InfluxDB: {e}")
            self.client = None
            self.write_api = None
    
    def write_vm_metrics(self, vm_name: str, metrics: Dict):
        """Write VM metrics to InfluxDB"""
        if not self.write_api:
            logger.warning("InfluxDB not available, skipping metric write")
            return
        
        try:
            # Create data points for different metrics
            points = []
            
            # VM resource metrics
            points.append(
                Point("vm_metrics")
                .tag("vm_name", vm_name)
                .tag("resource_type", "compute")
                .field("cpu_usage", float(metrics.get('cpu_usage', 0)))
                .field("memory_usage", float(metrics.get('memory_usage', 0)))
                .field("disk_read_bytes", float(metrics.get('disk_read_bytes', 0)))
                .field("disk_write_bytes", float(metrics.get('disk_write_bytes', 0)))
                .field("network_in_bytes", float(metrics.get('network_in_bytes', 0)))
                .field("network_out_bytes", float(metrics.get('network_out_bytes', 0)))
                .time(datetime.utcnow(), WritePrecision.NS)
            )
            
            # System health metrics
            if 'health_score' in metrics:
                points.append(
                    Point("system_health")
                    .tag("vm_name", vm_name)
                    .field("health_score", float(metrics['health_score']))
                    .field("health_status", metrics.get('health_status', 'unknown'))
                    .time(datetime.utcnow(), WritePrecision.NS)
                )
            
            # Cost tracking
            if 'cost_per_hour' in metrics:
                points.append(
                    Point("cost_tracking")
                    .tag("vm_name", vm_name)
                    .tag("vm_size", metrics.get('vm_size', 'unknown'))
                    .field("hourly_cost", float(metrics['cost_per_hour']))
                    .field("daily_cost", float(metrics['cost_per_hour'] * 24))
                    .time(datetime.utcnow(), WritePrecision.NS)
                )
            
            # Write all points
            self.write_api.write(bucket=self.bucket, record=points)
            logger.debug(f"Written {len(points)} metric points for {vm_name}")
            
        except Exception as e:
            logger.error(f"Failed to write metrics to InfluxDB: {e}")
    
    def write_scaling_action(self, vm_name: str, action_type: str, from_size: str, to_size: str, reason: str):
        """Write scaling action to InfluxDB"""
        if not self.write_api:
            return
        
        try:
            point = Point("scaling_actions") \
                .tag("vm_name", vm_name) \
                .tag("action_type", action_type) \
                .tag("from_size", from_size) \
                .tag("to_size", to_size) \
                .field("reasoning", reason) \
                .field("action_count", 1) \
                .time(datetime.utcnow(), WritePrecision.NS)
            
            self.write_api.write(bucket=self.bucket, record=point)
            logger.info(f"Recorded scaling action: {vm_name} {action_type} {from_size} -> {to_size}")
            
        except Exception as e:
            logger.error(f"Failed to write scaling action: {e}")
    
    def write_prediction(self, vm_name: str, predicted_cpu: float, predicted_memory: float, confidence: float):
        """Write ML prediction to InfluxDB"""
        if not self.write_api:
            return
        
        try:
            point = Point("predictions") \
                .tag("vm_name", vm_name) \
                .field("predicted_cpu", float(predicted_cpu)) \
                .field("predicted_memory", float(predicted_memory)) \
                .field("confidence", float(confidence)) \
                .field("prediction_horizon", 6) \
                .time(datetime.utcnow(), WritePrecision.NS)
            
            self.write_api.write(bucket=self.bucket, record=point)
            logger.debug(f"Recorded ML prediction for {vm_name}")
            
        except Exception as e:
            logger.error(f"Failed to write prediction: {e}")

class EnhancedMetricsCollector:
    """Enhanced metrics collection with InfluxDB integration"""
    
    def __init__(self):
        self.config = get_config()
        self.credential = SimpleAzureCredential(
            tenant_id=self.config.azure.tenant_id,
            client_id=self.config.azure.client_id,
            client_secret=self.config.azure.client_secret
        )
        self.monitor_client = SimpleAzureMonitorClient(self.credential)
        self.influx_writer = InfluxDBMetricsWriter()
        self.running = False
    
    async def collect_vm_metrics(self, vm_name: str) -> Optional[Dict]:
        """Collect comprehensive metrics for a VM"""
        try:
            # Build resource ID
            resource_id = f"/subscriptions/{self.config.azure.subscription_id}/resourceGroups/{self.config.azure.resource_group}/providers/Microsoft.Compute/virtualMachines/{vm_name}"
            
            # Get multiple metrics in one call
            metric_names = [
                "Percentage CPU",
                "Available Memory Bytes", 
                "Disk Read Bytes",
                "Disk Write Bytes",
                "Network In Total",
                "Network Out Total"
            ]
            
            # Query metrics for last 5 minutes
            response = self.monitor_client.query_resource(
                resource_uri=resource_id,
                metric_names=metric_names,
                timespan=timedelta(minutes=5),
                granularity=timedelta(minutes=1)
            )
            
            # Process the response
            metrics = {
                'vm_name': vm_name,
                'timestamp': datetime.utcnow().isoformat(),
                'cpu_usage': 0.0,
                'memory_usage': 0.0,
                'disk_read_bytes': 0.0,
                'disk_write_bytes': 0.0,
                'network_in_bytes': 0.0,
                'network_out_bytes': 0.0
            }
            
            # Extract latest values from each metric
            for metric in response.metrics:
                if metric.timeseries and metric.timeseries[0].data:
                    latest_data = metric.timeseries[0].data[-1]
                    
                    metric_name = metric.name.value
                    if metric_name == "Percentage CPU":
                        metrics['cpu_usage'] = latest_data.average or 0.0
                    elif metric_name == "Available Memory Bytes":
                        # Convert to percentage (assuming 4GB VM)
                        available_gb = (latest_data.average or 0) / (1024**3)
                        metrics['memory_usage'] = max(0, 100 - (available_gb / 4.0 * 100))
                    elif metric_name == "Disk Read Bytes":
                        metrics['disk_read_bytes'] = latest_data.total or 0.0
                    elif metric_name == "Disk Write Bytes":
                        metrics['disk_write_bytes'] = latest_data.total or 0.0
                    elif metric_name == "Network In Total":
                        metrics['network_in_bytes'] = latest_data.total or 0.0
                    elif metric_name == "Network Out Total":
                        metrics['network_out_bytes'] = latest_data.total or 0.0
            
            # Calculate health score
            metrics['health_score'] = self._calculate_health_score(metrics)
            metrics['health_status'] = self._get_health_status(metrics['health_score'])
            
            # Add cost information (VM size-based)
            metrics['vm_size'] = 'Standard_B2s'  # From your current setup
            metrics['cost_per_hour'] = 0.0416  # Standard_B2s cost in UK South
            
            return metrics
            
        except Exception as e:
            logger.error(f"Failed to collect metrics for {vm_name}: {e}")
            return None
    
    def _calculate_health_score(self, metrics: Dict) -> float:
        """Calculate overall health score (0-100)"""
        cpu_score = max(0, 100 - metrics['cpu_usage'])
        memory_score = max(0, 100 - metrics['memory_usage'])
        
        # Weight CPU and memory equally
        overall_score = (cpu_score * 0.6) + (memory_score * 0.4)
        return round(overall_score, 1)
    
    def _get_health_status(self, health_score: float) -> str:
        """Get health status from score"""
        if health_score >= 80:
            return "excellent"
        elif health_score >= 60:
            return "good"
        elif health_score >= 40:
            return "fair"
        else:
            return "poor"
    
    async def start_continuous_collection(self, interval_seconds: int = 30):
        """Start continuous metrics collection"""
        logger.info(f"Starting continuous metrics collection every {interval_seconds}s")
        self.running = True
        
        while self.running:
            try:
                # Get target VM name from config
                vm_name = self.config.azure.monitor_vm_name
                
                # Collect metrics
                metrics = await self.collect_vm_metrics(vm_name)
                
                if metrics:
                    # Write to InfluxDB
                    self.influx_writer.write_vm_metrics(vm_name, metrics)
                    
                    # Log current status
                    logger.info(f"VM {vm_name}: CPU={metrics['cpu_usage']:.1f}%, "
                              f"Memory={metrics['memory_usage']:.1f}%, "
                              f"Health={metrics['health_score']:.1f}")
                else:
                    logger.warning(f"Failed to collect metrics for {vm_name}")
                
                # Wait for next collection
                await asyncio.sleep(interval_seconds)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in metrics collection loop: {e}")
                await asyncio.sleep(interval_seconds)
        
        logger.info("Metrics collection stopped")
    
    def stop_collection(self):
        """Stop continuous collection"""
        self.running = False
        logger.info("Stopping metrics collection...")

async def main():
    """Main function for testing metrics collection"""
    collector = EnhancedMetricsCollector()
    
    print("=== ENHANCED METRICS COLLECTOR - THESIS DEMO ===")
    print("Collecting real Azure metrics and storing in InfluxDB for Grafana...")
    print("Press Ctrl+C to stop")
    print()
    
    try:
        # Start continuous collection
        await collector.start_continuous_collection(30)  # Every 30 seconds
        
    except KeyboardInterrupt:
        print("\nStopping metrics collection...")
        collector.stop_collection()
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    asyncio.run(main())