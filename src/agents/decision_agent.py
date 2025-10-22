"""
AI-Powered Decision Agent for Azure Cloud Management System
Makes intelligent scaling decisions based on real-time metrics and ML predictions
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
import statistics
import numpy as np

# Core imports
from src.config.basic_config import get_config
from src.core import AgentKafkaInterface, get_kafka_manager, Message

logger = logging.getLogger(__name__)

@dataclass
class DecisionContext:
    """Context for making scaling decisions"""
    vm_name: str
    current_metrics: Dict[str, Any]
    predictions: Optional[Dict[str, Any]]
    historical_decisions: List[Dict[str, Any]]
    current_vm_size: str
    cost_per_hour: float
    last_scaling_action: Optional[datetime]

@dataclass
class ScalingDecision:
    """Scaling decision with reasoning"""
    vm_name: str
    decision: str  # scale_up, scale_down, maintain
    confidence: float  # 0.0 to 1.0
    reasoning: str
    expected_savings: float
    risk_assessment: str
    alternative_actions: List[str]

class CostCalculator:
    """Calculate costs for different VM sizes"""
    
    # Azure B-series VM pricing (UK South, per hour in USD)
    VM_COSTS = {
        "Standard_B1s": 0.0104,   # 1 vCPU, 1 GB RAM
        "Standard_B2s": 0.0416,   # 2 vCPU, 4 GB RAM
        "Standard_B4ms": 0.1664,  # 4 vCPU, 16 GB RAM
        "Standard_D2s_v3": 0.096, # 2 vCPU, 8 GB RAM
        "Standard_D4s_v3": 0.192, # 4 vCPU, 16 GB RAM
    }
    
    VM_SPECS = {
        "Standard_B1s": {"cpu": 1, "memory": 1024},
        "Standard_B2s": {"cpu": 2, "memory": 4096},
        "Standard_B4ms": {"cpu": 4, "memory": 16384},
        "Standard_D2s_v3": {"cpu": 2, "memory": 8192},
        "Standard_D4s_v3": {"cpu": 4, "memory": 16384},
    }
    
    @classmethod
    def get_hourly_cost(cls, vm_size: str) -> float:
        """Get hourly cost for VM size"""
        return cls.VM_COSTS.get(vm_size, 0.0416)  # Default to B2s
    
    @classmethod
    def calculate_potential_savings(cls, current_size: str, target_size: str, hours: int = 24) -> float:
        """Calculate potential savings over time period"""
        current_cost = cls.get_hourly_cost(current_size)
        target_cost = cls.get_hourly_cost(target_size)
        return (current_cost - target_cost) * hours
    
    @classmethod
    def get_vm_sizes_ordered(cls) -> List[str]:
        """Get VM sizes ordered by performance/cost"""
        return ["Standard_B1s", "Standard_B2s", "Standard_B4ms", "Standard_D2s_v3", "Standard_D4s_v3"]
    
    @classmethod
    def get_next_size_up(cls, current_size: str) -> Optional[str]:
        """Get next larger VM size"""
        sizes = cls.get_vm_sizes_ordered()
        try:
            current_index = sizes.index(current_size)
            return sizes[current_index + 1] if current_index < len(sizes) - 1 else None
        except ValueError:
            return "Standard_B2s"  # Default fallback
    
    @classmethod
    def get_next_size_down(cls, current_size: str) -> Optional[str]:
        """Get next smaller VM size"""
        sizes = cls.get_vm_sizes_ordered()
        try:
            current_index = sizes.index(current_size)
            return sizes[current_index - 1] if current_index > 0 else None
        except ValueError:
            return "Standard_B1s"  # Default fallback

class DecisionEngine:
    """
    Intelligent decision engine combining rule-based logic with ML predictions
    """
    
    def __init__(self, config):
        self.config = config
        
        # Decision thresholds (configurable)
        self.cpu_threshold_high = config.monitoring.cpu_threshold_up
        self.cpu_threshold_low = config.monitoring.cpu_threshold_down
        self.memory_threshold_high = config.monitoring.memory_threshold_up
        self.memory_threshold_low = config.monitoring.memory_threshold_down
        
        # Advanced thresholds
        self.cpu_critical = 95.0
        self.memory_critical = 95.0
        self.sustained_period_minutes = 15  # Need sustained high usage
        
        # Hysteresis control (prevent oscillation)
        self.min_time_between_scaling = timedelta(minutes=30)
        self.hysteresis_buffer = 5.0  # 5% buffer for thresholds
        
        # Historical decisions for pattern analysis
        self.decision_history: Dict[str, List[Dict[str, Any]]] = {}
    
    def analyze_metrics(self, metrics: Dict[str, Any]) -> Dict[str, str]:
        """Analyze current metrics and determine status"""
        analysis = {
            "cpu_status": "normal",
            "memory_status": "normal", 
            "disk_status": "normal",
            "network_status": "normal",
            "overall_status": "normal"
        }
        
        # CPU analysis
        cpu_usage = metrics.get('cpu_usage', 0.0)
        if cpu_usage >= self.cpu_critical:
            analysis["cpu_status"] = "critical"
        elif cpu_usage >= self.cpu_threshold_high:
            analysis["cpu_status"] = "high"
        elif cpu_usage <= self.cpu_threshold_low:
            analysis["cpu_status"] = "low"
        
        # Memory analysis
        memory_usage = metrics.get('memory_usage', 0.0)
        if memory_usage >= self.memory_critical:
            analysis["memory_status"] = "critical"
        elif memory_usage >= self.memory_threshold_high:
            analysis["memory_status"] = "high"
        elif memory_usage <= self.memory_threshold_low:
            analysis["memory_status"] = "low"
        
        # Disk analysis
        disk_io = metrics.get('disk_io_total_mb', 0.0)
        if disk_io > 1000:  # > 1GB/min
            analysis["disk_status"] = "high"
        elif disk_io > 2000:  # > 2GB/min
            analysis["disk_status"] = "critical"
        
        # Network analysis
        network_io = metrics.get('network_io_total_mb', 0.0)
        if network_io > 5000:  # > 5GB/min
            analysis["network_status"] = "high"
        elif network_io > 10000:  # > 10GB/min
            analysis["network_status"] = "critical"
        
        # Overall status
        statuses = [analysis["cpu_status"], analysis["memory_status"], 
                   analysis["disk_status"], analysis["network_status"]]
        
        if "critical" in statuses:
            analysis["overall_status"] = "critical"
        elif "high" in statuses:
            analysis["overall_status"] = "high"
        elif all(s == "low" for s in statuses[:2]):  # CPU and memory both low
            analysis["overall_status"] = "low"
        
        return analysis
    
    def incorporate_predictions(self, metrics_analysis: Dict[str, str], 
                              predictions: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Incorporate ML predictions into decision making"""
        enhanced_analysis = metrics_analysis.copy()
        
        if not predictions:
            enhanced_analysis["prediction_factor"] = 1.0
            enhanced_analysis["prediction_confidence"] = 0.0
            return enhanced_analysis
        
        # Get prediction values
        pred_cpu = predictions.get('predicted_cpu_avg', 0.0)
        pred_memory = predictions.get('predicted_memory_avg', 0.0)
        confidence = predictions.get('confidence_score', 0.0)
        recommended_action = predictions.get('recommended_action', 'maintain')
        
        # Adjust thresholds based on predictions
        prediction_factor = 1.0
        
        if recommended_action == "scale_up" and confidence > 0.7:
            # If ML predicts scale up with high confidence, lower thresholds
            prediction_factor = 0.8  # Makes scaling up more likely
            enhanced_analysis["prediction_bias"] = "scale_up"
        elif recommended_action == "scale_down" and confidence > 0.7:
            # If ML predicts scale down with high confidence, raise thresholds
            prediction_factor = 1.2  # Makes scaling down more likely
            enhanced_analysis["prediction_bias"] = "scale_down"
        else:
            enhanced_analysis["prediction_bias"] = "neutral"
        
        enhanced_analysis["prediction_factor"] = prediction_factor
        enhanced_analysis["prediction_confidence"] = confidence
        enhanced_analysis["predicted_cpu"] = pred_cpu
        enhanced_analysis["predicted_memory"] = pred_memory
        
        return enhanced_analysis
    
    def check_hysteresis(self, vm_name: str, proposed_action: str) -> Tuple[bool, str]:
        """Check if we should prevent oscillating decisions"""
        if vm_name not in self.decision_history:
            return True, "No previous decisions"
        
        recent_decisions = self.decision_history[vm_name][-5:]  # Last 5 decisions
        
        if len(recent_decisions) < 2:
            return True, "Insufficient decision history"
        
        # Check time since last scaling action
        last_decision = recent_decisions[-1]
        if last_decision.get('decision') != 'maintain':
            last_action_time = datetime.fromisoformat(last_decision['timestamp'])
            time_since_last = datetime.now(timezone.utc) - last_action_time
            
            if time_since_last < self.min_time_between_scaling:
                return False, f"Too soon since last scaling action ({time_since_last.total_seconds()//60:.0f} minutes ago)"
        
        # Check for oscillation pattern
        if len(recent_decisions) >= 3:
            last_actions = [d.get('decision', 'maintain') for d in recent_decisions[-3:]]
            
            # Pattern: scale_up -> scale_down -> scale_up (or reverse)
            if (last_actions == ['scale_up', 'scale_down', 'scale_up'] or 
                last_actions == ['scale_down', 'scale_up', 'scale_down']):
                return False, "Preventing oscillation pattern detected"
        
        return True, "Hysteresis check passed"
    
    def calculate_risk_assessment(self, context: DecisionContext, 
                                proposed_decision: str) -> Tuple[str, List[str]]:
        """Assess risks of the proposed decision"""
        risks = []
        
        current_health = context.current_metrics.get('overall_health', 'unknown')
        
        if proposed_decision == "scale_up":
            # Risks of scaling up
            if current_health == "healthy":
                risks.append("May be scaling up unnecessarily, increasing costs")
            
            next_size = CostCalculator.get_next_size_up(context.current_vm_size)
            if not next_size:
                risks.append("Already at maximum VM size")
            else:
                cost_increase = CostCalculator.calculate_potential_savings(
                    context.current_vm_size, next_size, 24
                )
                if abs(cost_increase) > 2.0:  # > $2/day increase
                    risks.append(f"Significant cost increase: ${abs(cost_increase):.2f}/day")
        
        elif proposed_decision == "scale_down":
            # Risks of scaling down
            if current_health in ["warning", "critical"]:
                risks.append("Scaling down during performance issues may worsen situation")
            
            cpu_trend = context.current_metrics.get('cpu_trend', 'stable')
            memory_trend = context.current_metrics.get('memory_trend', 'stable')
            
            if cpu_trend == "increasing" or memory_trend == "increasing":
                risks.append("Resource usage is trending upward, scaling down may cause issues")
            
            next_size = CostCalculator.get_next_size_down(context.current_vm_size)
            if not next_size:
                risks.append("Already at minimum VM size")
        
        # Overall risk level
        if len(risks) == 0:
            risk_level = "low"
        elif len(risks) <= 2:
            risk_level = "medium"
        else:
            risk_level = "high"
        
        return risk_level, risks
    
    def make_decision(self, context: DecisionContext) -> ScalingDecision:
        """Make intelligent scaling decision based on all available information"""
        
        # Step 1: Analyze current metrics
        metrics_analysis = self.analyze_metrics(context.current_metrics)
        
        # Step 2: Incorporate ML predictions
        enhanced_analysis = self.incorporate_predictions(metrics_analysis, context.predictions)
        
        # Step 3: Apply decision logic
        base_decision = self._apply_decision_rules(enhanced_analysis, context)
        
        # Step 4: Check hysteresis
        hysteresis_ok, hysteresis_reason = self.check_hysteresis(context.vm_name, base_decision)
        
        if not hysteresis_ok:
            final_decision = "maintain"
            reasoning = f"Decision overridden by hysteresis control: {hysteresis_reason}"
            confidence = 0.9
        else:
            final_decision = base_decision
            reasoning = self._build_reasoning(enhanced_analysis, context, final_decision)
            confidence = self._calculate_confidence(enhanced_analysis, context, final_decision)
        
        # Step 5: Risk assessment
        risk_level, risk_factors = self.calculate_risk_assessment(context, final_decision)
        
        # Step 6: Calculate expected savings
        expected_savings = self._calculate_expected_savings(context, final_decision)
        
        # Step 7: Generate alternative actions
        alternatives = self._generate_alternatives(context, final_decision)
        
        # Record decision in history
        self._record_decision(context.vm_name, final_decision, confidence, reasoning)
        
        return ScalingDecision(
            vm_name=context.vm_name,
            decision=final_decision,
            confidence=confidence,
            reasoning=reasoning,
            expected_savings=expected_savings,
            risk_assessment=f"{risk_level} ({', '.join(risk_factors) if risk_factors else 'no specific risks'})",
            alternative_actions=alternatives
        )
    
    def _apply_decision_rules(self, analysis: Dict[str, Any], context: DecisionContext) -> str:
        """Apply rule-based decision logic"""
        
        overall_status = analysis["overall_status"]
        prediction_bias = analysis.get("prediction_bias", "neutral")
        prediction_confidence = analysis.get("prediction_confidence", 0.0)
        
        # Critical situations - immediate action needed
        if overall_status == "critical":
            return "scale_up"
        
        # High resource usage
        if overall_status == "high":
            # If ML also predicts scale up with good confidence, do it
            if prediction_bias == "scale_up" and prediction_confidence > 0.6:
                return "scale_up"
            # Otherwise, check if sustained high usage
            elif analysis["cpu_status"] == "high" and analysis["memory_status"] == "high":
                return "scale_up"
            else:
                return "maintain"  # Wait and see
        
        # Low resource usage
        if overall_status == "low":
            # If ML also predicts scale down with good confidence, do it
            if prediction_bias == "scale_down" and prediction_confidence > 0.7:
                return "scale_down"
            # Check if both CPU and memory are consistently low
            elif analysis["cpu_status"] == "low" and analysis["memory_status"] == "low":
                return "scale_down"
            else:
                return "maintain"
        
        # Normal status
        if overall_status == "normal":
            # Rely more heavily on ML predictions for normal status
            if prediction_bias == "scale_up" and prediction_confidence > 0.8:
                return "scale_up"
            elif prediction_bias == "scale_down" and prediction_confidence > 0.8:
                return "scale_down"
            else:
                return "maintain"
        
        return "maintain"  # Default safe action
    
    def _build_reasoning(self, analysis: Dict[str, Any], context: DecisionContext, decision: str) -> str:
        """Build human-readable reasoning for the decision"""
        
        reasons = []
        
        # Current metrics reasoning
        cpu_usage = context.current_metrics.get('cpu_usage', 0.0)
        memory_usage = context.current_metrics.get('memory_usage', 0.0)
        
        if analysis["overall_status"] == "critical":
            reasons.append(f"CRITICAL: CPU at {cpu_usage:.1f}% or Memory at {memory_usage:.1f}%")
        elif analysis["overall_status"] == "high":
            reasons.append(f"HIGH USAGE: CPU {cpu_usage:.1f}%, Memory {memory_usage:.1f}%")
        elif analysis["overall_status"] == "low":
            reasons.append(f"LOW USAGE: CPU {cpu_usage:.1f}%, Memory {memory_usage:.1f}%")
        
        # Prediction reasoning
        if context.predictions:
            pred_confidence = analysis.get("prediction_confidence", 0.0)
            pred_cpu = analysis.get("predicted_cpu", 0.0)
            pred_memory = analysis.get("predicted_memory", 0.0)
            
            if pred_confidence > 0.7:
                reasons.append(f"ML predicts: CPU {pred_cpu:.1f}%, Memory {pred_memory:.1f}% (confidence: {pred_confidence:.2f})")
        
        # Trend reasoning
        cpu_trend = context.current_metrics.get('cpu_trend', 'stable')
        memory_trend = context.current_metrics.get('memory_trend', 'stable')
        
        if cpu_trend != 'stable' or memory_trend != 'stable':
            reasons.append(f"Trends: CPU {cpu_trend}, Memory {memory_trend}")
        
        # Cost reasoning
        if decision == "scale_down":
            savings = CostCalculator.calculate_potential_savings(
                context.current_vm_size,
                CostCalculator.get_next_size_down(context.current_vm_size) or context.current_vm_size,
                24
            )
            if savings > 0:
                reasons.append(f"Potential savings: ${savings:.2f}/day")
        
        return " | ".join(reasons)
    
    def _calculate_confidence(self, analysis: Dict[str, Any], context: DecisionContext, decision: str) -> float:
        """Calculate confidence score for the decision"""
        
        confidence = 0.5  # Base confidence
        
        # Boost confidence for clear situations
        if analysis["overall_status"] == "critical":
            confidence += 0.4
        elif analysis["overall_status"] in ["high", "low"]:
            confidence += 0.2
        
        # ML prediction confidence contribution
        pred_confidence = analysis.get("prediction_confidence", 0.0)
        pred_bias = analysis.get("prediction_bias", "neutral")
        
        if pred_bias != "neutral":
            # If ML agrees with our decision, boost confidence
            if ((decision == "scale_up" and pred_bias == "scale_up") or
                (decision == "scale_down" and pred_bias == "scale_down")):
                confidence += pred_confidence * 0.3
        
        # Health status contribution
        health_score = context.current_metrics.get('health_score', 50.0)
        if decision == "scale_up" and health_score < 70:
            confidence += 0.2
        elif decision == "scale_down" and health_score > 90:
            confidence += 0.2
        
        # Trend consistency
        cpu_trend = context.current_metrics.get('cpu_trend', 'stable')
        memory_trend = context.current_metrics.get('memory_trend', 'stable')
        
        if decision == "scale_up" and (cpu_trend == "increasing" or memory_trend == "increasing"):
            confidence += 0.1
        elif decision == "scale_down" and (cpu_trend == "decreasing" and memory_trend == "decreasing"):
            confidence += 0.1
        
        return min(1.0, max(0.1, confidence))
    
    def _calculate_expected_savings(self, context: DecisionContext, decision: str) -> float:
        """Calculate expected cost savings (positive) or cost increase (negative)"""
        
        if decision == "scale_up":
            next_size = CostCalculator.get_next_size_up(context.current_vm_size)
            if next_size:
                return -CostCalculator.calculate_potential_savings(context.current_vm_size, next_size, 24)
        
        elif decision == "scale_down":
            next_size = CostCalculator.get_next_size_down(context.current_vm_size)
            if next_size:
                return CostCalculator.calculate_potential_savings(context.current_vm_size, next_size, 24)
        
        return 0.0
    
    def _generate_alternatives(self, context: DecisionContext, decision: str) -> List[str]:
        """Generate alternative actions"""
        alternatives = []
        
        if decision != "maintain":
            alternatives.append("maintain - Wait and monitor")
        
        if decision != "scale_up":
            next_up = CostCalculator.get_next_size_up(context.current_vm_size)
            if next_up:
                cost = CostCalculator.get_hourly_cost(next_up)
                alternatives.append(f"scale_up to {next_up} (${cost:.4f}/hour)")
        
        if decision != "scale_down":
            next_down = CostCalculator.get_next_size_down(context.current_vm_size)
            if next_down:
                cost = CostCalculator.get_hourly_cost(next_down)
                alternatives.append(f"scale_down to {next_down} (${cost:.4f}/hour)")
        
        # Advanced alternatives
        alternatives.append("schedule_scaling - Set up automated scaling rules")
        alternatives.append("alert_admin - Notify administrator for manual review")
        
        return alternatives
    
    def _record_decision(self, vm_name: str, decision: str, confidence: float, reasoning: str):
        """Record decision in history for pattern analysis"""
        if vm_name not in self.decision_history:
            self.decision_history[vm_name] = []
        
        decision_record = {
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'decision': decision,
            'confidence': confidence,
            'reasoning': reasoning
        }
        
        self.decision_history[vm_name].append(decision_record)
        
        # Keep only last 50 decisions per VM
        if len(self.decision_history[vm_name]) > 50:
            self.decision_history[vm_name] = self.decision_history[vm_name][-50:]

class DecisionAgent:
    """
    AI-powered decision agent for intelligent scaling decisions
    """
    
    def __init__(self):
        self.config = get_config()
        self.kafka_interface = AgentKafkaInterface("decision_agent", get_kafka_manager())
        self.decision_engine = DecisionEngine(self.config)
        self.running = False
        
        # Data storage for decision making
        self.current_metrics: Dict[str, Dict[str, Any]] = {}
        self.current_predictions: Dict[str, Dict[str, Any]] = {}
        self.vm_sizes: Dict[str, str] = {}  # Track current VM sizes
        
        # Performance tracking
        self.decision_stats = {
            'total_decisions': 0,
            'scale_up_decisions': 0,
            'scale_down_decisions': 0,
            'maintain_decisions': 0,
            'average_confidence': 0.0
        }
        
        # Register message handlers
        kafka_manager = get_kafka_manager()
        kafka_manager.register_message_handler("metrics_data", self.handle_metrics_data)
        kafka_manager.register_message_handler("resource_prediction", self.handle_prediction_data)
        kafka_manager.register_message_handler("action_result", self.handle_action_result)
    
    async def start(self):
        """Start the decision agent"""
        logger.info("Starting AI-Powered Decision Agent...")
        self.running = True
        
        # Initialize Kafka consumer
        kafka_manager = get_kafka_manager()
        kafka_manager.initialize_consumer(
            group_id=self.config.kafka.group_decision,
            topics=[
                self.config.kafka.topic_metrics,
                self.config.kafka.topic_predictions,
                self.config.kafka.topic_actions
            ]
        )
        kafka_manager.start_consuming(self.config.kafka.group_decision)
        
        # Start decision loop
        await self.decision_loop()
    
    def handle_metrics_data(self, message: Message):
        """Handle incoming metrics data"""
        try:
            payload = message.payload
            vm_name = payload.get('vm_name')
            metrics = payload.get('metrics', {})
            
            if vm_name and metrics:
                self.current_metrics[vm_name] = metrics
                
                # Extract VM size if available
                vm_size = metrics.get('vm_size')
                if vm_size:
                    self.vm_sizes[vm_name] = vm_size
                
                logger.debug(f"Received metrics for {vm_name}")
        
        except Exception as e:
            logger.error(f"Error handling metrics data: {e}")
    
    def handle_prediction_data(self, message: Message):
        """Handle incoming prediction data"""
        try:
            payload = message.payload
            vm_name = payload.get('vm_name')
            predictions = payload.get('predictions', {})
            
            if vm_name and predictions:
                self.current_predictions[vm_name] = predictions
                logger.debug(f"Received predictions for {vm_name}")
        
        except Exception as e:
            logger.error(f"Error handling prediction data: {e}")
    
    def handle_action_result(self, message: Message):
        """Handle scaling action results"""
        try:
            payload = message.payload
            vm_name = payload.get('vm_name')
            success = payload.get('success', False)
            action = payload.get('action', '')
            
            if success and vm_name in self.vm_sizes:
                # Update our knowledge of VM size after successful scaling
                if "scale_up" in action:
                    current_size = self.vm_sizes[vm_name]
                    new_size = CostCalculator.get_next_size_up(current_size)
                    if new_size:
                        self.vm_sizes[vm_name] = new_size
                        logger.info(f"Updated {vm_name} size to {new_size} after successful scale up")
                
                elif "scale_down" in action:
                    current_size = self.vm_sizes[vm_name]
                    new_size = CostCalculator.get_next_size_down(current_size)
                    if new_size:
                        self.vm_sizes[vm_name] = new_size
                        logger.info(f"Updated {vm_name} size to {new_size} after successful scale down")
        
        except Exception as e:
            logger.error(f"Error handling action result: {e}")
    
    async def decision_loop(self):
        """Main decision-making loop"""
        while self.running:
            try:
                # Make decisions for all VMs with available data
                for vm_name in self.current_metrics.keys():
                    await self.make_decision_for_vm(vm_name)
                
                # Wait before next decision cycle
                await asyncio.sleep(self.config.monitoring.interval_seconds)
                
            except Exception as e:
                logger.error(f"Error in decision loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    async def make_decision_for_vm(self, vm_name: str):
        """Make scaling decision for a specific VM"""
        try:
            # Get current data
            metrics = self.current_metrics.get(vm_name, {})
            predictions = self.current_predictions.get(vm_name)
            vm_size = self.vm_sizes.get(vm_name, "Standard_B2s")  # Default
            
            if not metrics:
                logger.debug(f"No metrics available for {vm_name}, skipping decision")
                return
            
            # Create decision context
            context = DecisionContext(
                vm_name=vm_name,
                current_metrics=metrics,
                predictions=predictions,
                historical_decisions=self.decision_engine.decision_history.get(vm_name, []),
                current_vm_size=vm_size,
                cost_per_hour=CostCalculator.get_hourly_cost(vm_size),
                last_scaling_action=None  # TODO: Track from action results
            )
            
            # Make decision
            decision = self.decision_engine.make_decision(context)
            
            # Send decision if action needed
            if decision.decision != "maintain":
                await self.send_decision(decision)
            
            # Update statistics
            self._update_decision_stats(decision)
            
            logger.info(f"Decision for {vm_name}: {decision.decision} "
                       f"(confidence: {decision.confidence:.2f}) - {decision.reasoning}")
        
        except Exception as e:
            logger.error(f"Error making decision for {vm_name}: {e}")
    
    async def send_decision(self, decision: ScalingDecision):
        """Send scaling decision via Kafka"""
        try:
            success = self.kafka_interface.send_decision(
                vm_name=decision.vm_name,
                decision=decision.decision,
                reasoning=f"{decision.reasoning} | Risk: {decision.risk_assessment} | "
                         f"Expected savings: ${decision.expected_savings:.2f}/day | "
                         f"Confidence: {decision.confidence:.2f}"
            )
            
            if success:
                logger.info(f"Sent {decision.decision} decision for {decision.vm_name}")
            else:
                logger.error(f"Failed to send decision for {decision.vm_name}")
        
        except Exception as e:
            logger.error(f"Error sending decision: {e}")
    
    def _update_decision_stats(self, decision: ScalingDecision):
        """Update decision statistics"""
        self.decision_stats['total_decisions'] += 1
        
        if decision.decision == "scale_up":
            self.decision_stats['scale_up_decisions'] += 1
        elif decision.decision == "scale_down":
            self.decision_stats['scale_down_decisions'] += 1
        else:
            self.decision_stats['maintain_decisions'] += 1
        
        # Update average confidence
        total = self.decision_stats['total_decisions']
        current_avg = self.decision_stats['average_confidence']
        self.decision_stats['average_confidence'] = (
            (current_avg * (total - 1) + decision.confidence) / total
        )
    
    def get_decision_statistics(self) -> Dict[str, Any]:
        """Get decision-making statistics"""
        return self.decision_stats.copy()
    
    def stop(self):
        """Stop the decision agent"""
        logger.info("Stopping Decision Agent...")
        self.running = False

async def main():
    """Main function for running the decision agent"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('decision_agent.log'),
            logging.StreamHandler()
        ]
    )
    
    agent = DecisionAgent()
    
    try:
        await agent.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        agent.stop()

if __name__ == "__main__":
    asyncio.run(main())