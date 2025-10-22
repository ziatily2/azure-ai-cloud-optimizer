#!/usr/bin/env python3
"""
Quick verification script to check if dashboard data is being written to InfluxDB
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
    
    # Check for recent data in the measurements needed by the dashboard panels
    measurements_to_check = [
        ("anomaly_detection", "is_anomaly"),
        ("scaling_actions", "action_count"), 
        ("cost_impact", "hourly_cost_change")
    ]
    
    print("CHECKING INFLUXDB DATA FOR DASHBOARD PANELS:")
    print("=" * 60)
    
    for measurement, field in measurements_to_check:
        query = f'''
        from(bucket: "metrics")
        |> range(start: -1h)
        |> filter(fn: (r) => r._measurement == "{measurement}")
        |> filter(fn: (r) => r._field == "{field}")
        |> last()
        '''
        
        try:
            result = query_api.query(query)
            
            data_points = []
            for table in result:
                for record in table.records:
                    data_points.append({
                        'time': record.get_time(),
                        'value': record.get_value(),
                        'measurement': record.get_measurement(),
                        'field': record.get_field()
                    })
            
            if data_points:
                latest = data_points[0]
                print(f"OK {measurement}.{field}: FOUND DATA")
                print(f"   Latest: {latest['time']} = {latest['value']}")
            else:
                print(f"NO {measurement}.{field}: NO DATA FOUND")
                
        except Exception as e:
            print(f"ERROR {measurement}.{field}: {e}")
    
    print("\n" + "=" * 60)
    print("DASHBOARD PANEL STATUS:")
    
    # Check specifically what each panel needs
    panel_queries = {
        "Anomaly Status": '''
        from(bucket: "metrics")
        |> range(start: -30m)
        |> filter(fn: (r) => r._measurement == "anomaly_detection")
        |> filter(fn: (r) => r._field == "is_anomaly")
        |> last()
        ''',
        "Real-Time Cost Impact": '''
        from(bucket: "metrics")
        |> range(start: -30m)  
        |> filter(fn: (r) => r._measurement == "cost_impact")
        |> filter(fn: (r) => r._field == "hourly_cost_change" or r._field == "daily_cost_change")
        |> last()
        ''',
        "Recent Scaling Actions": '''
        from(bucket: "metrics")
        |> range(start: -30m)
        |> filter(fn: (r) => r._measurement == "scaling_actions") 
        |> filter(fn: (r) => r._field == "action_count")
        |> last()
        '''
    }
    
    for panel_name, query in panel_queries.items():
        try:
            result = query_api.query(query)
            has_data = False
            for table in result:
                for record in table.records:
                    has_data = True
                    break
            
            status = "HAS DATA" if has_data else "NO DATA"
            print(f"{panel_name}: {status}")
            
        except Exception as e:
            print(f"{panel_name}: ERROR - {e}")
    
    client.close()
    
except Exception as e:
    print(f"Failed to connect to InfluxDB: {e}")
    print("Make sure the thesis demo is running with Docker services active.")