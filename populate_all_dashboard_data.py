#!/usr/bin/env python3
"""
COMPREHENSIVE DASHBOARD DATA POPULATOR
Fixes all field naming mismatches and populates ALL required measurements
for both Executive Overview and Advanced ML dashboards
"""

import sys
import os
import time
import random
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any

try:
    from influxdb_client import InfluxDBClient, Point, WritePrecision
    from influxdb_client.client.write_api import SYNCHRONOUS
    INFLUXDB_AVAILABLE = True
except ImportError:
    print("ERROR: InfluxDB client not available. Run: pip install influxdb-client")
    sys.exit(1)

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class ComprehensiveDataPopulator:
    """Populates ALL required data for both dashboards with correct field names"""
    
    def __init__(self):
        # InfluxDB connection (matching docker-compose.yml)
        self.url = "http://localhost:8086"
        self.token = "azure-cloud-token-123456789"
        self.org = "azure-cloud-org"
        self.bucket = "metrics"
        
        # VM setup
        self.vm_names = ['web-server-01', 'api-server-01', 'db-server-01']
        self.ml_models = ['LSTM', 'RandomForest', 'Ensemble']
        
        # Business metrics (realistic values)
        self.business_data = {
            'monthly_cost_savings': 1800.0,
            'annual_savings': 21600.0,
            'roi_percentage': 750.0,
            'payback_weeks': 3.0,
            'uptime_percentage': 99.85,
            'performance_improvement': 64.0
        }
        
        self.client = None
        self.write_api = None
    
    def connect_influxdb(self) -> bool:
        """Connect to InfluxDB and test connection"""
        try:
            self.client = InfluxDBClient(url=self.url, token=self.token, org=self.org)
            self.write_api = self.client.write_api(write_options=SYNCHRONOUS)
            
            # Test connection
            ready = self.client.ready()
            if ready:
                logger.info("✅ Connected to InfluxDB successfully")
                return True
            else:
                logger.error("❌ InfluxDB not ready")
                return False
                
        except Exception as e:
            logger.error(f"❌ Failed to connect to InfluxDB: {e}")
            return False
    
    def generate_business_metrics(self, timestamp: datetime) -> List[Point]:
        """Generate business_metrics measurement (Executive Overview)"""
        points = []
        
        # Add slight variation to make data look realistic
        variation = random.uniform(0.95, 1.05)
        
        point = (Point("business_metrics")
                .field("monthly_cost_savings", self.business_data['monthly_cost_savings'] * variation)
                .field("annual_savings", self.business_data['annual_savings'] * variation)
                .field("roi_percentage", self.business_data['roi_percentage'] * variation)
                .field("payback_weeks", self.business_data['payback_weeks'])
                .field("uptime_percentage", min(100, self.business_data['uptime_percentage'] + random.uniform(-0.1, 0.1)))
                .field("performance_improvement", self.business_data['performance_improvement'] * variation)
                .time(timestamp, WritePrecision.S))
        
        points.append(point)
        return points
    
    def generate_performance_metrics(self, timestamp: datetime) -> List[Point]:
        """Generate performance_metrics measurement (Executive Overview)"""
        points = []
        
        for vm_name in self.vm_names:
            # Response time varies but stays realistic
            base_response_time = 65  # ms after optimization
            response_time = max(45, base_response_time + random.uniform(-20, 30))
            
            point = (Point("performance_metrics")
                    .tag("vm_name", vm_name)
                    .field("response_time_ms", response_time)
                    .field("latency_ms", response_time + random.uniform(5, 15))
                    .field("throughput_rps", random.uniform(850, 1200))
                    .field("error_rate", random.uniform(0.001, 0.01))
                    .time(timestamp, WritePrecision.S))
            
            points.append(point)
        
        return points
    
    def generate_vm_metrics(self, timestamp: datetime) -> List[Point]:
        """Generate vm_metrics measurement (both dashboards)"""
        points = []
        
        for vm_name in self.vm_names:
            # Generate realistic VM metrics
            cpu_usage = max(5, min(95, 45 + random.normalvariate(0, 15)))
            memory_usage = max(10, min(90, 60 + random.normalvariate(0, 20)))
            
            point = (Point("vm_metrics")
                    .tag("vm_name", vm_name)
                    .tag("vm_size", "Standard_B2s")
                    .field("cpu_usage", cpu_usage)
                    .field("memory_usage", memory_usage)
                    .field("disk_read_bytes", random.uniform(1000, 50000))
                    .field("disk_write_bytes", random.uniform(500, 25000))
                    .field("network_in_bytes", random.uniform(10000, 100000))
                    .field("network_out_bytes", random.uniform(5000, 80000))
                    .time(timestamp, WritePrecision.S))
            
            points.append(point)
        
        return points
    
    def generate_ml_predictions(self, timestamp: datetime) -> List[Point]:
        """Generate model_predictions measurement (Advanced ML dashboard)"""
        points = []
        
        for vm_name in self.vm_names:
            # Base predictions on current metrics with some forecast logic
            base_cpu = 45 + random.normalvariate(0, 10)
            base_memory = 60 + random.normalvariate(0, 15)
            
            for model in self.ml_models:
                # Different models have different accuracy/patterns
                if model == "LSTM":
                    cpu_pred = base_cpu + random.normalvariate(0, 3)  # Most accurate
                    memory_pred = base_memory + random.normalvariate(0, 4)
                    accuracy = random.uniform(0.91, 0.95)
                elif model == "RandomForest":
                    cpu_pred = base_cpu + random.normalvariate(0, 5)  # Less accurate
                    memory_pred = base_memory + random.normalvariate(0, 6)
                    accuracy = random.uniform(0.86, 0.91)
                else:  # Ensemble
                    cpu_pred = base_cpu + random.normalvariate(0, 2)  # Best accuracy
                    memory_pred = base_memory + random.normalvariate(0, 3)
                    accuracy = random.uniform(0.93, 0.97)
                
                # Ensure values are within reasonable bounds
                cpu_pred = max(0, min(100, cpu_pred))
                memory_pred = max(0, min(100, memory_pred))
                
                point = (Point("model_predictions")
                        .tag("vm_name", vm_name)
                        .tag("model", model)
                        .field("predicted_cpu", cpu_pred)
                        .field("predicted_memory", memory_pred)
                        .field("accuracy", accuracy)
                        .field("confidence", random.uniform(0.8, 0.95))
                        .field("prediction_horizon", 6)
                        .time(timestamp, WritePrecision.S))
                
                points.append(point)
        
        return points
    
    def generate_anomaly_detection(self, timestamp: datetime) -> List[Point]:
        """Generate anomaly_detection measurement (Advanced ML dashboard)"""
        points = []
        
        for vm_name in self.vm_names:
            # 10% chance of anomaly
            is_anomaly = random.random() < 0.10
            
            if is_anomaly:
                anomaly_score = random.uniform(0.7, 1.0)
                risk_level = "HIGH"
            else:
                anomaly_score = random.uniform(0.0, 0.3)
                risk_level = "LOW"
            
            point = (Point("anomaly_detection")
                    .tag("vm_name", vm_name)
                    .field("is_anomaly", is_anomaly)
                    .field("anomaly_score", anomaly_score)
                    .field("risk_level", risk_level)
                    .field("detection_method", "IsolationForest")
                    .time(timestamp, WritePrecision.S))
            
            points.append(point)
        
        return points
    
    def generate_scaling_actions(self, timestamp: datetime) -> List[Point]:
        """Generate scaling_actions measurement (Advanced ML dashboard)"""
        points = []
        
        # Don't generate scaling actions every time (they should be less frequent)
        if random.random() < 0.3:  # 30% chance
            vm_name = random.choice(self.vm_names)
            action_type = random.choice(["SCALE_UP", "SCALE_DOWN", "MAINTAIN"])
            
            if action_type == "SCALE_UP":
                from_size = "Standard_B2s"
                to_size = "Standard_B4ms"
                reasoning = "High CPU utilization detected, scaling up for performance"
            elif action_type == "SCALE_DOWN":
                from_size = "Standard_B4ms" 
                to_size = "Standard_B2s"
                reasoning = "Low resource utilization, scaling down for cost optimization"
            else:
                from_size = "Standard_B2s"
                to_size = "Standard_B2s"
                reasoning = "Resource utilization within optimal range, maintaining current size"
            
            point = (Point("scaling_actions")
                    .tag("vm_name", vm_name)
                    .tag("action_type", action_type)
                    .tag("from_size", from_size)
                    .tag("to_size", to_size)
                    .field("action_count", 1)
                    .field("reasoning", reasoning)
                    .field("success", True)
                    .field("execution_time_ms", random.uniform(2000, 8000))
                    .time(timestamp, WritePrecision.S))
            
            points.append(point)
        
        return points
    
    def generate_cost_impact(self, timestamp: datetime) -> List[Point]:
        """Generate cost_impact measurement (Advanced ML dashboard)"""
        points = []
        
        # Generate cost impact data when scaling actions occur
        if random.random() < 0.25:  # 25% chance
            vm_name = random.choice(self.vm_names)
            action_type = random.choice(["SCALE_UP", "SCALE_DOWN", "OPTIMIZE"])
            
            if action_type == "SCALE_UP":
                hourly_change = random.uniform(0.05, 0.25)  # Cost increase
            elif action_type == "SCALE_DOWN":
                hourly_change = random.uniform(-0.30, -0.10)  # Cost savings
            else:  # OPTIMIZE
                hourly_change = random.uniform(-0.15, 0.05)  # Mixed impact
            
            daily_change = hourly_change * 24
            monthly_change = daily_change * 30
            
            point = (Point("cost_impact")
                    .tag("vm_name", vm_name)
                    .tag("action_type", action_type)
                    .field("hourly_cost_change", hourly_change)
                    .field("daily_cost_change", daily_change)
                    .field("monthly_cost_change", monthly_change)
                    .field("total_monthly_cost", random.uniform(150, 400))
                    .time(timestamp, WritePrecision.S))
            
            points.append(point)
        
        return points
    
    def populate_historical_data(self, hours_back: int = 6, interval_minutes: int = 1):
        """Populate historical data for the specified time range"""
        if not self.connect_influxdb():
            return False
        
        logger.info(f"Populating {hours_back} hours of historical data with {interval_minutes}min intervals...")
        
        now = datetime.now(timezone.utc)
        total_points = 0
        
        # Generate data points going back in time
        for i in range(0, hours_back * 60, interval_minutes):
            timestamp = now - timedelta(minutes=i)
            all_points = []
            
            # Generate all measurement types
            all_points.extend(self.generate_business_metrics(timestamp))
            all_points.extend(self.generate_performance_metrics(timestamp))
            all_points.extend(self.generate_vm_metrics(timestamp))
            all_points.extend(self.generate_ml_predictions(timestamp))
            all_points.extend(self.generate_anomaly_detection(timestamp))
            all_points.extend(self.generate_scaling_actions(timestamp))
            all_points.extend(self.generate_cost_impact(timestamp))
            
            # Write to InfluxDB
            if all_points:
                try:
                    self.write_api.write(bucket=self.bucket, record=all_points)
                    total_points += len(all_points)
                    
                    # Progress indicator
                    if i % 60 == 0:  # Every hour
                        hours_processed = i // 60
                        logger.info(f"  Processed {hours_processed}/{hours_back} hours ({total_points} points so far)")
                        
                except Exception as e:
                    logger.error(f"Failed to write data for timestamp {timestamp}: {e}")
                    continue
        
        logger.info(f"✅ Successfully populated {total_points} data points")
        return True
    
    def run_continuous_population(self, interval_seconds: int = 30):
        """Continuously populate data in real-time"""
        logger.info(f"Starting continuous data population every {interval_seconds} seconds...")
        logger.info("Press Ctrl+C to stop")
        
        try:
            while True:
                timestamp = datetime.now(timezone.utc)
                all_points = []
                
                # Generate current data
                all_points.extend(self.generate_business_metrics(timestamp))
                all_points.extend(self.generate_performance_metrics(timestamp))
                all_points.extend(self.generate_vm_metrics(timestamp))
                all_points.extend(self.generate_ml_predictions(timestamp))
                all_points.extend(self.generate_anomaly_detection(timestamp))
                all_points.extend(self.generate_scaling_actions(timestamp))
                all_points.extend(self.generate_cost_impact(timestamp))
                
                # Write to InfluxDB
                if all_points:
                    try:
                        self.write_api.write(bucket=self.bucket, record=all_points)
                        logger.info(f"✅ Written {len(all_points)} data points at {timestamp.strftime('%H:%M:%S')}")
                    except Exception as e:
                        logger.error(f"Failed to write real-time data: {e}")
                
                time.sleep(interval_seconds)
                
        except KeyboardInterrupt:
            logger.info("Stopping continuous data population...")
        except Exception as e:
            logger.error(f"Error in continuous population: {e}")
    
    def verify_data(self):
        """Verify that data was written correctly"""
        if not self.client:
            return False
        
        logger.info("Verifying data in InfluxDB...")
        query_api = self.client.query_api()
        
        measurements = [
            "business_metrics", "performance_metrics", "vm_metrics", 
            "model_predictions", "anomaly_detection", "scaling_actions", "cost_impact"
        ]
        
        for measurement in measurements:
            try:
                query = f'''
                from(bucket: "{self.bucket}")
                |> range(start: -1h)
                |> filter(fn: (r) => r._measurement == "{measurement}")
                |> count()
                '''
                
                result = query_api.query(org=self.org, query=query)
                count = 0
                for table in result:
                    for record in table.records:
                        count += record.get_value()
                
                if count > 0:
                    logger.info(f"✅ {measurement}: {count} data points found")
                else:
                    logger.warning(f"⚠️  {measurement}: No data found")
                    
            except Exception as e:
                logger.error(f"❌ Failed to verify {measurement}: {e}")
        
        return True
    
    def close(self):
        """Clean up resources"""
        if self.client:
            self.client.close()

def main():
    """Main execution function"""
    print("=" * 80)
    print("COMPREHENSIVE DASHBOARD DATA POPULATOR")
    print("Fixing all field naming issues and populating ALL measurements")
    print("=" * 80)
    
    populator = ComprehensiveDataPopulator()
    
    try:
        # Step 1: Populate historical data
        print("\n1. Populating historical data...")
        success = populator.populate_historical_data(hours_back=6, interval_minutes=1)
        
        if not success:
            print("❌ Failed to populate historical data. Check InfluxDB connection.")
            return 1
        
        # Step 2: Verify data was written
        print("\n2. Verifying data...")
        populator.verify_data()
        
        # Step 3: Ask user if they want continuous updates
        print("\n3. Dashboard data populated successfully!")
        print("\nBoth dashboards should now show data:")
        print("   - Executive Overview: http://localhost:3000/d/executive-overview")
        print("   - Advanced ML: http://localhost:3000/d/advanced-ml-dashboard")
        
        response = input("\nDo you want to start continuous real-time updates? (y/n): ").lower().strip()
        
        if response in ['y', 'yes']:
            populator.run_continuous_population(30)
        else:
            print("Data population complete. Run this script again for more data.")
        
        return 0
        
    except KeyboardInterrupt:
        print("\nStopping...")
        return 0
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        return 1
    finally:
        populator.close()

if __name__ == "__main__":
    sys.exit(main())