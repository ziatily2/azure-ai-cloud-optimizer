#!/usr/bin/env python3
"""
COMPREHENSIVE SYSTEM TESTING SUITE
Tests all components of the Azure AI Cloud Optimizer
Validates dashboards, data flow, and system integration
"""

import sys
import time
import requests
import subprocess
from datetime import datetime, timezone
from typing import Dict, List, Any, Tuple
import json

try:
    from influxdb_client import InfluxDBClient
    INFLUXDB_AVAILABLE = True
except ImportError:
    print("ERROR: InfluxDB client not available. Run: pip install influxdb-client")
    sys.exit(1)

class SystemTester:
    """Comprehensive system testing suite"""
    
    def __init__(self):
        # Service endpoints
        self.influxdb_url = "http://localhost:8086"
        self.influxdb_token = "azure-cloud-token-123456789"
        self.influxdb_org = "azure-cloud-org"
        self.bucket = "metrics"
        
        self.grafana_url = "http://localhost:3000"
        self.grafana_user = "admin"
        self.grafana_password = "admin"
        
        # Test results
        self.test_results = {
            "services": {},
            "data": {},
            "dashboards": {},
            "integration": {},
            "summary": {"passed": 0, "failed": 0, "warnings": 0}
        }
    
    def log_test(self, category: str, test_name: str, passed: bool, message: str = "", warning: bool = False):
        """Log test result"""
        status = "⚠️  WARNING" if warning else ("✅ PASS" if passed else "❌ FAIL")
        print(f"{status} {category}: {test_name} - {message}")
        
        if category not in self.test_results:
            self.test_results[category] = {}
        
        self.test_results[category][test_name] = {
            "passed": passed,
            "message": message,
            "warning": warning
        }
        
        if warning:
            self.test_results["summary"]["warnings"] += 1
        elif passed:
            self.test_results["summary"]["passed"] += 1
        else:
            self.test_results["summary"]["failed"] += 1
    
    def test_service_connectivity(self) -> bool:
        """Test connectivity to all required services"""
        print("\n" + "="*60)
        print("TESTING SERVICE CONNECTIVITY")
        print("="*60)
        
        all_passed = True
        
        # Test InfluxDB
        try:
            response = requests.get(f"{self.influxdb_url}/health", timeout=10)
            if response.status_code == 200 and response.json().get("status") == "pass":
                self.log_test("services", "InfluxDB Health", True, "Service healthy")
            else:
                self.log_test("services", "InfluxDB Health", False, f"Status: {response.status_code}")
                all_passed = False
        except Exception as e:
            self.log_test("services", "InfluxDB Health", False, f"Connection failed: {e}")
            all_passed = False
        
        # Test InfluxDB authentication
        try:
            client = InfluxDBClient(url=self.influxdb_url, token=self.influxdb_token, org=self.influxdb_org)
            ready = client.ready()
            if ready:
                self.log_test("services", "InfluxDB Auth", True, "Authentication successful")
            else:
                self.log_test("services", "InfluxDB Auth", False, "Authentication failed")
                all_passed = False
            client.close()
        except Exception as e:
            self.log_test("services", "InfluxDB Auth", False, f"Auth failed: {e}")
            all_passed = False
        
        # Test Grafana
        try:
            response = requests.get(f"{self.grafana_url}/api/health", timeout=10)
            if response.status_code == 200:
                health = response.json()
                if health.get("database") == "ok":
                    self.log_test("services", "Grafana Health", True, "Service healthy")
                else:
                    self.log_test("services", "Grafana Health", False, f"Database issue: {health}")
                    all_passed = False
            else:
                self.log_test("services", "Grafana Health", False, f"Status: {response.status_code}")
                all_passed = False
        except Exception as e:
            self.log_test("services", "Grafana Health", False, f"Connection failed: {e}")
            all_passed = False
        
        # Test Grafana authentication
        try:
            response = requests.post(
                f"{self.grafana_url}/api/auth/keys",
                auth=(self.grafana_user, self.grafana_password),
                json={"name": "test-key", "role": "Viewer"},
                timeout=10
            )
            if response.status_code in [200, 409]:  # 409 = key already exists
                self.log_test("services", "Grafana Auth", True, "Authentication successful")
                # Clean up test key
                if response.status_code == 200:
                    key_id = response.json().get("id")
                    if key_id:
                        requests.delete(
                            f"{self.grafana_url}/api/auth/keys/{key_id}",
                            auth=(self.grafana_user, self.grafana_password)
                        )
            else:
                self.log_test("services", "Grafana Auth", False, f"Auth failed: {response.status_code}")
                all_passed = False
        except Exception as e:
            self.log_test("services", "Grafana Auth", False, f"Auth test failed: {e}")
            all_passed = False
        
        return all_passed
    
    def test_data_availability(self) -> bool:
        """Test data availability in InfluxDB"""
        print("\n" + "="*60)
        print("TESTING DATA AVAILABILITY")
        print("="*60)
        
        all_passed = True
        
        try:
            client = InfluxDBClient(url=self.influxdb_url, token=self.influxdb_token, org=self.influxdb_org)
            query_api = client.query_api()
            
            # Required measurements for dashboards
            required_measurements = {
                "business_metrics": ["monthly_cost_savings", "roi_percentage", "uptime_percentage"],
                "performance_metrics": ["response_time_ms"],
                "vm_metrics": ["cpu_usage", "memory_usage"],
                "model_predictions": ["predicted_cpu", "predicted_memory", "accuracy"],
                "anomaly_detection": ["anomaly_score", "is_anomaly"],
                "scaling_actions": ["action_count"],
                "cost_impact": ["hourly_cost_change"]
            }
            
            for measurement, required_fields in required_measurements.items():
                # Test measurement exists
                query = f'''
                from(bucket: "{self.bucket}")
                |> range(start: -1h)
                |> filter(fn: (r) => r._measurement == "{measurement}")
                |> limit(n: 1)
                '''
                
                result = query_api.query(org=self.influxdb_org, query=query)
                has_data = any(len(table.records) > 0 for table in result)
                
                if has_data:
                    self.log_test("data", f"{measurement}_exists", True, "Data found")
                    
                    # Test required fields exist
                    for field in required_fields:
                        field_query = f'''
                        from(bucket: "{self.bucket}")
                        |> range(start: -1h)
                        |> filter(fn: (r) => r._measurement == "{measurement}")
                        |> filter(fn: (r) => r._field == "{field}")
                        |> limit(n: 1)
                        '''
                        
                        field_result = query_api.query(org=self.influxdb_org, query=field_query)
                        field_has_data = any(len(table.records) > 0 for table in field_result)
                        
                        if field_has_data:
                            self.log_test("data", f"{measurement}_{field}", True, "Field data available")
                        else:
                            self.log_test("data", f"{measurement}_{field}", False, "Field missing or no data")
                            all_passed = False
                else:
                    self.log_test("data", f"{measurement}_exists", False, "No data found")
                    all_passed = False
                    
                    # Mark all fields as missing
                    for field in required_fields:
                        self.log_test("data", f"{measurement}_{field}", False, "Measurement missing")
            
            client.close()
            
        except Exception as e:
            self.log_test("data", "InfluxDB_Query", False, f"Query failed: {e}")
            all_passed = False
        
        return all_passed
    
    def test_dashboard_access(self) -> bool:
        """Test dashboard accessibility"""
        print("\n" + "="*60)
        print("TESTING DASHBOARD ACCESS")
        print("="*60)
        
        all_passed = True
        
        dashboards = {
            "executive-overview": "Executive Overview Dashboard",
            "advanced-ml-dashboard": "Advanced ML Dashboard"
        }
        
        for dashboard_id, dashboard_name in dashboards.items():
            try:
                response = requests.get(
                    f"{self.grafana_url}/api/dashboards/uid/{dashboard_id}",
                    auth=(self.grafana_user, self.grafana_password),
                    timeout=10
                )
                
                if response.status_code == 200:
                    dashboard_data = response.json()
                    if dashboard_data.get("dashboard"):
                        self.log_test("dashboards", f"{dashboard_id}_access", True, f"{dashboard_name} accessible")
                        
                        # Test dashboard has panels
                        panels = dashboard_data["dashboard"].get("panels", [])
                        if panels:
                            self.log_test("dashboards", f"{dashboard_id}_panels", True, f"{len(panels)} panels found")
                        else:
                            self.log_test("dashboards", f"{dashboard_id}_panels", False, "No panels found")
                            all_passed = False
                    else:
                        self.log_test("dashboards", f"{dashboard_id}_access", False, "Invalid dashboard data")
                        all_passed = False
                else:
                    self.log_test("dashboards", f"{dashboard_id}_access", False, f"HTTP {response.status_code}")
                    all_passed = False
                    
            except Exception as e:
                self.log_test("dashboards", f"{dashboard_id}_access", False, f"Request failed: {e}")
                all_passed = False
        
        return all_passed
    
    def test_data_freshness(self) -> bool:
        """Test that data is recent and updating"""
        print("\n" + "="*60)
        print("TESTING DATA FRESHNESS")
        print("="*60)
        
        all_passed = True
        
        try:
            client = InfluxDBClient(url=self.influxdb_url, token=self.influxdb_token, org=self.influxdb_org)
            query_api = client.query_api()
            
            # Test data recency (should have data from last 30 minutes)
            query = f'''
            from(bucket: "{self.bucket}")
            |> range(start: -30m)
            |> limit(n: 1)
            '''
            
            result = query_api.query(org=self.influxdb_org, query=query)
            has_recent_data = any(len(table.records) > 0 for table in result)
            
            if has_recent_data:
                self.log_test("integration", "data_freshness", True, "Recent data available")
            else:
                self.log_test("integration", "data_freshness", False, "No recent data (older than 30 minutes)")
                all_passed = False
            
            # Test multiple measurements have data
            measurements = ["vm_metrics", "business_metrics", "performance_metrics"]
            for measurement in measurements:
                query = f'''
                from(bucket: "{self.bucket}")
                |> range(start: -1h)
                |> filter(fn: (r) => r._measurement == "{measurement}")
                |> limit(n: 1)
                '''
                
                result = query_api.query(org=self.influxdb_org, query=query)
                has_data = any(len(table.records) > 0 for table in result)
                
                if has_data:
                    self.log_test("integration", f"{measurement}_recent", True, "Recent data available")
                else:
                    self.log_test("integration", f"{measurement}_recent", False, "No recent data")
                    # Don't fail completely - might be expected for some measurements
                    self.test_results[f"{measurement}_recent"] = {"warning": True}
            
            client.close()
            
        except Exception as e:
            self.log_test("integration", "data_freshness_test", False, f"Test failed: {e}")
            all_passed = False
        
        return all_passed
    
    def test_end_to_end_workflow(self) -> bool:
        """Test end-to-end data flow"""
        print("\n" + "="*60)
        print("TESTING END-TO-END WORKFLOW")
        print("="*60)
        
        all_passed = True
        
        try:
            # Test data population script
            try:
                result = subprocess.run([
                    sys.executable, "populate_all_dashboard_data.py"
                ], capture_output=True, text=True, timeout=30, input="n\n")
                
                if result.returncode == 0:
                    self.log_test("integration", "data_population", True, "Data population successful")
                else:
                    self.log_test("integration", "data_population", False, f"Population failed: {result.stderr}")
                    all_passed = False
                    
            except subprocess.TimeoutExpired:
                self.log_test("integration", "data_population", False, "Population script timed out")
                all_passed = False
            except Exception as e:
                self.log_test("integration", "data_population", False, f"Population test failed: {e}")
                all_passed = False
            
            # Test diagnostic script
            try:
                result = subprocess.run([
                    sys.executable, "debug_dashboard_issues.py"
                ], capture_output=True, text=True, timeout=30)
                
                if result.returncode == 0:
                    self.log_test("integration", "diagnostics", True, "Diagnostics passed")
                else:
                    self.log_test("integration", "diagnostics", False, f"Diagnostics found issues")
                    # Don't fail - diagnostics might find expected issues
                    
            except Exception as e:
                self.log_test("integration", "diagnostics", False, f"Diagnostic test failed: {e}")
        
        except Exception as e:
            self.log_test("integration", "workflow_test", False, f"Workflow test failed: {e}")
            all_passed = False
        
        return all_passed
    
    def generate_report(self) -> Dict[str, Any]:
        """Generate comprehensive test report"""
        print("\n" + "="*80)
        print("COMPREHENSIVE TEST REPORT")
        print("="*80)
        
        summary = self.test_results["summary"]
        total_tests = summary["passed"] + summary["failed"] + summary["warnings"]
        
        print(f"\nTest Summary:")
        print(f"  Total Tests: {total_tests}")
        print(f"  ✅ Passed: {summary['passed']}")
        print(f"  ❌ Failed: {summary['failed']}")
        print(f"  ⚠️  Warnings: {summary['warnings']}")
        
        success_rate = (summary["passed"] / total_tests * 100) if total_tests > 0 else 0
        print(f"  Success Rate: {success_rate:.1f}%")
        
        # Detailed results by category
        for category, tests in self.test_results.items():
            if category == "summary":
                continue
                
            print(f"\n{category.upper()} Tests:")
            for test_name, result in tests.items():
                status = "⚠️ " if result.get("warning") else ("✅" if result["passed"] else "❌")
                print(f"  {status} {test_name}: {result['message']}")
        
        # Recommendations
        print(f"\nRecommendations:")
        if summary["failed"] == 0:
            print("  🎉 All critical tests passed! System is ready for use.")
        else:
            print("  🔧 Fix failed tests before using the system:")
            for category, tests in self.test_results.items():
                if category == "summary":
                    continue
                for test_name, result in tests.items():
                    if not result["passed"] and not result.get("warning"):
                        print(f"    - Fix {category}/{test_name}: {result['message']}")
        
        if summary["warnings"] > 0:
            print("  ⚠️  Address warnings for optimal performance:")
            for category, tests in self.test_results.items():
                if category == "summary":
                    continue
                for test_name, result in tests.items():
                    if result.get("warning"):
                        print(f"    - Check {category}/{test_name}: {result['message']}")
        
        # System status
        print(f"\nSystem Status:")
        if summary["failed"] == 0:
            print("  🟢 SYSTEM READY - All critical components working")
        elif summary["failed"] <= 2:
            print("  🟡 SYSTEM PARTIAL - Some issues detected but may still work")
        else:
            print("  🔴 SYSTEM NOT READY - Multiple critical issues detected")
        
        return {
            "summary": summary,
            "success_rate": success_rate,
            "system_ready": summary["failed"] == 0,
            "details": self.test_results
        }
    
    def run_all_tests(self) -> bool:
        """Run all system tests"""
        print("AZURE AI CLOUD OPTIMIZER - COMPREHENSIVE SYSTEM TESTING")
        print("="*80)
        print("Testing all components: services, data, dashboards, and integration")
        print("="*80)
        
        start_time = datetime.now()
        
        # Run test suites
        service_ok = self.test_service_connectivity()
        data_ok = self.test_data_availability()
        dashboard_ok = self.test_dashboard_access()
        freshness_ok = self.test_data_freshness()
        workflow_ok = self.test_end_to_end_workflow()
        
        # Generate report
        report = self.generate_report()
        
        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()
        print(f"\nTesting completed in {duration:.1f} seconds")
        
        return report["system_ready"]

def main():
    """Main test execution"""
    tester = SystemTester()
    
    try:
        system_ready = tester.run_all_tests()
        
        # Exit codes
        if system_ready:
            print(f"\n🎉 SUCCESS: System is ready for use!")
            return 0
        else:
            print(f"\n🔧 ISSUES DETECTED: Fix problems above before using system")
            return 1
            
    except KeyboardInterrupt:
        print("\nTesting interrupted by user")
        return 130
    except Exception as e:
        print(f"\nTesting failed with error: {e}")
        return 1

if __name__ == "__main__":
    sys.exit(main())