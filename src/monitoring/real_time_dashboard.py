#!/usr/bin/env python3
"""
Real-Time Dashboard Service
Advanced real-time monitoring dashboard with WebSocket support
"""

import logging
import json
import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
import uuid

# Web framework
from flask import Flask, render_template_string, jsonify, request
from flask_socketio import SocketIO, emit, join_room, leave_room
import threading

# Data processing
import pandas as pd
import numpy as np

# Database
from influxdb_client import InfluxDBClient, Point, WritePrecision

from ..config.basic_config import get_config
from ..analytics.business_intelligence import get_bi_service
from ..ml.intelligent_automation_engine import get_intelligent_automation_engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class DashboardWidget:
    """Dashboard widget configuration"""
    widget_id: str
    title: str
    widget_type: str  # 'metric', 'chart', 'table', 'gauge', 'status'
    data_source: str
    refresh_interval: int  # seconds
    config: Dict[str, Any]
    position: Dict[str, int]  # x, y, width, height

@dataclass
class RealTimeMetric:
    """Real-time metric data point"""
    metric_id: str
    name: str
    value: float
    unit: str
    timestamp: datetime
    status: str  # 'normal', 'warning', 'critical'
    trend: str  # 'up', 'down', 'stable'
    change_percent: float

@dataclass
class AlertNotification:
    """Real-time alert notification"""
    alert_id: str
    title: str
    message: str
    severity: str  # 'info', 'warning', 'error', 'critical'
    timestamp: datetime
    source: str
    acknowledged: bool = False

class RealTimeDashboard:
    """Real-time dashboard service with WebSocket support"""
    
    def __init__(self):
        self.config = get_config()
        self.bi_service = get_bi_service()
        self.automation_engine = get_intelligent_automation_engine()
        
        # Flask app and SocketIO
        self.app = Flask(__name__)
        self.app.config['SECRET_KEY'] = 'azure-dashboard-secret-key'
        self.socketio = SocketIO(self.app, cors_allowed_origins="*", async_mode='threading')
        
        # Dashboard state
        self.active_connections = set()
        self.dashboard_layouts = {}
        self.real_time_metrics = {}
        self.alert_notifications = []
        
        # Data cache
        self.metrics_cache = {}
        self.last_update = None
        
        # InfluxDB connection
        self.influx_client = None
        self._connect_to_influx()
        
        # Initialize routes and socket events
        self._setup_routes()
        self._setup_socket_events()
        
        # Start background tasks
        self.background_tasks_running = False
        
        logger.info("Real-Time Dashboard initialized")
    
    def _connect_to_influx(self):
        """Connect to InfluxDB for real-time data"""
        try:
            self.influx_client = InfluxDBClient(
                url="http://localhost:8086",
                token="azure-cloud-token-123456789",
                org="azure-cloud-org"
            )
            logger.info("Connected to InfluxDB for real-time data")
        except Exception as e:
            logger.error(f"Failed to connect to InfluxDB: {e}")
    
    def _setup_routes(self):
        """Setup Flask routes"""
        
        @self.app.route('/')
        def dashboard_home():
            """Main dashboard page"""
            return render_template_string(self._get_dashboard_template())
        
        @self.app.route('/api/dashboard/layout/<layout_id>')
        def get_dashboard_layout(layout_id):
            """Get dashboard layout configuration"""
            layout = self.dashboard_layouts.get(layout_id, self._get_default_layout())
            return jsonify(layout)
        
        @self.app.route('/api/dashboard/layout/<layout_id>', methods=['POST'])
        def save_dashboard_layout(layout_id):
            """Save dashboard layout configuration"""
            try:
                layout_data = request.json
                self.dashboard_layouts[layout_id] = layout_data
                return jsonify({"success": True})
            except Exception as e:
                return jsonify({"error": str(e)}), 400
        
        @self.app.route('/api/metrics/current')
        def get_current_metrics():
            """Get current real-time metrics"""
            return jsonify({
                metric_id: asdict(metric) for metric_id, metric in self.real_time_metrics.items()
            })
        
        @self.app.route('/api/alerts/active')
        def get_active_alerts():
            """Get active alert notifications"""
            active_alerts = [
                asdict(alert) for alert in self.alert_notifications
                if not alert.acknowledged
            ]
            return jsonify(active_alerts)
        
        @self.app.route('/api/automation/status')
        def get_automation_status():
            """Get intelligent automation status"""
            try:
                status = asyncio.run(self.automation_engine.get_automation_status())
                return jsonify(status)
            except Exception as e:
                return jsonify({"error": str(e)}), 500
    
    def _setup_socket_events(self):
        """Setup SocketIO event handlers"""
        
        @self.socketio.on('connect')
        def handle_connect():
            """Handle client connection"""
            client_id = request.sid
            self.active_connections.add(client_id)
            logger.info(f"Client connected: {client_id}")
            
            # Send initial data
            emit('initial_data', {
                'metrics': {
                    metric_id: asdict(metric) for metric_id, metric in self.real_time_metrics.items()
                },
                'alerts': [
                    asdict(alert) for alert in self.alert_notifications[-10:]  # Last 10 alerts
                ]
            })
        
        @self.socketio.on('disconnect')
        def handle_disconnect():
            """Handle client disconnection"""
            client_id = request.sid
            self.active_connections.discard(client_id)
            logger.info(f"Client disconnected: {client_id}")
        
        @self.socketio.on('join_room')
        def handle_join_room(data):
            """Handle room join for targeted updates"""
            room = data.get('room', 'general')
            join_room(room)
            emit('status', {'msg': f'Joined room: {room}'})
        
        @self.socketio.on('leave_room')
        def handle_leave_room(data):
            """Handle room leave"""
            room = data.get('room', 'general')
            leave_room(room)
            emit('status', {'msg': f'Left room: {room}'})
        
        @self.socketio.on('acknowledge_alert')
        def handle_acknowledge_alert(data):
            """Handle alert acknowledgment"""
            alert_id = data.get('alert_id')
            if alert_id:
                for alert in self.alert_notifications:
                    if alert.alert_id == alert_id:
                        alert.acknowledged = True
                        # Broadcast acknowledgment
                        self.socketio.emit('alert_acknowledged', {'alert_id': alert_id})
                        break
        
        @self.socketio.on('request_widget_data')
        def handle_widget_data_request(data):
            """Handle widget-specific data request"""
            widget_id = data.get('widget_id')
            widget_type = data.get('widget_type')
            
            try:
                widget_data = self._get_widget_data(widget_id, widget_type)
                emit('widget_data', {
                    'widget_id': widget_id,
                    'data': widget_data
                })
            except Exception as e:
                emit('widget_error', {
                    'widget_id': widget_id,
                    'error': str(e)
                })
    
    def _get_dashboard_template(self) -> str:
        """Get HTML template for the dashboard"""
        return """
        <!DOCTYPE html>
        <html lang="en">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Azure AI Cloud Optimizer - Real-Time Dashboard</title>
            <script src="https://cdnjs.cloudflare.com/ajax/libs/socket.io/4.0.1/socket.io.js"></script>
            <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
            <script src="https://unpkg.com/gridstack@7.2.3/dist/gridstack-all.js"></script>
            <link rel="stylesheet" href="https://unpkg.com/gridstack@7.2.3/dist/gridstack.min.css"/>
            <style>
                body {
                    font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
                    margin: 0;
                    padding: 0;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: #333;
                }
                .header {
                    background: rgba(255, 255, 255, 0.95);
                    padding: 15px 20px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                }
                .header h1 {
                    margin: 0;
                    color: #2c3e50;
                    font-size: 24px;
                }
                .status-bar {
                    display: flex;
                    gap: 20px;
                    align-items: center;
                }
                .status-indicator {
                    display: flex;
                    align-items: center;
                    gap: 5px;
                    padding: 5px 10px;
                    border-radius: 15px;
                    font-size: 12px;
                    font-weight: bold;
                }
                .status-online {
                    background: #27ae60;
                    color: white;
                }
                .dashboard-container {
                    padding: 20px;
                    min-height: calc(100vh - 80px);
                }
                .grid-stack {
                    background: transparent;
                }
                .grid-stack-item-content {
                    background: rgba(255, 255, 255, 0.95);
                    border-radius: 10px;
                    padding: 15px;
                    box-shadow: 0 4px 15px rgba(0,0,0,0.1);
                    border: 1px solid rgba(255,255,255,0.2);
                }
                .widget-header {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    margin-bottom: 15px;
                    padding-bottom: 10px;
                    border-bottom: 2px solid #ecf0f1;
                }
                .widget-title {
                    font-size: 18px;
                    font-weight: bold;
                    color: #2c3e50;
                }
                .metric-value {
                    font-size: 36px;
                    font-weight: bold;
                    color: #3498db;
                    text-align: center;
                    margin: 20px 0;
                }
                .metric-unit {
                    font-size: 14px;
                    color: #7f8c8d;
                    margin-left: 5px;
                }
                .metric-trend {
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-size: 14px;
                    margin-top: 10px;
                }
                .trend-up { color: #e74c3c; }
                .trend-down { color: #27ae60; }
                .trend-stable { color: #f39c12; }
                .alert-panel {
                    max-height: 300px;
                    overflow-y: auto;
                }
                .alert-item {
                    padding: 10px;
                    margin: 5px 0;
                    border-radius: 5px;
                    border-left: 4px solid;
                }
                .alert-critical { border-left-color: #e74c3c; background: #fdf2f2; }
                .alert-warning { border-left-color: #f39c12; background: #fef9e7; }
                .alert-info { border-left-color: #3498db; background: #ebf3fd; }
                .chart-container {
                    position: relative;
                    height: 200px;
                    margin-top: 10px;
                }
                .kpi-grid {
                    display: grid;
                    grid-template-columns: 1fr 1fr;
                    gap: 15px;
                }
                .kpi-item {
                    text-align: center;
                    padding: 15px;
                    background: #f8f9fa;
                    border-radius: 8px;
                }
                .kpi-label {
                    font-size: 12px;
                    color: #7f8c8d;
                    margin-bottom: 5px;
                }
                .kpi-value {
                    font-size: 24px;
                    font-weight: bold;
                    color: #2c3e50;
                }
                .automation-status {
                    display: flex;
                    justify-content: space-between;
                    align-items: center;
                    padding: 10px;
                    background: #f8f9fa;
                    border-radius: 8px;
                    margin: 10px 0;
                }
                .status-active { color: #27ae60; }
                .status-inactive { color: #e74c3c; }
            </style>
        </head>
        <body>
            <div class="header">
                <h1>🤖 Azure AI Cloud Optimizer - Real-Time Dashboard</h1>
                <div class="status-bar">
                    <div class="status-indicator status-online" id="connection-status">
                        ● Connected
                    </div>
                    <div id="last-update">Last Update: --:--</div>
                </div>
            </div>
            
            <div class="dashboard-container">
                <div class="grid-stack">
                    <!-- System Overview Widget -->
                    <div class="grid-stack-item" gs-w="6" gs-h="3" gs-x="0" gs-y="0">
                        <div class="grid-stack-item-content">
                            <div class="widget-header">
                                <div class="widget-title">📊 System Overview</div>
                            </div>
                            <div class="kpi-grid">
                                <div class="kpi-item">
                                    <div class="kpi-label">CPU Usage</div>
                                    <div class="kpi-value" id="cpu-usage">--</div>
                                </div>
                                <div class="kpi-item">
                                    <div class="kpi-label">Memory Usage</div>
                                    <div class="kpi-value" id="memory-usage">--</div>
                                </div>
                                <div class="kpi-item">
                                    <div class="kpi-label">Health Score</div>
                                    <div class="kpi-value" id="health-score">--</div>
                                </div>
                                <div class="kpi-item">
                                    <div class="kpi-label">Cost Efficiency</div>
                                    <div class="kpi-value" id="cost-efficiency">--</div>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Real-Time Metrics Chart -->
                    <div class="grid-stack-item" gs-w="6" gs-h="4" gs-x="6" gs-y="0">
                        <div class="grid-stack-item-content">
                            <div class="widget-header">
                                <div class="widget-title">📈 Real-Time Metrics</div>
                            </div>
                            <div class="chart-container">
                                <canvas id="metrics-chart"></canvas>
                            </div>
                        </div>
                    </div>
                    
                    <!-- AI Automation Status -->
                    <div class="grid-stack-item" gs-w="4" gs-h="3" gs-x="0" gs-y="3">
                        <div class="grid-stack-item-content">
                            <div class="widget-header">
                                <div class="widget-title">🤖 AI Automation</div>
                            </div>
                            <div id="automation-status">
                                <div class="automation-status">
                                    <span>Active Rules:</span>
                                    <span class="status-active" id="active-rules">--</span>
                                </div>
                                <div class="automation-status">
                                    <span>Success Rate:</span>
                                    <span class="status-active" id="success-rate">--</span>
                                </div>
                                <div class="automation-status">
                                    <span>Last Decision:</span>
                                    <span id="last-decision">--</span>
                                </div>
                            </div>
                        </div>
                    </div>
                    
                    <!-- Active Alerts -->
                    <div class="grid-stack-item" gs-w="8" gs-h="3" gs-x="4" gs-y="3">
                        <div class="grid-stack-item-content">
                            <div class="widget-header">
                                <div class="widget-title">🚨 Active Alerts</div>
                            </div>
                            <div class="alert-panel" id="alerts-container">
                                <div class="alert-item alert-info">
                                    <strong>System Ready</strong><br>
                                    Dashboard initialized and monitoring active
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>

            <script>
                // Initialize WebSocket connection
                const socket = io();
                
                // Chart setup
                const ctx = document.getElementById('metrics-chart').getContext('2d');
                const metricsChart = new Chart(ctx, {
                    type: 'line',
                    data: {
                        labels: [],
                        datasets: [{
                            label: 'CPU Usage (%)',
                            data: [],
                            borderColor: '#3498db',
                            backgroundColor: 'rgba(52, 152, 219, 0.1)',
                            tension: 0.4
                        }, {
                            label: 'Memory Usage (%)',
                            data: [],
                            borderColor: '#e74c3c',
                            backgroundColor: 'rgba(231, 76, 60, 0.1)',
                            tension: 0.4
                        }]
                    },
                    options: {
                        responsive: true,
                        maintainAspectRatio: false,
                        scales: {
                            y: {
                                beginAtZero: true,
                                max: 100
                            }
                        },
                        plugins: {
                            legend: {
                                position: 'top'
                            }
                        }
                    }
                });
                
                // Initialize GridStack
                GridStack.init();
                
                // Socket event handlers
                socket.on('connect', function() {
                    document.getElementById('connection-status').innerHTML = '● Connected';
                    document.getElementById('connection-status').className = 'status-indicator status-online';
                });
                
                socket.on('disconnect', function() {
                    document.getElementById('connection-status').innerHTML = '● Disconnected';
                    document.getElementById('connection-status').className = 'status-indicator status-offline';
                });
                
                socket.on('initial_data', function(data) {
                    updateMetrics(data.metrics);
                    updateAlerts(data.alerts);
                });
                
                socket.on('metrics_update', function(data) {
                    updateMetrics(data);
                    updateChart(data);
                    updateLastUpdate();
                });
                
                socket.on('alert_notification', function(alert) {
                    addAlert(alert);
                });
                
                socket.on('automation_status_update', function(status) {
                    updateAutomationStatus(status);
                });
                
                function updateMetrics(metrics) {
                    for (const [metricId, metric] of Object.entries(metrics)) {
                        const element = document.getElementById(metricId.replace('_', '-'));
                        if (element) {
                            element.textContent = `${metric.value.toFixed(1)}${metric.unit}`;
                        }
                    }
                }
                
                function updateChart(metrics) {
                    const now = new Date().toLocaleTimeString();
                    
                    // Add new data point
                    metricsChart.data.labels.push(now);
                    
                    if (metrics.cpu_usage) {
                        metricsChart.data.datasets[0].data.push(metrics.cpu_usage.value);
                    }
                    if (metrics.memory_usage) {
                        metricsChart.data.datasets[1].data.push(metrics.memory_usage.value);
                    }
                    
                    // Keep only last 20 data points
                    if (metricsChart.data.labels.length > 20) {
                        metricsChart.data.labels.shift();
                        metricsChart.data.datasets.forEach(dataset => dataset.data.shift());
                    }
                    
                    metricsChart.update('none');
                }
                
                function updateAlerts(alerts) {
                    const container = document.getElementById('alerts-container');
                    container.innerHTML = '';
                    
                    if (alerts.length === 0) {
                        container.innerHTML = '<div class="alert-item alert-info"><strong>No Active Alerts</strong><br>System operating normally</div>';
                        return;
                    }
                    
                    alerts.slice(-5).forEach(alert => addAlert(alert));
                }
                
                function addAlert(alert) {
                    const container = document.getElementById('alerts-container');
                    const alertDiv = document.createElement('div');
                    alertDiv.className = `alert-item alert-${alert.severity}`;
                    alertDiv.innerHTML = `
                        <strong>${alert.title}</strong><br>
                        ${alert.message}
                        <small style="float: right;">${new Date(alert.timestamp).toLocaleTimeString()}</small>
                    `;
                    container.insertBefore(alertDiv, container.firstChild);
                    
                    // Remove old alerts if too many
                    while (container.children.length > 5) {
                        container.removeChild(container.lastChild);
                    }
                }
                
                function updateAutomationStatus(status) {
                    if (status.automation_health) {
                        document.getElementById('active-rules').textContent = status.automation_health.active_rules_count || '--';
                        document.getElementById('success-rate').textContent = `${(status.automation_health.overall_success_rate * 100).toFixed(1)}%`;
                    }
                    
                    if (status.recent_decisions && status.recent_decisions.length > 0) {
                        const lastDecision = status.recent_decisions[0];
                        document.getElementById('last-decision').textContent = lastDecision.action_type || '--';
                    }
                }
                
                function updateLastUpdate() {
                    document.getElementById('last-update').textContent = `Last Update: ${new Date().toLocaleTimeString()}`;
                }
                
                // Request initial automation status
                fetch('/api/automation/status')
                    .then(response => response.json())
                    .then(status => updateAutomationStatus(status))
                    .catch(error => console.error('Error fetching automation status:', error));
                
                // Periodically refresh automation status
                setInterval(() => {
                    fetch('/api/automation/status')
                        .then(response => response.json())
                        .then(status => updateAutomationStatus(status))
                        .catch(error => console.error('Error fetching automation status:', error));
                }, 30000); // Every 30 seconds
            </script>
        </body>
        </html>
        """
    
    def _get_default_layout(self) -> Dict[str, Any]:
        """Get default dashboard layout"""
        return {
            "layout_id": "default",
            "name": "Default Dashboard",
            "widgets": [
                {
                    "widget_id": "system_overview",
                    "title": "System Overview",
                    "widget_type": "kpi_grid",
                    "data_source": "real_time_metrics",
                    "refresh_interval": 5,
                    "position": {"x": 0, "y": 0, "width": 6, "height": 3},
                    "config": {
                        "metrics": ["cpu_usage", "memory_usage", "health_score", "cost_efficiency"]
                    }
                },
                {
                    "widget_id": "metrics_chart",
                    "title": "Real-Time Metrics",
                    "widget_type": "line_chart",
                    "data_source": "time_series",
                    "refresh_interval": 5,
                    "position": {"x": 6, "y": 0, "width": 6, "height": 4},
                    "config": {
                        "metrics": ["cpu_usage", "memory_usage"],
                        "time_window": 300  # 5 minutes
                    }
                }
            ]
        }
    
    def _get_widget_data(self, widget_id: str, widget_type: str) -> Dict[str, Any]:
        """Get data for a specific widget"""
        try:
            if widget_type == "kpi_grid":
                return {
                    "metrics": {
                        metric_id: asdict(metric) for metric_id, metric in self.real_time_metrics.items()
                    }
                }
            elif widget_type == "line_chart":
                return self._get_time_series_data()
            elif widget_type == "automation_status":
                return asyncio.run(self.automation_engine.get_automation_status())
            else:
                return {"error": f"Unknown widget type: {widget_type}"}
        except Exception as e:
            logger.error(f"Error getting widget data: {e}")
            return {"error": str(e)}
    
    def _get_time_series_data(self, minutes_back: int = 60) -> Dict[str, Any]:
        """Get time series data for charts"""
        try:
            if not self.influx_client:
                return self._generate_sample_time_series()
            
            # Query InfluxDB for time series data
            query = f'''
                from(bucket: "metrics")
                    |> range(start: -{minutes_back}m)
                    |> filter(fn: (r) => r._measurement == "vm_metrics")
                    |> filter(fn: (r) => r._field == "cpu_usage" or r._field == "memory_usage")
                    |> aggregateWindow(every: 1m, fn: mean, createEmpty: false)
            '''
            
            query_api = self.influx_client.query_api()
            result = query_api.query_data_frame(query)
            
            if result.empty:
                return self._generate_sample_time_series()
            
            # Process results
            timestamps = result['_time'].dt.strftime('%H:%M:%S').tolist()
            cpu_data = result[result['_field'] == 'cpu_usage']['_value'].tolist()
            memory_data = result[result['_field'] == 'memory_usage']['_value'].tolist()
            
            return {
                "timestamps": timestamps,
                "datasets": {
                    "cpu_usage": cpu_data,
                    "memory_usage": memory_data
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting time series data: {e}")
            return self._generate_sample_time_series()
    
    def _generate_sample_time_series(self) -> Dict[str, Any]:
        """Generate sample time series data"""
        timestamps = []
        cpu_data = []
        memory_data = []
        
        base_time = datetime.now()
        for i in range(20):
            time_point = base_time - timedelta(minutes=20-i)
            timestamps.append(time_point.strftime('%H:%M:%S'))
            
            # Generate realistic sample data
            cpu_data.append(50 + 20 * np.sin(i * 0.3) + np.random.normal(0, 5))
            memory_data.append(60 + 15 * np.cos(i * 0.2) + np.random.normal(0, 3))
        
        return {
            "timestamps": timestamps,
            "datasets": {
                "cpu_usage": cpu_data,
                "memory_usage": memory_data
            }
        }
    
    async def start_background_tasks(self):
        """Start background tasks for real-time updates"""
        if self.background_tasks_running:
            return
        
        self.background_tasks_running = True
        
        # Start metrics collection task
        asyncio.create_task(self._metrics_collection_task())
        
        # Start alert monitoring task
        asyncio.create_task(self._alert_monitoring_task())
        
        logger.info("Background tasks started for real-time dashboard")
    
    async def _metrics_collection_task(self):
        """Background task to collect and broadcast metrics"""
        while self.background_tasks_running:
            try:
                # Collect current metrics
                current_metrics = await self._collect_current_metrics()
                
                # Update real-time metrics
                self._update_real_time_metrics(current_metrics)
                
                # Broadcast to connected clients
                if self.active_connections:
                    self.socketio.emit('metrics_update', {
                        metric_id: asdict(metric) for metric_id, metric in self.real_time_metrics.items()
                    })
                
                await asyncio.sleep(5)  # Update every 5 seconds
                
            except Exception as e:
                logger.error(f"Error in metrics collection task: {e}")
                await asyncio.sleep(10)
    
    async def _alert_monitoring_task(self):
        """Background task to monitor and broadcast alerts"""
        while self.background_tasks_running:
            try:
                # Check for new alerts
                new_alerts = await self._check_for_alerts()
                
                # Broadcast new alerts
                for alert in new_alerts:
                    self.alert_notifications.append(alert)
                    
                    if self.active_connections:
                        self.socketio.emit('alert_notification', asdict(alert))
                
                # Clean old alerts (keep last 100)
                self.alert_notifications = self.alert_notifications[-100:]
                
                await asyncio.sleep(10)  # Check every 10 seconds
                
            except Exception as e:
                logger.error(f"Error in alert monitoring task: {e}")
                await asyncio.sleep(15)
    
    async def _collect_current_metrics(self) -> Dict[str, Any]:
        """Collect current system metrics"""
        try:
            # In a real implementation, this would collect from the metrics collector
            # For now, generate realistic sample data
            
            current_time = datetime.now()
            
            # Simulate some variation around base values
            base_cpu = 65 + 15 * np.sin(current_time.minute * 0.1)
            base_memory = 58 + 12 * np.cos(current_time.minute * 0.08)
            
            return {
                'cpu_usage': max(0, min(100, base_cpu + np.random.normal(0, 5))),
                'memory_usage': max(0, min(100, base_memory + np.random.normal(0, 3))),
                'disk_read_bytes': np.random.normal(1000000, 200000),
                'disk_write_bytes': np.random.normal(500000, 100000),
                'network_in_bytes': np.random.normal(2000000, 400000),
                'network_out_bytes': np.random.normal(1500000, 300000),
                'health_score': max(70, min(100, 85 + np.random.normal(0, 8))),
                'cost_efficiency': max(60, min(100, 78 + np.random.normal(0, 6)))
            }
            
        except Exception as e:
            logger.error(f"Error collecting current metrics: {e}")
            return {}
    
    def _update_real_time_metrics(self, current_metrics: Dict[str, Any]):
        """Update real-time metrics with new data"""
        current_time = datetime.now()
        
        for metric_name, value in current_metrics.items():
            # Get previous value for trend calculation
            previous_metric = self.real_time_metrics.get(metric_name)
            previous_value = previous_metric.value if previous_metric else value
            
            # Calculate trend and change percentage
            change_percent = ((value - previous_value) / max(previous_value, 1)) * 100
            
            if abs(change_percent) < 2:
                trend = 'stable'
            elif change_percent > 0:
                trend = 'up'
            else:
                trend = 'down'
            
            # Determine status
            status = 'normal'
            if metric_name in ['cpu_usage', 'memory_usage']:
                if value > 90:
                    status = 'critical'
                elif value > 80:
                    status = 'warning'
            elif metric_name == 'health_score':
                if value < 70:
                    status = 'critical'
                elif value < 80:
                    status = 'warning'
            
            # Create or update metric
            self.real_time_metrics[metric_name] = RealTimeMetric(
                metric_id=metric_name,
                name=metric_name.replace('_', ' ').title(),
                value=value,
                unit='%' if 'usage' in metric_name or 'score' in metric_name or 'efficiency' in metric_name else '',
                timestamp=current_time,
                status=status,
                trend=trend,
                change_percent=change_percent
            )
    
    async def _check_for_alerts(self) -> List[AlertNotification]:
        """Check for new alert conditions"""
        new_alerts = []
        
        try:
            # Check metrics for alert conditions
            for metric_id, metric in self.real_time_metrics.items():
                if metric.status == 'critical':
                    # Check if we already have a recent alert for this metric
                    recent_alert = any(
                        alert.source == metric_id and 
                        (datetime.now() - alert.timestamp).total_seconds() < 300  # Within 5 minutes
                        for alert in self.alert_notifications[-10:]
                    )
                    
                    if not recent_alert:
                        alert = AlertNotification(
                            alert_id=str(uuid.uuid4()),
                            title=f"Critical {metric.name}",
                            message=f"{metric.name} has reached critical level: {metric.value:.1f}{metric.unit}",
                            severity='critical',
                            timestamp=datetime.now(),
                            source=metric_id
                        )
                        new_alerts.append(alert)
                
                elif metric.status == 'warning':
                    # Similar check for warnings, but less frequent
                    recent_alert = any(
                        alert.source == metric_id and 
                        (datetime.now() - alert.timestamp).total_seconds() < 600  # Within 10 minutes
                        for alert in self.alert_notifications[-10:]
                    )
                    
                    if not recent_alert:
                        alert = AlertNotification(
                            alert_id=str(uuid.uuid4()),
                            title=f"Warning {metric.name}",
                            message=f"{metric.name} is elevated: {metric.value:.1f}{metric.unit}",
                            severity='warning',
                            timestamp=datetime.now(),
                            source=metric_id
                        )
                        new_alerts.append(alert)
            
            # Check automation engine for alerts
            automation_status = await self.automation_engine.get_automation_status()
            if 'error' not in automation_status:
                success_rate = automation_status.get('automation_health', {}).get('overall_success_rate', 1.0)
                if success_rate < 0.8:
                    alert = AlertNotification(
                        alert_id=str(uuid.uuid4()),
                        title="Low Automation Success Rate",
                        message=f"AI automation success rate has dropped to {success_rate:.1%}",
                        severity='warning',
                        timestamp=datetime.now(),
                        source='automation_engine'
                    )
                    new_alerts.append(alert)
            
        except Exception as e:
            logger.error(f"Error checking for alerts: {e}")
        
        return new_alerts
    
    def run_dashboard(self, host: str = '0.0.0.0', port: int = 5000, debug: bool = False):
        """Run the real-time dashboard server"""
        logger.info(f"Starting Real-Time Dashboard on {host}:{port}")
        
        # Start background tasks in a separate thread
        def start_background():
            loop = asyncio.new_event_loop()
            asyncio.set_event_loop(loop)
            loop.run_until_complete(self.start_background_tasks())
            loop.run_forever()
        
        background_thread = threading.Thread(target=start_background, daemon=True)
        background_thread.start()
        
        # Run the Flask-SocketIO app
        self.socketio.run(self.app, host=host, port=port, debug=debug, allow_unsafe_werkzeug=True)
    
    def stop_background_tasks(self):
        """Stop background tasks"""
        self.background_tasks_running = False
        logger.info("Background tasks stopped")


# Global real-time dashboard instance
real_time_dashboard: Optional[RealTimeDashboard] = None

def get_real_time_dashboard() -> RealTimeDashboard:
    """Get global real-time dashboard instance"""
    global real_time_dashboard
    if real_time_dashboard is None:
        real_time_dashboard = RealTimeDashboard()
    return real_time_dashboard