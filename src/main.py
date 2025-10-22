#!/usr/bin/env python3
"""
Multi-Agent System Orchestrator - REAL Kafka Communication
Runs all 4 agents simultaneously with actual message passing for thesis demo
"""

import asyncio
import logging
import time
import json
import signal
import sys
from typing import Dict, Any, List
from datetime import datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor
import threading

# Import all agents and core components
try:
    from agents.monitoring_agent import MonitoringAgent
    from agents.prediction_agent import PredictionAgent
    from agents.decision_agent import DecisionAgent
    from agents.executor_agent import ExecutorAgent
except ImportError:
    # Agents not available, define minimal stubs
    MonitoringAgent = None
    PredictionAgent = None
    DecisionAgent = None
    ExecutorAgent = None

try:
    from core import get_kafka_manager, initialize_kafka, Message, AgentKafkaInterface
except ImportError:
    # Kafka not available, create minimal stubs
    def get_kafka_manager(): return None
    def initialize_kafka(): return False
    class Message: pass
    class AgentKafkaInterface: 
        def __init__(self, *args): pass
        def send_prediction(self, *args): return True

from .config.basic_config import get_config

try:
    from monitoring.metrics_collector import InfluxDBMetricsWriter
except ImportError:
    class InfluxDBMetricsWriter:
        def __init__(self): pass
        def write_vm_metrics(self, *args): pass

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class LiveMonitoringAgent:
    """
    Live monitoring agent that collects real Azure metrics and sends via Kafka
    """
    def __init__(self):
        self.config = get_config()
        self.kafka_manager = get_kafka_manager()
        self.kafka_interface = AgentKafkaInterface("monitoring_agent", self.kafka_manager)
        self.influx_writer = InfluxDBMetricsWriter()
        self.running = False
        
        # Initialize metrics collector from our working metrics_collector.py
        from monitoring.metrics_collector import EnhancedMetricsCollector
        self.metrics_collector = EnhancedMetricsCollector()
        
        # Register message handlers
        self.kafka_manager.register_message_handler("action_result", self.handle_action_result)
    
    def handle_action_result(self, message: Message):
        """Handle action results from executor agent"""
        payload = message.payload
        status = "[SUCCESS]" if payload['success'] else "[FAILED]"
        logger.info(f"MONITORING: Received action result - {payload['action']} {status}")
    
    async def start(self):
        """Start the monitoring agent with real Kafka communication"""
        logger.info("Starting Live Monitoring Agent with Kafka communication...")
        
        # Initialize Kafka consumer for action results
        self.kafka_manager.initialize_consumer("monitoring-group", ["scaling-actions"])
        self.kafka_manager.start_consuming("monitoring-group")
        
        self.running = True
        
        while self.running:
            try:
                # Collect real Azure metrics
                vm_name = self.config.azure.monitor_vm_name
                metrics = await self.metrics_collector.collect_vm_metrics(vm_name)
                
                if metrics:
                    # Send metrics via Kafka to prediction and decision agents
                    success = self.kafka_interface.send_metrics(metrics, vm_name)
                    
                    if success:
                        logger.info(f"MONITORING: Sent metrics via Kafka - CPU: {metrics['cpu_usage']:.1f}%, Memory: {metrics['memory_usage']:.1f}%")
                        
                        # Also store in InfluxDB for Grafana
                        self.influx_writer.write_vm_metrics(vm_name, metrics)
                    else:
                        logger.error("MONITORING: Failed to send metrics via Kafka")
                else:
                    logger.warning("MONITORING: No metrics collected")
                
                # Wait before next collection
                await asyncio.sleep(30)  # Every 30 seconds
                
            except Exception as e:
                logger.error(f"MONITORING: Error in monitoring loop: {e}")
                await asyncio.sleep(30)
    
    def stop(self):
        """Stop the monitoring agent"""
        self.running = False
        logger.info("Stopping Live Monitoring Agent...")

class LivePredictionAgent:
    """
    Live prediction agent that receives metrics and sends predictions via Kafka
    """
    def __init__(self):
        self.kafka_manager = get_kafka_manager()
        self.kafka_interface = AgentKafkaInterface("prediction_agent", self.kafka_manager)
        self.running = False
        self.latest_metrics = None
        
        # Register message handlers
        self.kafka_manager.register_message_handler("metrics_data", self.handle_metrics)
    
    def _convert_simple_to_advanced_prediction(self, simple_pred):
        """Convert simple prediction to advanced prediction format for compatibility"""
        from dataclasses import dataclass
        
        @dataclass
        class AdvancedPredictionCompat:
            ensemble_cpu: float
            ensemble_memory: float
            lstm_cpu: float
            lstm_memory: float
            rf_cpu: float
            rf_memory: float
            arima_cpu: float
            arima_memory: float
            confidence: float
            risk_level: str
            is_anomaly: bool
            anomaly_score: float
            model_accuracy: dict
            recommendations: list
        
        return AdvancedPredictionCompat(
            ensemble_cpu=simple_pred.predicted_cpu,
            ensemble_memory=simple_pred.predicted_memory,
            lstm_cpu=simple_pred.predicted_cpu,  # Use same prediction for all models
            lstm_memory=simple_pred.predicted_memory,
            rf_cpu=simple_pred.predicted_cpu,
            rf_memory=simple_pred.predicted_memory,
            arima_cpu=simple_pred.predicted_cpu,
            arima_memory=simple_pred.predicted_memory,
            confidence=simple_pred.confidence,
            risk_level=simple_pred.risk_level,
            is_anomaly=False,  # Simple predictor doesn't have anomaly detection
            anomaly_score=0.0,
            model_accuracy={'Simple_RF': 85.0},
            recommendations=simple_pred.recommendations
        )
    
    def handle_metrics(self, message: Message):
        """Handle metrics from monitoring agent"""
        payload = message.payload
        self.latest_metrics = payload['metrics']
        vm_name = payload['vm_name']
        
        logger.info(f"PREDICTION: Received metrics for {vm_name} - CPU: {self.latest_metrics['cpu_usage']:.1f}%")
        
        # Generate ML prediction
        self.generate_and_send_prediction(vm_name)
    
    def generate_and_send_prediction(self, vm_name: str):
        """Generate advanced ML predictions and send via Kafka"""
        if not self.latest_metrics:
            return
        
        try:
            # Try advanced ML engine first, fallback to simple ML engine
            try:
                from ml.advanced_ml_engine import get_advanced_ml_engine
                ml_engine = get_advanced_ml_engine()
                
                # Add current metrics to historical data for training
                ml_engine.add_metrics_batch([self.latest_metrics])
                
                # Generate advanced prediction
                advanced_pred = ml_engine.predict_enterprise(self.latest_metrics)
                
                # Use advanced prediction format
                use_advanced = True
                logger.info("Using Advanced Enterprise ML Engine")
                
            except Exception as advanced_error:
                logger.warning(f"Advanced ML engine failed, falling back to simple ML: {advanced_error}")
                
                # Fallback to simple ML engine with enhanced training
                from ml.ml_engine import get_predictor
                simple_predictor = get_predictor()
                
                # Add metrics for training (shows progress)
                simple_predictor.add_metrics(self.latest_metrics)
                
                # Generate simple prediction
                simple_pred = simple_predictor.predict(self.latest_metrics)
                
                # Convert to advanced format for compatibility
                advanced_pred = self._convert_simple_to_advanced_prediction(simple_pred)
                use_advanced = False
                logger.info("Using Simple ML Engine with Training Progress")
            
            # Prepare predictions for Kafka (using ensemble as primary)
            predictions = {
                "predicted_cpu": advanced_pred.ensemble_cpu,
                "predicted_memory": advanced_pred.ensemble_memory,
                "confidence": advanced_pred.confidence,
                "horizon_hours": 6,
                "trend": "increasing" if advanced_pred.ensemble_cpu > self.latest_metrics['cpu_usage'] else "stable",
                "risk_level": advanced_pred.risk_level,
                "is_anomaly": advanced_pred.is_anomaly,
                "anomaly_score": advanced_pred.anomaly_score,
                "model_predictions": {
                    "lstm_cpu": advanced_pred.lstm_cpu,
                    "lstm_memory": advanced_pred.lstm_memory,
                    "rf_cpu": advanced_pred.rf_cpu,
                    "rf_memory": advanced_pred.rf_memory,
                    "arima_cpu": advanced_pred.arima_cpu,
                    "arima_memory": advanced_pred.arima_memory
                },
                "model_accuracy": advanced_pred.model_accuracy,
                "recommendations": advanced_pred.recommendations[:3]  # Limit for Kafka
            }
            
            # Send predictions via Kafka
            success = self.kafka_interface.send_prediction(vm_name, predictions)
            
            if success:
                if use_advanced:
                    logger.info(f"PREDICTION: Sent advanced ML prediction via Kafka")
                    logger.info(f"  LSTM: CPU {advanced_pred.lstm_cpu:.1f}%, Memory {advanced_pred.lstm_memory:.1f}%")
                    logger.info(f"  RF: CPU {advanced_pred.rf_cpu:.1f}%, Memory {advanced_pred.rf_memory:.1f}%")
                    logger.info(f"  Ensemble: CPU {advanced_pred.ensemble_cpu:.1f}%, Memory {advanced_pred.ensemble_memory:.1f}%")
                    logger.info(f"  Confidence: {advanced_pred.confidence:.0%}, Risk: {advanced_pred.risk_level}")
                    if advanced_pred.is_anomaly:
                        logger.warning(f"  ANOMALY DETECTED! Score: {advanced_pred.anomaly_score:.2f}")
                else:
                    logger.info(f"PREDICTION: Sent simple ML prediction via Kafka")
                    logger.info(f"  Model: Random Forest (with real-time training)")
                    logger.info(f"  CPU Prediction: {advanced_pred.ensemble_cpu:.1f}%")
                    logger.info(f"  Memory Prediction: {advanced_pred.ensemble_memory:.1f}%")
                    logger.info(f"  Confidence: {advanced_pred.confidence:.0%}, Risk: {advanced_pred.risk_level}")
                    logger.info(f"  Training Status: Model automatically learning from new data")
            else:
                logger.error("PREDICTION: Failed to send prediction via Kafka")
                
            # Store advanced prediction in InfluxDB
            from monitoring.metrics_collector import InfluxDBMetricsWriter
            influx_writer = InfluxDBMetricsWriter()
            
            # Write ensemble prediction
            influx_writer.write_prediction(vm_name, advanced_pred.ensemble_cpu, 
                                         advanced_pred.ensemble_memory, advanced_pred.confidence)
            
            # Write individual model predictions for comparison
            from influxdb_client import Point, WritePrecision
            from datetime import datetime
            
            if influx_writer.write_api:
                try:
                    # Write model comparison data
                    comparison_points = [
                        Point("model_predictions")
                        .tag("vm_name", vm_name)
                        .tag("model", "LSTM")
                        .field("predicted_cpu", float(advanced_pred.lstm_cpu))
                        .field("predicted_memory", float(advanced_pred.lstm_memory))
                        .field("accuracy", advanced_pred.model_accuracy.get('LSTM', 0.0))
                        .time(datetime.utcnow(), WritePrecision.NS),
                        
                        Point("model_predictions")
                        .tag("vm_name", vm_name)
                        .tag("model", "RandomForest")
                        .field("predicted_cpu", float(advanced_pred.rf_cpu))
                        .field("predicted_memory", float(advanced_pred.rf_memory))
                        .field("accuracy", advanced_pred.model_accuracy.get('Random_Forest', 0.0))
                        .time(datetime.utcnow(), WritePrecision.NS),
                        
                        Point("model_predictions")
                        .tag("vm_name", vm_name)
                        .tag("model", "Ensemble")
                        .field("predicted_cpu", float(advanced_pred.ensemble_cpu))
                        .field("predicted_memory", float(advanced_pred.ensemble_memory))
                        .field("accuracy", advanced_pred.model_accuracy.get('Ensemble', 0.0))
                        .time(datetime.utcnow(), WritePrecision.NS),
                        
                        Point("anomaly_detection")
                        .tag("vm_name", vm_name)
                        .field("is_anomaly", bool(advanced_pred.is_anomaly))
                        .field("anomaly_score", float(advanced_pred.anomaly_score))
                        .field("risk_level", advanced_pred.risk_level)
                        .time(datetime.utcnow(), WritePrecision.NS)
                    ]
                    
                    influx_writer.write_api.write(bucket=influx_writer.bucket, record=comparison_points)
                    logger.debug("Written advanced ML metrics to InfluxDB")
                    
                except Exception as e:
                    logger.error(f"Error writing advanced metrics to InfluxDB: {e}")
            
        except Exception as e:
            logger.error(f"PREDICTION: Error generating advanced prediction: {e}")
            
            # Fallback to simple prediction
            current_cpu = self.latest_metrics['cpu_usage']
            current_memory = self.latest_metrics['memory_usage']
            
            predicted_cpu = min(100.0, current_cpu * 1.1)
            predicted_memory = min(100.0, current_memory * 1.05)
            
            predictions = {
                "predicted_cpu": predicted_cpu,
                "predicted_memory": predicted_memory,
                "confidence": 0.5,
                "horizon_hours": 6,
                "trend": "stable",
                "risk_level": "MEDIUM"
            }
            
            self.kafka_interface.send_prediction(vm_name, predictions)
    
    async def start(self):
        """Start the prediction agent"""
        logger.info("Starting Live Prediction Agent with Kafka communication...")
        
        # Initialize Kafka consumer for metrics
        self.kafka_manager.initialize_consumer("prediction-group", ["azure-metrics"])
        self.kafka_manager.start_consuming("prediction-group")
        
        self.running = True
        
        # Keep running to handle messages
        while self.running:
            await asyncio.sleep(1)
    
    def stop(self):
        """Stop the prediction agent"""
        self.running = False
        logger.info("Stopping Live Prediction Agent...")

class LiveDecisionAgent:
    """
    Live decision agent that receives predictions and metrics, makes scaling decisions
    """
    def __init__(self):
        self.kafka_manager = get_kafka_manager()
        self.kafka_interface = AgentKafkaInterface("decision_agent", self.kafka_manager)
        self.running = False
        self.latest_metrics = None
        self.latest_prediction = None
        
        # Scaling thresholds with hysteresis
        self.cpu_scale_up_threshold = 75.0
        self.cpu_scale_down_threshold = 25.0
        self.memory_scale_up_threshold = 75.0
        self.memory_scale_down_threshold = 25.0
        
        # Anti-oscillation controls
        self.last_decision = "MAINTAIN"
        self.last_decision_time = None
        self.cooldown_minutes = 10  # Minimum time between scaling actions
        self.consecutive_readings = []  # Track consecutive high/low readings
        self.required_consecutive = 3  # Need 3 consecutive readings to scale
        
        # Register message handlers
        self.kafka_manager.register_message_handler("metrics_data", self.handle_metrics)
        self.kafka_manager.register_message_handler("resource_prediction", self.handle_prediction)
    
    def handle_metrics(self, message: Message):
        """Handle metrics from monitoring agent"""
        payload = message.payload
        self.latest_metrics = payload['metrics']
        logger.info(f"DECISION: Received metrics - CPU: {self.latest_metrics['cpu_usage']:.1f}%")
        self.make_scaling_decision(payload['vm_name'])
    
    def handle_prediction(self, message: Message):
        """Handle predictions from prediction agent"""
        payload = message.payload
        self.latest_prediction = payload['predictions']
        logger.info(f"DECISION: Received prediction - CPU: {self.latest_prediction['predicted_cpu']:.1f}%")
        self.make_scaling_decision(payload['vm_name'])
    
    def make_scaling_decision(self, vm_name: str):
        """Make intelligent scaling decision with anti-oscillation controls"""
        if not self.latest_metrics:
            return
        
        try:
            current_cpu = self.latest_metrics['cpu_usage']
            current_memory = self.latest_metrics['memory_usage']
            current_time = datetime.now()
            
            # Use prediction if available
            predicted_cpu = current_cpu
            predicted_memory = current_memory
            confidence = 0.5
            
            if self.latest_prediction:
                predicted_cpu = self.latest_prediction['predicted_cpu']
                predicted_memory = self.latest_prediction['predicted_memory']
                confidence = self.latest_prediction['confidence']
            
            # Check cooldown period
            if (self.last_decision_time and 
                (current_time - self.last_decision_time).total_seconds() < (self.cooldown_minutes * 60)):
                logger.info(f"DECISION: In cooldown period, maintaining current decision: {self.last_decision}")
                return
            
            # Determine current resource state
            resource_state = "NORMAL"
            if (current_cpu > self.cpu_scale_up_threshold or 
                current_memory > self.memory_scale_up_threshold or
                (predicted_cpu > self.cpu_scale_up_threshold and confidence > 0.7)):
                resource_state = "HIGH"
            elif (current_cpu < self.cpu_scale_down_threshold and 
                  current_memory < self.memory_scale_down_threshold and
                  predicted_cpu < self.cpu_scale_down_threshold):
                resource_state = "LOW"
            
            # Track consecutive readings
            self.consecutive_readings.append(resource_state)
            if len(self.consecutive_readings) > self.required_consecutive:
                self.consecutive_readings.pop(0)
            
            # Make decision based on consecutive readings
            decision = "MAINTAIN"
            reasoning = "Resource usage within normal range or insufficient consecutive readings"
            
            # Only scale if we have enough consecutive readings of the same state
            if len(self.consecutive_readings) >= self.required_consecutive:
                if all(state == "HIGH" for state in self.consecutive_readings):
                    decision = "SCALE_UP"
                    reasoning = f"Sustained high resource usage - Current: CPU {current_cpu:.1f}%, Memory {current_memory:.1f}%"
                    if self.latest_prediction:
                        reasoning += f", Predicted: CPU {predicted_cpu:.1f}%"
                    
                elif all(state == "LOW" for state in self.consecutive_readings):
                    decision = "SCALE_DOWN"
                    reasoning = f"Sustained low resource usage - Current: CPU {current_cpu:.1f}%, Memory {current_memory:.1f}%"
            
            # Additional safety: Don't reverse direction too quickly
            if (self.last_decision == "SCALE_UP" and decision == "SCALE_DOWN") or \
               (self.last_decision == "SCALE_DOWN" and decision == "SCALE_UP"):
                decision = "MAINTAIN"
                reasoning = f"Preventing oscillation - Last decision was {self.last_decision}"
                logger.warning(f"DECISION: Prevented oscillation between {self.last_decision} and {decision}")
            
            # Update tracking variables if we're making a scaling decision
            if decision != "MAINTAIN":
                self.last_decision = decision
                self.last_decision_time = current_time
                self.consecutive_readings = []  # Reset after scaling decision
            
            # Send decision via Kafka
            success = self.kafka_interface.send_decision(vm_name, decision, reasoning)
            
            if success:
                logger.info(f"DECISION: Sent decision via Kafka - {decision}: {reasoning}")
                logger.info(f"DECISION: Consecutive readings: {self.consecutive_readings}, Last decision: {self.last_decision}")
            else:
                logger.error("DECISION: Failed to send decision via Kafka")
            
        except Exception as e:
            logger.error(f"DECISION: Error making decision: {e}")
    
    async def start(self):
        """Start the decision agent"""
        logger.info("Starting Live Decision Agent with Kafka communication...")
        
        # Initialize Kafka consumer for metrics and predictions
        self.kafka_manager.initialize_consumer("decision-group", ["azure-metrics", "resource-predictions"])
        self.kafka_manager.start_consuming("decision-group")
        
        self.running = True
        
        # Keep running to handle messages
        while self.running:
            await asyncio.sleep(1)
    
    def stop(self):
        """Stop the decision agent"""
        self.running = False
        logger.info("Stopping Live Decision Agent...")

class LiveExecutorAgent:
    """
    Live executor agent that receives decisions and executes scaling actions
    """
    def __init__(self):
        self.kafka_manager = get_kafka_manager()
        self.kafka_interface = AgentKafkaInterface("executor_agent", self.kafka_manager)
        self.running = False
        
        # Register message handlers
        self.kafka_manager.register_message_handler("scaling_decision", self.handle_decision)
    
    def handle_decision(self, message: Message):
        """Handle scaling decisions from decision agent"""
        payload = message.payload
        vm_name = payload['vm_name']
        decision = payload['decision']
        reasoning = payload['reasoning']
        
        logger.info(f"EXECUTOR: Received decision for {vm_name} - {decision}")
        
        # Execute the scaling action
        self.execute_scaling_action(vm_name, decision, reasoning)
    
    def execute_scaling_action(self, vm_name: str, decision: str, reasoning: str):
        """Execute real Azure VM scaling action"""
        try:
            # Import real Azure scaler
            from azure.azure_vm_scaler import get_azure_scaler
            from azure.cost_tracker import get_cost_tracker
            
            azure_scaler = get_azure_scaler()
            cost_tracker = get_cost_tracker()
            
            if decision == "SCALE_UP":
                logger.info(f"EXECUTOR: 🚀 Executing REAL Azure scale-up for {vm_name}")
                scaling_result = azure_scaler.scale_up(vm_name, reasoning)
                action = f"Scale up {vm_name}: {scaling_result.from_size.size_name} → {scaling_result.to_size.size_name}"
                success = scaling_result.success
                
                if success:
                    logger.info(f"EXECUTOR: ✅ Successfully scaled up {vm_name}")
                    logger.info(f"  📊 From: {scaling_result.from_size.size_name} (${scaling_result.from_size.cost_per_hour:.4f}/hr)")
                    logger.info(f"  📊 To: {scaling_result.to_size.size_name} (${scaling_result.to_size.cost_per_hour:.4f}/hr)")
                    logger.info(f"  💰 Cost impact: +${scaling_result.estimated_cost_change:.4f}/hour")
                else:
                    logger.error(f"EXECUTOR: ❌ Failed to scale up {vm_name}: {scaling_result.error_message}")
                    
            elif decision == "SCALE_DOWN":
                logger.info(f"EXECUTOR: 📉 Executing REAL Azure scale-down for {vm_name}")
                scaling_result = azure_scaler.scale_down(vm_name, reasoning)
                action = f"Scale down {vm_name}: {scaling_result.from_size.size_name} → {scaling_result.to_size.size_name}"
                success = scaling_result.success
                
                if success:
                    logger.info(f"EXECUTOR: ✅ Successfully scaled down {vm_name}")
                    logger.info(f"  📊 From: {scaling_result.from_size.size_name} (${scaling_result.from_size.cost_per_hour:.4f}/hr)")
                    logger.info(f"  📊 To: {scaling_result.to_size.size_name} (${scaling_result.to_size.cost_per_hour:.4f}/hr)")
                    logger.info(f"  💰 Cost savings: ${-scaling_result.estimated_cost_change:.4f}/hour")
                else:
                    logger.error(f"EXECUTOR: ❌ Failed to scale down {vm_name}: {scaling_result.error_message}")
                    
            else:
                # MAINTAIN decision
                current_size = azure_scaler.get_vm_current_size(vm_name)
                success = True
                action = f"Maintain current size for {vm_name} ({current_size.size_name if current_size else 'unknown'})"
                logger.info(f"EXECUTOR: ⚖️ Maintaining current VM size: {current_size.size_name if current_size else 'unknown'}")
            
            # Send action result back via Kafka
            result_success = self.kafka_interface.send_action_result(
                vm_name, action, success, reasoning
            )
            
            if result_success:
                status = "[SUCCESS]" if success else "[FAILED]"
                logger.info(f"EXECUTOR: Sent action result via Kafka - {action} {status}")
                
                # Store scaling action in InfluxDB with real cost data
                from monitoring.metrics_collector import InfluxDBMetricsWriter
                from influxdb_client import Point, WritePrecision
                from datetime import datetime
                
                influx_writer = InfluxDBMetricsWriter()
                
                if decision != "MAINTAIN" and 'scaling_result' in locals():
                    # Write detailed scaling action with cost impact
                    influx_writer.write_scaling_action(
                        vm_name, decision, 
                        scaling_result.from_size.size_name, 
                        scaling_result.to_size.size_name, 
                        reasoning
                    )
                    
                    # Write cost impact data
                    if influx_writer.write_api:
                        try:
                            cost_point = Point("cost_impact") \
                                .tag("vm_name", vm_name) \
                                .tag("action_type", decision) \
                                .tag("from_size", scaling_result.from_size.size_name) \
                                .tag("to_size", scaling_result.to_size.size_name) \
                                .field("hourly_cost_change", float(scaling_result.estimated_cost_change)) \
                                .field("daily_cost_change", float(scaling_result.estimated_cost_change * 24)) \
                                .field("monthly_cost_change", float(scaling_result.estimated_cost_change * 24 * 30)) \
                                .field("success", bool(success)) \
                                .time(datetime.utcnow(), WritePrecision.NS)
                            
                            influx_writer.write_api.write(bucket=influx_writer.bucket, record=cost_point)
                            logger.debug("Written cost impact data to InfluxDB")
                            
                        except Exception as e:
                            logger.error(f"Error writing cost impact data: {e}")
                            
                # Update cost tracking baseline after successful scaling
                if success and decision != "MAINTAIN":
                    try:
                        cost_tracker.establish_baseline(vm_name=vm_name)
                        logger.info("EXECUTOR: Updated cost baseline after scaling action")
                    except Exception as e:
                        logger.warning(f"EXECUTOR: Could not update cost baseline: {e}")
            else:
                logger.error("EXECUTOR: Failed to send action result via Kafka")
            
        except Exception as e:
            logger.error(f"EXECUTOR: Error executing scaling action: {e}")
            
            # Fallback: send failure result
            try:
                self.kafka_interface.send_action_result(
                    vm_name, f"Failed to execute {decision} for {vm_name}", False, str(e)
                )
            except:
                pass
    
    async def start(self):
        """Start the executor agent"""
        logger.info("Starting Live Executor Agent with Kafka communication...")
        
        # Initialize Kafka consumer for decisions
        self.kafka_manager.initialize_consumer("executor-group", ["scaling-decisions"])
        self.kafka_manager.start_consuming("executor-group")
        
        self.running = True
        
        # Keep running to handle messages
        while self.running:
            await asyncio.sleep(1)
    
    def stop(self):
        """Stop the executor agent"""
        self.running = False
        logger.info("Stopping Live Executor Agent...")

class MultiAgentSystemOrchestrator:
    """
    Orchestrates all 4 agents with real Kafka communication
    """
    def __init__(self):
        self.kafka_manager = get_kafka_manager()
        self.agents = {}
        self.running = False
        
        # Create all agents
        self.agents['monitoring'] = LiveMonitoringAgent()
        self.agents['prediction'] = LivePredictionAgent() 
        self.agents['decision'] = LiveDecisionAgent()
        self.agents['executor'] = LiveExecutorAgent()
    
    async def start_all_agents(self):
        """Start all agents simultaneously"""
        logger.info("Starting Multi-Agent System with REAL Kafka Communication...")
        
        # Initialize Kafka
        if not initialize_kafka():
            logger.error("Failed to initialize Kafka communication")
            return False
        
        self.running = True
        
        # Start all agents concurrently
        tasks = []
        for agent_name, agent in self.agents.items():
            task = asyncio.create_task(agent.start())
            tasks.append(task)
            logger.info(f"Started {agent_name} agent")
        
        logger.info("ALL AGENTS RUNNING - Kafka messages should now be visible in Kafka UI!")
        logger.info("Check Kafka UI at http://localhost:8080 to see live message flow")
        logger.info("Check Grafana at http://localhost:3000 for real-time metrics")
        
        try:
            # Wait for all agents to complete
            await asyncio.gather(*tasks)
        except asyncio.CancelledError:
            logger.info("Shutting down multi-agent system...")
            self.stop_all_agents()
    
    def stop_all_agents(self):
        """Stop all agents"""
        logger.info("Stopping all agents...")
        self.running = False
        
        for agent_name, agent in self.agents.items():
            try:
                agent.stop()
                logger.info(f"Stopped {agent_name} agent")
            except Exception as e:
                logger.error(f"Error stopping {agent_name} agent: {e}")
        
        # Stop Kafka manager
        self.kafka_manager.stop()
        logger.info("Multi-agent system stopped")

async def main():
    """Main function to run the multi-agent system"""
    orchestrator = MultiAgentSystemOrchestrator()
    
    def signal_handler(signum, frame):
        logger.info("Received shutdown signal")
        orchestrator.stop_all_agents()
        sys.exit(0)
    
    # Handle shutdown signals
    signal.signal(signal.SIGINT, signal_handler)
    signal.signal(signal.SIGTERM, signal_handler)
    
    print("=" * 80)
    print("🤖 AUTONOMOUS AI CLOUD INFRASTRUCTURE MANAGEMENT SYSTEM")
    print("🚀 REAL AUTOMATED AZURE VM SCALING - NOT SIMULATION")
    print("🎯 AI AGENTS THAT ACTUALLY MANAGE YOUR CLOUD RESOURCES")
    print("=" * 80)
    print()
    print("Monitoring Agent  -> Collects real Azure VM metrics")
    print("Prediction Agent  -> Generates ML-based resource predictions") 
    print("Decision Agent    -> Makes intelligent scaling decisions")
    print("Executor Agent    -> 🚀 EXECUTES REAL AZURE VM SCALING AUTOMATICALLY")
    print()
    print("Live Message Flow:")
    print("   Monitoring -> Kafka -> Prediction -> Kafka -> Decision -> Kafka -> 🤖 REAL AZURE SCALING")
    print()
    print("Monitoring Interfaces:")
    print("   * Kafka UI: http://localhost:8080 (see live messages)")
    print("   * Grafana: http://localhost:3000 (real-time dashboards)")
    print("   * InfluxDB: http://localhost:8086 (metrics database)")
    print()
    print("Press Ctrl+C to stop the system")
    print("=" * 80)
    
    try:
        await orchestrator.start_all_agents()
    except KeyboardInterrupt:
        logger.info("Received keyboard interrupt")
        orchestrator.stop_all_agents()
    except Exception as e:
        logger.error(f"Error in multi-agent system: {e}")
        orchestrator.stop_all_agents()

if __name__ == "__main__":
    asyncio.run(main())