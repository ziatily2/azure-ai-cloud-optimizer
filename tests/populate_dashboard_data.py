#!/usr/bin/env python3
"""
Manually populate the missing dashboard data to test panel functionality
"""

try:
    from influxdb_client import InfluxDBClient, Point, WritePrecision
    from influxdb_client.client.write_api import SYNCHRONOUS
    import random
    from datetime import datetime, timezone, timedelta
    import time
    
    print("POPULATING DASHBOARD DATA FOR PANEL TESTING...")
    print("=" * 60)
    
    # Connect to InfluxDB
    client = InfluxDBClient(
        url="http://localhost:8086",
        token="azure-cloud-token-123456789",
        org="azure-cloud-org"
    )
    
    write_api = client.write_api(write_options=SYNCHRONOUS)
    vm_names = ['web-server-01', 'api-server-01', 'db-server-01']
    
    # Generate current time points
    now = datetime.now(timezone.utc)
    points = []
    
    print("Generating test data points...")
    
    # Generate data for last 10 minutes (every minute)
    for i in range(10):
        timestamp = now - timedelta(minutes=i)
        
        for vm_name in vm_names:
            # 1. Anomaly Detection data
            is_anomaly = random.random() < 0.15  # 15% chance of anomaly
            anomaly_score = random.uniform(0.7, 1.0) if is_anomaly else random.uniform(0.0, 0.4)
            risk_level = "HIGH" if is_anomaly else "LOW"
            
            points.append(
                Point("anomaly_detection")
                .tag("vm_name", vm_name)
                .field("is_anomaly", bool(is_anomaly))
                .field("anomaly_score", float(round(anomaly_score, 4)))
                .field("risk_level", str(risk_level))
                .time(timestamp, WritePrecision.S)
            )
            
            # 2. Scaling Actions (less frequent)
            if random.random() < 0.3:  # 30% chance per VM per minute
                action_type = random.choice(["SCALE_UP", "SCALE_DOWN", "MAINTAIN"])
                from_size = "Standard_B2s"
                to_size = "Standard_B2s"
                
                if action_type == "SCALE_UP":
                    to_size = "Standard_B4ms"
                elif action_type == "SCALE_DOWN":
                    from_size = "Standard_B4ms"
                    to_size = "Standard_B2s"
                
                points.append(
                    Point("scaling_actions")
                    .tag("vm_name", vm_name)
                    .tag("action_type", action_type)
                    .tag("from_size", from_size)
                    .tag("to_size", to_size)
                    .field("action_count", 1)
                    .field("reasoning", f"AI analysis suggests {action_type.lower()} for optimal performance")
                    .time(timestamp, WritePrecision.S)
                )
            
            # 3. Cost Impact (when there are scaling actions)
            if random.random() < 0.2:  # 20% chance per VM per minute
                action_type = random.choice(["SCALE_UP", "SCALE_DOWN", "OPTIMIZE"])
                
                if action_type == "SCALE_UP":
                    hourly_change = random.uniform(0.10, 0.30)  # Cost increase
                elif action_type == "SCALE_DOWN":
                    hourly_change = random.uniform(-0.30, -0.10)  # Cost savings
                else:  # OPTIMIZE
                    hourly_change = random.uniform(-0.10, 0.05)  # Mixed impact
                
                daily_change = hourly_change * 24
                monthly_change = daily_change * 30
                
                points.append(
                    Point("cost_impact")
                    .tag("vm_name", vm_name)
                    .tag("action_type", action_type)
                    .field("hourly_cost_change", float(round(hourly_change, 4)))
                    .field("daily_cost_change", float(round(daily_change, 2)))
                    .field("monthly_cost_change", float(round(monthly_change, 2)))
                    .field("success", True)
                    .time(timestamp, WritePrecision.S)
                )
    
    # Write all points to InfluxDB
    if points:
        write_api.write(bucket="metrics", record=points)
        
        # Count points by measurement
        anomaly_points = len([p for p in points if 'anomaly_detection' in str(p)])
        scaling_points = len([p for p in points if 'scaling_actions' in str(p)])
        cost_points = len([p for p in points if 'cost_impact' in str(p)])
        
        print(f"SUCCESSFULLY WRITTEN {len(points)} DATA POINTS:")
        print(f"  - anomaly_detection: {anomaly_points} points")
        print(f"  - scaling_actions: {scaling_points} points")
        print(f"  - cost_impact: {cost_points} points")
        print()
        print("DASHBOARD PANELS SHOULD NOW SHOW DATA!")
        print("Check the Advanced ML Dashboard at: http://localhost:3000/d/advanced-ml-dashboard")
        
    else:
        print("No data points generated!")
    
    client.close()
    
except Exception as e:
    print(f"Error populating dashboard data: {e}")
    print("Make sure Docker services are running and InfluxDB is accessible.")