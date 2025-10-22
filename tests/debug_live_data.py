#!/usr/bin/env python3
"""
Debug script to check if live ML data generation is working
"""

try:
    from influxdb_client import InfluxDBClient
    import time
    
    # Connect to InfluxDB
    client = InfluxDBClient(
        url="http://localhost:8086",
        token="azure-cloud-token-123456789",
        org="azure-cloud-org"
    )
    
    query_api = client.query_api()
    
    print("DEBUGGING LIVE ML DATA GENERATION...")
    print("=" * 60)
    
    # Check for recent model_predictions data
    query = '''
    from(bucket: "metrics")
    |> range(start: -10m)
    |> filter(fn: (r) => r._measurement == "model_predictions")
    |> filter(fn: (r) => r._field == "accuracy")
    |> sort(columns: ["_time"], desc: true)
    |> limit(n: 10)
    '''
    
    result = query_api.query(query)
    
    print("RECENT MODEL ACCURACY DATA:")
    print("-" * 40)
    
    data_points = []
    for table in result:
        for record in table.records:
            data_points.append({
                'time': record.get_time(),
                'value': record.get_value(),
                'model': record.values.get('model', 'Unknown'),
                'vm_name': record.values.get('vm_name', 'Unknown')
            })
    
    if data_points:
        for i, point in enumerate(data_points[:9]):  # Show last 9 points (3 models x 3 VMs)
            print(f"{i+1}. {point['time']} | Model: {point['model']} | Accuracy: {point['value']}% | VM: {point['vm_name']}")
        
        # Check if we have all 3 models
        unique_models = set(p['model'] for p in data_points)
        print(f"\nUNIQUE MODELS FOUND: {sorted(unique_models)}")
        
        if len(unique_models) >= 3:
            print("OK: Model Accuracy Comparison should show 3 different models")
        else:
            print("ERROR: Missing model types - this explains the dashboard issue")
            
    else:
        print("✗ NO MODEL ACCURACY DATA FOUND")
        print("This means the live ML data generation thread is not running")
    
    # Check for anomaly_detection data
    print("\n" + "=" * 60)
    print("RECENT ANOMALY DETECTION DATA:")
    print("-" * 40)
    
    anomaly_query = '''
    from(bucket: "metrics")
    |> range(start: -10m)
    |> filter(fn: (r) => r._measurement == "anomaly_detection")
    |> filter(fn: (r) => r._field == "is_anomaly")
    |> sort(columns: ["_time"], desc: true)
    |> limit(n: 5)
    '''
    
    anomaly_result = query_api.query(anomaly_query)
    anomaly_data = []
    for table in anomaly_result:
        for record in table.records:
            anomaly_data.append({
                'time': record.get_time(),
                'value': record.get_value(),
                'vm_name': record.values.get('vm_name', 'Unknown')
            })
    
    if anomaly_data:
        for i, point in enumerate(anomaly_data):
            print(f"{i+1}. {point['time']} | Anomaly: {point['value']} | VM: {point['vm_name']}")
        print("OK: Anomaly Status panel should have data")
    else:
        print("ERROR: NO ANOMALY DETECTION DATA FOUND")
    
    # Check for scaling_actions data  
    print("\n" + "=" * 60)
    print("RECENT SCALING ACTIONS DATA:")
    print("-" * 40)
    
    scaling_query = '''
    from(bucket: "metrics")
    |> range(start: -10m)
    |> filter(fn: (r) => r._measurement == "scaling_actions")
    |> filter(fn: (r) => r._field == "action_count")
    |> sort(columns: ["_time"], desc: true)
    |> limit(n: 5)
    '''
    
    scaling_result = query_api.query(scaling_query)
    scaling_data = []
    for table in scaling_result:
        for record in table.records:
            scaling_data.append({
                'time': record.get_time(),
                'value': record.get_value(),
                'action_type': record.values.get('action_type', 'Unknown'),
                'vm_name': record.values.get('vm_name', 'Unknown')
            })
    
    if scaling_data:
        for i, point in enumerate(scaling_data):
            print(f"{i+1}. {point['time']} | Action: {point['action_type']} | VM: {point['vm_name']}")
        print("OK: Recent Scaling Actions panel should have data")
    else:
        print("ERROR: NO SCALING ACTIONS DATA FOUND")
    
    client.close()
    
    print("\n" + "=" * 60)
    print("SUMMARY:")
    has_model_data = len(data_points) > 0
    has_anomaly_data = len(anomaly_data) > 0  
    has_scaling_data = len(scaling_data) > 0
    
    print(f"Model Accuracy Data: {'OK' if has_model_data else 'ERROR'}")
    print(f"Anomaly Detection Data: {'OK' if has_anomaly_data else 'ERROR'}")
    print(f"Scaling Actions Data: {'OK' if has_scaling_data else 'ERROR'}")
    
    if has_model_data and has_anomaly_data and has_scaling_data:
        print("\nALL DATA SOURCES ACTIVE - Dashboard should work!")
    else:
        print("\nMISSING DATA - Live ML generation thread may not be running")
    
except Exception as e:
    print(f"Error debugging live data: {e}")
    print("Make sure Docker services are running and thesis demo is active.")