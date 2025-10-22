#!/usr/bin/env python3
"""
DEBUG DASHBOARD ISSUES - Comprehensive Diagnostic Tool
Identifies and reports all potential dashboard data issues
"""

import sys
import json
import time
from datetime import datetime, timezone, timedelta
from typing import Dict, List, Any, Optional

try:
    from influxdb_client import InfluxDBClient, Point, WritePrecision
    from influxdb_client.client.query_api import QueryApi
    INFLUXDB_AVAILABLE = True
except ImportError:
    print("ERROR: InfluxDB client not available. Run: pip install influxdb-client")
    sys.exit(1)

try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False

class DashboardDebugger:
    """Comprehensive dashboard debugging and validation tool"""
    
    def __init__(self):
        # InfluxDB connection
        self.url = "http://localhost:8086"
        self.token = "azure-cloud-token-123456789"
        self.org = "azure-cloud-org"
        self.bucket = "metrics"
        
        # Grafana connection
        self.grafana_url = "http://localhost:3000"
        self.grafana_admin = "admin"
        self.grafana_password = "admin"
        
        self.client = None
        self.query_api = None
        
        # Dashboard requirements (what each dashboard expects)
        self.dashboard_requirements = {
            "executive-overview": {
                "measurements": {
                    "business_metrics": ["monthly_cost_savings", "roi_percentage", "uptime_percentage"],
                    "performance_metrics": ["response_time_ms"],
                    "vm_metrics": ["cpu_usage", "memory_usage"]
                },
                "panels": [
                    {"title": "Monthly Cost Savings", "query_field": "monthly_cost_savings"},
                    {"title": "ROI Percentage", "query_field": "roi_percentage"},
                    {"title": "Response Time", "query_field": "response_time_ms"},
                    {"title": "System Uptime", "query_field": "uptime_percentage"}
                ]
            },
            "advanced-ml-dashboard": {
                "measurements": {
                    "model_predictions": ["predicted_cpu", "predicted_memory", "accuracy"],
                    "anomaly_detection": ["anomaly_score", "is_anomaly"],
                    "scaling_actions": ["action_count", "reasoning"],
                    "cost_impact": ["hourly_cost_change", "daily_cost_change"]
                },
                "panels": [
                    {"title": "ML Model CPU Predictions", "query_field": "predicted_cpu"},
                    {"title": "ML Model Memory Predictions", "query_field": "predicted_memory"},
                    {"title": "Anomaly Detection Score", "query_field": "anomaly_score"},
                    {"title": "Anomaly Status", "query_field": "is_anomaly"},
                    {"title": "Recent Scaling Actions", "query_field": "action_count"},
                    {"title": "Real-Time Cost Impact", "query_field": "hourly_cost_change"}
                ]
            }
        }
    
    def connect_services(self) -> Dict[str, bool]:
        """Test connections to all services"""
        print("=" * 60)
        print("SERVICE CONNECTION TEST")
        print("=" * 60)
        
        connections = {
            "influxdb": False,
            "grafana": False,
            "docker": False
        }
        
        # Test InfluxDB
        try:
            self.client = InfluxDBClient(url=self.url, token=self.token, org=self.org)
            self.query_api = self.client.query_api()
            ready = self.client.ready()
            
            if ready:
                print("✅ InfluxDB: Connected and ready")
                connections["influxdb"] = True
            else:
                print("❌ InfluxDB: Not ready")
                
        except Exception as e:
            print(f"❌ InfluxDB: Connection failed - {e}")
        
        # Test Grafana
        if REQUESTS_AVAILABLE:
            try:
                response = requests.get(f"{self.grafana_url}/api/health", timeout=5)
                if response.status_code == 200:
                    print("✅ Grafana: Service accessible")
                    connections["grafana"] = True
                else:
                    print(f"❌ Grafana: Service returned {response.status_code}")
            except Exception as e:
                print(f"❌ Grafana: Connection failed - {e}")
        else:
            print("⚠️  Grafana: Cannot test (requests library not available)")
        
        # Test Docker (by checking if services are responding)
        try:
            # If InfluxDB and Grafana are both accessible, Docker is likely running
            if connections["influxdb"] and connections["grafana"]:
                print("✅ Docker: Services appear to be running")
                connections["docker"] = True
            else:
                print("❌ Docker: Services not accessible (may not be running)")
        except Exception as e:
            print(f"❌ Docker: Could not verify - {e}")
        
        return connections
    
    def check_influxdb_data(self) -> Dict[str, Any]:
        """Comprehensive InfluxDB data validation"""
        print("\n" + "=" * 60)
        print("INFLUXDB DATA VALIDATION")
        print("=" * 60)
        
        if not self.client:
            print("❌ InfluxDB client not available")
            return {"status": "failed", "reason": "no_connection"}
        
        data_status = {
            "measurements": {},
            "total_points": 0,
            "time_range": {},
            "field_analysis": {}
        }
        
        # Check each required measurement
        all_measurements = set()
        for dashboard, requirements in self.dashboard_requirements.items():
            all_measurements.update(requirements["measurements"].keys())
        
        for measurement in all_measurements:
            try:
                # Count total points
                count_query = f'''
                from(bucket: "{self.bucket}")
                |> range(start: -24h)
                |> filter(fn: (r) => r._measurement == "{measurement}")
                |> count()
                '''
                
                result = self.query_api.query(org=self.org, query=count_query)
                count = 0
                for table in result:
                    for record in table.records:
                        count += record.get_value()
                
                data_status["measurements"][measurement] = {
                    "point_count": count,
                    "status": "✅ OK" if count > 0 else "❌ NO DATA"
                }
                data_status["total_points"] += count
                
                print(f"{data_status['measurements'][measurement]['status']} {measurement}: {count} points")
                
                # Get field list if data exists
                if count > 0:
                    fields_query = f'''
                    from(bucket: "{self.bucket}")
                    |> range(start: -1h)
                    |> filter(fn: (r) => r._measurement == "{measurement}")
                    |> limit(n: 1)
                    '''
                    
                    result = self.query_api.query(org=self.org, query=fields_query)
                    fields = set()
                    for table in result:
                        for record in table.records:
                            fields.add(record.get_field())
                    
                    data_status["field_analysis"][measurement] = list(fields)
                
            except Exception as e:
                print(f"❌ {measurement}: Query failed - {e}")
                data_status["measurements"][measurement] = {
                    "point_count": 0,
                    "status": "❌ QUERY FAILED",
                    "error": str(e)
                }
        
        # Get time range of data
        try:
            time_query = f'''
            from(bucket: "{self.bucket}")
            |> range(start: -7d)
            |> first()
            |> keep(columns: ["_time"])
            '''
            
            result = self.query_api.query(org=self.org, query=time_query)
            for table in result:
                for record in table.records:
                    data_status["time_range"]["earliest"] = record.get_time()
                    break
        except:
            data_status["time_range"]["earliest"] = "unknown"
        
        print(f"\nTotal data points in last 24h: {data_status['total_points']}")
        return data_status
    
    def validate_dashboard_queries(self) -> Dict[str, Any]:
        """Validate that dashboard queries will work"""
        print("\n" + "=" * 60)
        print("DASHBOARD QUERY VALIDATION")
        print("=" * 60)
        
        if not self.query_api:
            print("❌ Cannot validate queries - no InfluxDB connection")
            return {"status": "failed"}
        
        validation_results = {}
        
        for dashboard_id, requirements in self.dashboard_requirements.items():
            print(f"\n--- {dashboard_id.upper()} DASHBOARD ---")
            dashboard_results = {"panels": {}, "status": "ok"}
            
            for panel in requirements["panels"]:
                panel_title = panel["title"]
                field_name = panel["query_field"]
                
                # Find which measurement this field should be in
                measurement_name = None
                for measurement, fields in requirements["measurements"].items():
                    if field_name in fields:
                        measurement_name = measurement
                        break
                
                if not measurement_name:
                    print(f"❌ {panel_title}: Field '{field_name}' not found in any measurement")
                    dashboard_results["panels"][panel_title] = {
                        "status": "failed",
                        "error": f"Field '{field_name}' not mapped to measurement"
                    }
                    dashboard_results["status"] = "error"
                    continue
                
                # Test query for this panel
                try:
                    test_query = f'''
                    from(bucket: "{self.bucket}")
                    |> range(start: -1h)
                    |> filter(fn: (r) => r._measurement == "{measurement_name}")
                    |> filter(fn: (r) => r._field == "{field_name}")
                    |> last()
                    '''
                    
                    result = self.query_api.query(org=self.org, query=test_query)
                    has_data = False
                    latest_value = None
                    
                    for table in result:
                        for record in table.records:
                            has_data = True
                            latest_value = record.get_value()
                            break
                    
                    if has_data:
                        print(f"✅ {panel_title}: Query OK (latest: {latest_value})")
                        dashboard_results["panels"][panel_title] = {
                            "status": "ok",
                            "latest_value": latest_value,
                            "measurement": measurement_name
                        }
                    else:
                        print(f"⚠️  {panel_title}: Query works but no data found")
                        dashboard_results["panels"][panel_title] = {
                            "status": "no_data",
                            "measurement": measurement_name
                        }
                        if dashboard_results["status"] == "ok":
                            dashboard_results["status"] = "warning"
                
                except Exception as e:
                    print(f"❌ {panel_title}: Query failed - {e}")
                    dashboard_results["panels"][panel_title] = {
                        "status": "query_failed",
                        "error": str(e),
                        "measurement": measurement_name
                    }
                    dashboard_results["status"] = "error"
            
            validation_results[dashboard_id] = dashboard_results
        
        return validation_results
    
    def analyze_field_mismatches(self, data_status: Dict[str, Any]) -> List[str]:
        """Analyze field name mismatches between data and dashboard expectations"""
        print("\n" + "=" * 60)
        print("FIELD MISMATCH ANALYSIS")
        print("=" * 60)
        
        issues = []
        
        for dashboard_id, requirements in self.dashboard_requirements.items():
            print(f"\n--- {dashboard_id.upper()} DASHBOARD ---")
            
            for measurement, expected_fields in requirements["measurements"].items():
                if measurement in data_status.get("field_analysis", {}):
                    actual_fields = set(data_status["field_analysis"][measurement])
                    expected_fields_set = set(expected_fields)
                    
                    missing_fields = expected_fields_set - actual_fields
                    extra_fields = actual_fields - expected_fields_set
                    
                    if missing_fields:
                        issue = f"{dashboard_id}: Missing fields in {measurement}: {missing_fields}"
                        print(f"❌ {issue}")
                        issues.append(issue)
                    
                    if extra_fields:
                        print(f"ℹ️  {measurement}: Extra fields available: {extra_fields}")
                    
                    if not missing_fields and not extra_fields:
                        print(f"✅ {measurement}: All expected fields present")
                
                else:
                    issue = f"{dashboard_id}: Measurement {measurement} has no data"
                    print(f"❌ {issue}")
                    issues.append(issue)
        
        return issues
    
    def generate_fix_recommendations(self, issues: List[str], validation_results: Dict[str, Any]) -> List[str]:
        """Generate specific recommendations to fix identified issues"""
        print("\n" + "=" * 60)
        print("FIX RECOMMENDATIONS")
        print("=" * 60)
        
        recommendations = []
        
        # Service connection issues
        connections = self.connect_services()
        if not connections.get("docker", False):
            rec = "1. START DOCKER SERVICES: Run 'docker-compose up -d' to start all services"
            print(rec)
            recommendations.append(rec)
        
        if not connections.get("influxdb", False):
            rec = "2. FIX INFLUXDB: Check if InfluxDB container is running and accessible on port 8086"
            print(rec)
            recommendations.append(rec)
        
        if not connections.get("grafana", False):
            rec = "3. FIX GRAFANA: Check if Grafana container is running and accessible on port 3000"
            print(rec)
            recommendations.append(rec)
        
        # Data issues
        has_data_issues = False
        for dashboard_id, result in validation_results.items():
            if result.get("status") in ["error", "warning"]:
                has_data_issues = True
                break
        
        if has_data_issues or issues:
            rec = "4. POPULATE DATA: Run 'python populate_all_dashboard_data.py' to generate all required data"
            print(rec)
            recommendations.append(rec)
        
        # Field mismatch issues
        if issues:
            rec = "5. FIX FIELD NAMES: The data population script addresses field naming mismatches"
            print(rec)
            recommendations.append(rec)
        
        # Specific query issues
        query_issues = []
        for dashboard_id, result in validation_results.items():
            for panel, panel_result in result.get("panels", {}).items():
                if panel_result.get("status") == "query_failed":
                    query_issues.append(f"{dashboard_id}/{panel}")
        
        if query_issues:
            rec = f"6. DEBUG QUERIES: Check specific panel queries for: {', '.join(query_issues)}"
            print(rec)
            recommendations.append(rec)
        
        return recommendations
    
    def run_full_diagnostic(self) -> Dict[str, Any]:
        """Run complete diagnostic suite"""
        print("AZURE AI CLOUD OPTIMIZER - DASHBOARD DIAGNOSTIC TOOL")
        print("=" * 60)
        print("Analyzing all dashboard issues and generating fix recommendations")
        print("=" * 60)
        
        # Step 1: Test service connections
        connections = self.connect_services()
        
        # Step 2: Check InfluxDB data
        data_status = self.check_influxdb_data()
        
        # Step 3: Validate dashboard queries
        validation_results = self.validate_dashboard_queries()
        
        # Step 4: Analyze field mismatches
        issues = self.analyze_field_mismatches(data_status)
        
        # Step 5: Generate fix recommendations
        recommendations = self.generate_fix_recommendations(issues, validation_results)
        
        # Summary report
        print("\n" + "=" * 60)
        print("DIAGNOSTIC SUMMARY")
        print("=" * 60)
        
        total_issues = len(issues)
        if total_issues == 0 and all(connections.values()):
            print("✅ ALL SYSTEMS OPERATIONAL - No issues detected")
        else:
            print(f"⚠️  {total_issues} issues detected")
            print(f"📋 {len(recommendations)} recommendations generated")
        
        return {
            "connections": connections,
            "data_status": data_status,
            "validation_results": validation_results,
            "issues": issues,
            "recommendations": recommendations,
            "summary": {
                "total_issues": total_issues,
                "services_ok": all(connections.values()),
                "data_ok": data_status.get("total_points", 0) > 0
            }
        }

def main():
    """Main diagnostic execution"""
    debugger = DashboardDebugger()
    
    try:
        # Run full diagnostic
        results = debugger.run_full_diagnostic()
        
        # Exit code based on results
        if results["summary"]["total_issues"] == 0:
            return 0  # Success
        else:
            print(f"\nRun recommended fixes and re-run this diagnostic to verify.")
            return 1  # Issues found
            
    except KeyboardInterrupt:
        print("\nDiagnostic interrupted by user")
        return 130
    except Exception as e:
        print(f"\nDiagnostic failed with error: {e}")
        return 1
    finally:
        if debugger.client:
            debugger.client.close()

if __name__ == "__main__":
    sys.exit(main())