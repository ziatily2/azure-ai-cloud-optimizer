#!/usr/bin/env python3
"""
Intelligent Automation Engine
Advanced AI-driven automation with self-learning capabilities
"""

import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import asyncio
import json

# Advanced ML imports
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.cluster import KMeans, DBSCAN
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, mean_squared_error
import xgboost as xgb
import lightgbm as lgb

# Deep Learning
import tensorflow as tf
from tensorflow.keras.models import Sequential, Model
from tensorflow.keras.layers import Dense, LSTM, Dropout, BatchNormalization, Input
from tensorflow.keras.optimizers import Adam

# Reinforcement Learning simulation
import random

from ..config.basic_config import get_config
from .advanced_ml_engine import get_advanced_ml_engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class AutomationRule:
    """Intelligent automation rule"""
    rule_id: str
    name: str
    condition: Dict[str, Any]
    action: Dict[str, Any]
    confidence_threshold: float
    priority: int
    is_active: bool
    success_rate: float
    last_triggered: Optional[datetime]
    trigger_count: int

@dataclass
class AutomationDecision:
    """AI-driven automation decision"""
    decision_id: str
    rule_id: str
    action_type: str
    confidence: float
    reasoning: str
    expected_outcome: Dict[str, Any]
    risk_assessment: Dict[str, Any]
    should_execute: bool
    human_approval_required: bool

@dataclass
class LearningOutcome:
    """Learning outcome from automation execution"""
    decision_id: str
    execution_success: bool
    actual_outcome: Dict[str, Any]
    expected_outcome: Dict[str, Any]
    performance_delta: float
    lessons_learned: List[str]
    model_updates: Dict[str, Any]

@dataclass
class IntelligentInsight:
    """AI-generated insight"""
    insight_id: str
    category: str
    title: str
    description: str
    confidence: float
    impact_score: float
    suggested_actions: List[str]
    supporting_evidence: Dict[str, Any]
    generated_at: datetime

class IntelligentAutomationEngine:
    """Advanced AI automation engine with self-learning capabilities"""
    
    def __init__(self):
        self.config = get_config()
        self.ml_engine = get_advanced_ml_engine()
        
        # Automation state
        self.automation_rules: List[AutomationRule] = []
        self.decision_history: List[AutomationDecision] = []
        self.learning_outcomes: List[LearningOutcome] = []
        self.intelligent_insights: List[IntelligentInsight] = []
        
        # ML Models for intelligent automation
        self.decision_classifier = None
        self.outcome_predictor = None
        self.risk_assessor = None
        self.pattern_detector = None
        
        # Reinforcement Learning agent
        self.rl_agent = SimpleRLAgent()
        
        # Learning parameters
        self.learning_rate = 0.01
        self.confidence_threshold = 0.8
        self.human_approval_threshold = 0.9
        
        self._initialize_default_rules()
        self._initialize_ml_models()
        
        logger.info("Intelligent Automation Engine initialized")
    
    def _initialize_default_rules(self):
        """Initialize default automation rules"""
        default_rules = [
            AutomationRule(
                rule_id="cpu_scale_up",
                name="CPU Scale Up Automation",
                condition={
                    "cpu_usage": {"operator": ">", "value": 80},
                    "duration": {"operator": ">", "value": 300},  # 5 minutes
                    "trend": {"operator": "==", "value": "increasing"}
                },
                action={
                    "type": "scale_up",
                    "resource": "cpu",
                    "magnitude": "moderate"
                },
                confidence_threshold=0.75,
                priority=1,
                is_active=True,
                success_rate=0.85,
                last_triggered=None,
                trigger_count=0
            ),
            AutomationRule(
                rule_id="memory_optimization",
                name="Memory Optimization Automation",
                condition={
                    "memory_usage": {"operator": ">", "value": 85},
                    "memory_trend": {"operator": "==", "value": "increasing"},
                    "swap_usage": {"operator": ">", "value": 10}
                },
                action={
                    "type": "optimize_memory",
                    "actions": ["clear_cache", "restart_services", "scale_memory"]
                },
                confidence_threshold=0.70,
                priority=2,
                is_active=True,
                success_rate=0.78,
                last_triggered=None,
                trigger_count=0
            ),
            AutomationRule(
                rule_id="cost_optimization",
                name="Intelligent Cost Optimization",
                condition={
                    "cost_efficiency": {"operator": "<", "value": 70},
                    "resource_waste": {"operator": ">", "value": 30},
                    "time_period": {"operator": "==", "value": "low_usage"}
                },
                action={
                    "type": "cost_optimize",
                    "actions": ["scale_down", "schedule_shutdown", "optimize_storage"]
                },
                confidence_threshold=0.80,
                priority=3,
                is_active=True,
                success_rate=0.92,
                last_triggered=None,
                trigger_count=0
            ),
            AutomationRule(
                rule_id="anomaly_response",
                name="Anomaly Response Automation",
                condition={
                    "anomaly_detected": {"operator": "==", "value": True},
                    "anomaly_severity": {"operator": ">=", "value": "medium"},
                    "confidence": {"operator": ">", "value": 0.8}
                },
                action={
                    "type": "anomaly_response",
                    "actions": ["alert", "investigate", "auto_remediate"]
                },
                confidence_threshold=0.85,
                priority=1,
                is_active=True,
                success_rate=0.88,
                last_triggered=None,
                trigger_count=0
            ),
            AutomationRule(
                rule_id="predictive_scaling",
                name="Predictive Scaling Automation",
                condition={
                    "predicted_load_increase": {"operator": ">", "value": 50},
                    "prediction_confidence": {"operator": ">", "value": 0.8},
                    "time_to_impact": {"operator": "<", "value": 1800}  # 30 minutes
                },
                action={
                    "type": "predictive_scale",
                    "timing": "proactive",
                    "magnitude": "predicted_demand"
                },
                confidence_threshold=0.85,
                priority=1,
                is_active=True,
                success_rate=0.91,
                last_triggered=None,
                trigger_count=0
            )
        ]
        
        self.automation_rules.extend(default_rules)
    
    def _initialize_ml_models(self):
        """Initialize ML models for intelligent decision making"""
        try:
            # Decision Classifier - decides whether to execute automation
            self.decision_classifier = RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                random_state=42
            )
            
            # Outcome Predictor - predicts automation success
            self.outcome_predictor = GradientBoostingRegressor(
                n_estimators=50,
                learning_rate=0.1,
                random_state=42
            )
            
            # Risk Assessor - assesses risk of automation actions
            self.risk_assessor = xgb.XGBClassifier(
                n_estimators=50,
                max_depth=6,
                random_state=42
            )
            
            # Pattern Detector - detects patterns in system behavior
            self.pattern_detector = KMeans(n_clusters=5, random_state=42)
            
            logger.info("ML models initialized for intelligent automation")
            
        except Exception as e:
            logger.error(f"Error initializing ML models: {e}")
    
    async def process_automation_decision(self, current_metrics: Dict[str, Any], 
                                        predictions: Dict[str, Any] = None) -> List[AutomationDecision]:
        """Process intelligent automation decisions based on current state"""
        try:
            decisions = []
            
            # Evaluate each automation rule
            for rule in self.automation_rules:
                if not rule.is_active:
                    continue
                
                # Check if rule conditions are met
                if self._evaluate_rule_conditions(rule, current_metrics, predictions):
                    # Generate automation decision
                    decision = await self._generate_automation_decision(rule, current_metrics, predictions)
                    
                    if decision:
                        decisions.append(decision)
            
            # Apply intelligent filtering and prioritization
            filtered_decisions = await self._filter_and_prioritize_decisions(decisions, current_metrics)
            
            # Learn from decision patterns
            await self._learn_from_decision_patterns(filtered_decisions, current_metrics)
            
            return filtered_decisions
            
        except Exception as e:
            logger.error(f"Error processing automation decisions: {e}")
            return []
    
    def _evaluate_rule_conditions(self, rule: AutomationRule, metrics: Dict[str, Any], 
                                predictions: Dict[str, Any] = None) -> bool:
        """Evaluate if automation rule conditions are met"""
        try:
            for condition_key, condition in rule.condition.items():
                # Get the actual value from metrics or predictions
                actual_value = self._get_metric_value(condition_key, metrics, predictions)
                
                if actual_value is None:
                    continue
                
                operator = condition.get("operator")
                expected_value = condition.get("value")
                
                # Evaluate condition
                if not self._evaluate_condition(actual_value, operator, expected_value):
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Error evaluating rule conditions: {e}")
            return False
    
    def _get_metric_value(self, key: str, metrics: Dict[str, Any], 
                         predictions: Dict[str, Any] = None):
        """Get metric value from current metrics or predictions"""
        # Check current metrics first
        if key in metrics:
            return metrics[key]
        
        # Check predictions
        if predictions and key in predictions:
            return predictions[key]
        
        # Handle special computed metrics
        if key == "resource_waste" and "cpu_usage" in metrics:
            return 100 - metrics["cpu_usage"]
        
        if key == "cost_efficiency" and "cpu_usage" in metrics:
            # Simple cost efficiency calculation
            return metrics["cpu_usage"] * 1.2  # Simplified
        
        if key == "time_period":
            hour = datetime.now().hour
            if 22 <= hour or hour <= 6:
                return "low_usage"
            elif 9 <= hour <= 17:
                return "high_usage"
            else:
                return "medium_usage"
        
        return None
    
    def _evaluate_condition(self, actual: Any, operator: str, expected: Any) -> bool:
        """Evaluate a single condition"""
        try:
            if operator == ">":
                return float(actual) > float(expected)
            elif operator == ">=":
                return float(actual) >= float(expected)
            elif operator == "<":
                return float(actual) < float(expected)
            elif operator == "<=":
                return float(actual) <= float(expected)
            elif operator == "==":
                return actual == expected
            elif operator == "!=":
                return actual != expected
            elif operator == "in":
                return actual in expected
            else:
                return False
        except (ValueError, TypeError):
            return str(actual) == str(expected)
    
    async def _generate_automation_decision(self, rule: AutomationRule, 
                                          metrics: Dict[str, Any], 
                                          predictions: Dict[str, Any] = None) -> Optional[AutomationDecision]:
        """Generate intelligent automation decision"""
        try:
            decision_id = f"decision_{datetime.now().strftime('%Y%m%d_%H%M%S')}_{rule.rule_id}"
            
            # Calculate confidence using ML models
            confidence = await self._calculate_decision_confidence(rule, metrics, predictions)
            
            # Generate reasoning
            reasoning = self._generate_decision_reasoning(rule, metrics, confidence)
            
            # Predict expected outcome
            expected_outcome = await self._predict_automation_outcome(rule, metrics)
            
            # Assess risk
            risk_assessment = await self._assess_automation_risk(rule, metrics, expected_outcome)
            
            # Determine if execution should proceed
            should_execute = confidence >= rule.confidence_threshold and risk_assessment["risk_level"] != "critical"
            
            # Determine if human approval is required
            human_approval_required = (
                confidence < self.human_approval_threshold or 
                risk_assessment["risk_level"] in ["high", "critical"] or
                rule.success_rate < 0.8
            )
            
            decision = AutomationDecision(
                decision_id=decision_id,
                rule_id=rule.rule_id,
                action_type=rule.action.get("type", "unknown"),
                confidence=confidence,
                reasoning=reasoning,
                expected_outcome=expected_outcome,
                risk_assessment=risk_assessment,
                should_execute=should_execute,
                human_approval_required=human_approval_required
            )
            
            self.decision_history.append(decision)
            return decision
            
        except Exception as e:
            logger.error(f"Error generating automation decision: {e}")
            return None
    
    async def _calculate_decision_confidence(self, rule: AutomationRule, 
                                           metrics: Dict[str, Any], 
                                           predictions: Dict[str, Any] = None) -> float:
        """Calculate confidence for automation decision using ML"""
        try:
            # Base confidence from rule success rate
            base_confidence = rule.success_rate
            
            # Adjust based on current system state
            state_confidence = self._assess_system_state_confidence(metrics)
            
            # Adjust based on predictions if available
            prediction_confidence = 1.0
            if predictions:
                prediction_confidence = predictions.get("confidence", 1.0)
            
            # Adjust based on historical patterns
            pattern_confidence = await self._assess_pattern_confidence(rule, metrics)
            
            # Combine confidences (weighted average)
            overall_confidence = (
                base_confidence * 0.3 +
                state_confidence * 0.25 +
                prediction_confidence * 0.25 +
                pattern_confidence * 0.2
            )
            
            return min(1.0, max(0.0, overall_confidence))
            
        except Exception as e:
            logger.error(f"Error calculating decision confidence: {e}")
            return 0.5
    
    def _assess_system_state_confidence(self, metrics: Dict[str, Any]) -> float:
        """Assess confidence based on current system state"""
        try:
            confidence = 1.0
            
            # Reduce confidence if system is unstable
            cpu_usage = metrics.get("cpu_usage", 0)
            memory_usage = metrics.get("memory_usage", 0)
            
            if cpu_usage > 95 or memory_usage > 95:
                confidence *= 0.7  # High utilization reduces confidence
            elif cpu_usage > 85 or memory_usage > 85:
                confidence *= 0.9
            
            # Check for anomalies
            if metrics.get("anomaly_detected", False):
                confidence *= 0.8
            
            # Check system health
            health_score = metrics.get("health_score", 100)
            if health_score < 80:
                confidence *= 0.85
            
            return confidence
            
        except Exception as e:
            logger.error(f"Error assessing system state confidence: {e}")
            return 0.8
    
    async def _assess_pattern_confidence(self, rule: AutomationRule, 
                                       metrics: Dict[str, Any]) -> float:
        """Assess confidence based on historical patterns"""
        try:
            # Analyze similar historical decisions
            similar_decisions = [
                decision for decision in self.decision_history
                if decision.rule_id == rule.rule_id
            ]
            
            if len(similar_decisions) < 5:
                return 0.8  # Default confidence for new rules
            
            # Calculate success rate of similar decisions
            recent_decisions = similar_decisions[-20:]  # Last 20 decisions
            
            success_count = 0
            for decision in recent_decisions:
                # Find corresponding learning outcome
                outcome = next(
                    (lo for lo in self.learning_outcomes if lo.decision_id == decision.decision_id),
                    None
                )
                if outcome and outcome.execution_success:
                    success_count += 1
            
            pattern_confidence = success_count / len(recent_decisions) if recent_decisions else 0.8
            
            return pattern_confidence
            
        except Exception as e:
            logger.error(f"Error assessing pattern confidence: {e}")
            return 0.8
    
    def _generate_decision_reasoning(self, rule: AutomationRule, 
                                   metrics: Dict[str, Any], confidence: float) -> str:
        """Generate human-readable reasoning for the decision"""
        reasoning_parts = []
        
        # Rule-based reasoning
        reasoning_parts.append(f"Rule '{rule.name}' triggered based on current conditions")
        
        # Metric-based reasoning
        key_metrics = []
        for condition_key in rule.condition.keys():
            value = self._get_metric_value(condition_key, metrics)
            if value is not None:
                key_metrics.append(f"{condition_key}: {value}")
        
        if key_metrics:
            reasoning_parts.append(f"Key metrics: {', '.join(key_metrics)}")
        
        # Confidence reasoning
        if confidence > 0.9:
            reasoning_parts.append("High confidence based on historical success")
        elif confidence > 0.7:
            reasoning_parts.append("Moderate confidence with good historical performance")
        else:
            reasoning_parts.append("Lower confidence due to system conditions or limited history")
        
        # Historical performance
        reasoning_parts.append(f"Rule has {rule.success_rate:.0%} historical success rate")
        
        return ". ".join(reasoning_parts)
    
    async def _predict_automation_outcome(self, rule: AutomationRule, 
                                        metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Predict the outcome of automation action"""
        try:
            action_type = rule.action.get("type")
            
            expected_outcome = {
                "performance_improvement": 0.0,
                "cost_impact": 0.0,
                "risk_level": "low",
                "estimated_duration": 300,  # 5 minutes
                "success_probability": rule.success_rate
            }
            
            # Predict based on action type
            if action_type == "scale_up":
                expected_outcome.update({
                    "performance_improvement": 25.0,  # 25% improvement
                    "cost_impact": 15.0,  # 15% cost increase
                    "risk_level": "low"
                })
            elif action_type == "scale_down":
                expected_outcome.update({
                    "performance_improvement": -10.0,  # Potential 10% degradation
                    "cost_impact": -30.0,  # 30% cost reduction
                    "risk_level": "medium"
                })
            elif action_type == "optimize_memory":
                expected_outcome.update({
                    "performance_improvement": 15.0,
                    "cost_impact": 0.0,
                    "risk_level": "low"
                })
            elif action_type == "cost_optimize":
                expected_outcome.update({
                    "performance_improvement": 0.0,
                    "cost_impact": -25.0,
                    "risk_level": "medium"
                })
            
            return expected_outcome
            
        except Exception as e:
            logger.error(f"Error predicting automation outcome: {e}")
            return {"success_probability": 0.5, "risk_level": "medium"}
    
    async def _assess_automation_risk(self, rule: AutomationRule, metrics: Dict[str, Any], 
                                    expected_outcome: Dict[str, Any]) -> Dict[str, Any]:
        """Assess risk of executing automation action"""
        try:
            risk_factors = []
            risk_score = 0.0
            
            # System state risks
            cpu_usage = metrics.get("cpu_usage", 0)
            memory_usage = metrics.get("memory_usage", 0)
            
            if cpu_usage > 90:
                risk_factors.append("High CPU utilization")
                risk_score += 0.3
            
            if memory_usage > 90:
                risk_factors.append("High memory utilization")
                risk_score += 0.3
            
            # Action-specific risks
            action_type = rule.action.get("type")
            
            if action_type == "scale_down" and cpu_usage > 70:
                risk_factors.append("Scale down during moderate load")
                risk_score += 0.2
            
            if action_type == "restart_services":
                risk_factors.append("Service restart causes temporary disruption")
                risk_score += 0.4
            
            # Historical risk assessment
            if rule.success_rate < 0.8:
                risk_factors.append("Low historical success rate")
                risk_score += 0.2
            
            # Determine risk level
            if risk_score <= 0.3:
                risk_level = "low"
            elif risk_score <= 0.6:
                risk_level = "medium"
            elif risk_score <= 0.8:
                risk_level = "high"
            else:
                risk_level = "critical"
            
            return {
                "risk_level": risk_level,
                "risk_score": risk_score,
                "risk_factors": risk_factors,
                "mitigation_strategies": self._generate_risk_mitigation(risk_factors)
            }
            
        except Exception as e:
            logger.error(f"Error assessing automation risk: {e}")
            return {"risk_level": "medium", "risk_score": 0.5, "risk_factors": []}
    
    def _generate_risk_mitigation(self, risk_factors: List[str]) -> List[str]:
        """Generate risk mitigation strategies"""
        mitigation_strategies = []
        
        for factor in risk_factors:
            if "High CPU" in factor:
                mitigation_strategies.append("Monitor CPU usage during execution")
            elif "High memory" in factor:
                mitigation_strategies.append("Implement memory monitoring and rollback")
            elif "Scale down" in factor:
                mitigation_strategies.append("Gradual scaling with performance monitoring")
            elif "restart" in factor:
                mitigation_strategies.append("Schedule restart during low-traffic period")
            elif "success rate" in factor:
                mitigation_strategies.append("Increase monitoring and validation checks")
        
        return mitigation_strategies
    
    async def _filter_and_prioritize_decisions(self, decisions: List[AutomationDecision], 
                                             metrics: Dict[str, Any]) -> List[AutomationDecision]:
        """Filter and prioritize automation decisions intelligently"""
        try:
            if not decisions:
                return decisions
            
            # Filter out conflicting decisions
            filtered_decisions = self._resolve_conflicts(decisions)
            
            # Prioritize based on impact and confidence
            prioritized_decisions = sorted(
                filtered_decisions,
                key=lambda d: (d.confidence * self._calculate_impact_score(d)),
                reverse=True
            )
            
            # Limit to top 3 decisions to avoid overwhelming the system
            return prioritized_decisions[:3]
            
        except Exception as e:
            logger.error(f"Error filtering and prioritizing decisions: {e}")
            return decisions
    
    def _resolve_conflicts(self, decisions: List[AutomationDecision]) -> List[AutomationDecision]:
        """Resolve conflicting automation decisions"""
        # Group decisions by resource type
        resource_groups = {}
        for decision in decisions:
            resource = self._get_decision_resource(decision)
            if resource not in resource_groups:
                resource_groups[resource] = []
            resource_groups[resource].append(decision)
        
        # For each resource, keep only the highest confidence decision
        filtered_decisions = []
        for resource, group in resource_groups.items():
            if len(group) == 1:
                filtered_decisions.extend(group)
            else:
                # Choose decision with highest confidence
                best_decision = max(group, key=lambda d: d.confidence)
                filtered_decisions.append(best_decision)
        
        return filtered_decisions
    
    def _get_decision_resource(self, decision: AutomationDecision) -> str:
        """Get the resource type affected by the decision"""
        action_type = decision.action_type
        
        if "cpu" in action_type.lower() or "scale" in action_type.lower():
            return "compute"
        elif "memory" in action_type.lower():
            return "memory"
        elif "cost" in action_type.lower():
            return "cost"
        elif "storage" in action_type.lower():
            return "storage"
        else:
            return "general"
    
    def _calculate_impact_score(self, decision: AutomationDecision) -> float:
        """Calculate the potential impact score of a decision"""
        base_score = 1.0
        
        # Adjust based on expected outcome
        expected_outcome = decision.expected_outcome
        
        performance_improvement = expected_outcome.get("performance_improvement", 0)
        cost_impact = abs(expected_outcome.get("cost_impact", 0))
        
        # Higher impact for significant performance improvements or cost savings
        impact_score = base_score + (performance_improvement / 100) + (cost_impact / 100)
        
        # Reduce impact for high-risk decisions
        risk_level = decision.risk_assessment.get("risk_level", "medium")
        if risk_level == "high":
            impact_score *= 0.7
        elif risk_level == "critical":
            impact_score *= 0.3
        
        return impact_score
    
    async def _learn_from_decision_patterns(self, decisions: List[AutomationDecision], 
                                          metrics: Dict[str, Any]):
        """Learn from decision patterns to improve future decisions"""
        try:
            if not decisions:
                return
            
            # Update RL agent with current state and decisions
            state = self._encode_system_state(metrics)
            actions = [self._encode_decision_action(d) for d in decisions]
            
            for action in actions:
                self.rl_agent.update_q_table(state, action, reward=0.1)  # Small positive reward for making decisions
            
            # Generate intelligent insights
            insights = await self._generate_intelligent_insights(decisions, metrics)
            self.intelligent_insights.extend(insights)
            
            # Keep only recent insights (last 100)
            self.intelligent_insights = self.intelligent_insights[-100:]
            
        except Exception as e:
            logger.error(f"Error learning from decision patterns: {e}")
    
    def _encode_system_state(self, metrics: Dict[str, Any]) -> str:
        """Encode system state for RL agent"""
        cpu_bucket = "low" if metrics.get("cpu_usage", 0) < 50 else "medium" if metrics.get("cpu_usage", 0) < 80 else "high"
        memory_bucket = "low" if metrics.get("memory_usage", 0) < 50 else "medium" if metrics.get("memory_usage", 0) < 80 else "high"
        health_bucket = "good" if metrics.get("health_score", 100) > 80 else "poor"
        
        return f"{cpu_bucket}_{memory_bucket}_{health_bucket}"
    
    def _encode_decision_action(self, decision: AutomationDecision) -> str:
        """Encode decision action for RL agent"""
        return f"{decision.action_type}_{decision.risk_assessment.get('risk_level', 'medium')}"
    
    async def _generate_intelligent_insights(self, decisions: List[AutomationDecision], 
                                           metrics: Dict[str, Any]) -> List[IntelligentInsight]:
        """Generate intelligent insights from automation patterns"""
        insights = []
        
        try:
            # Insight about decision frequency
            if len(self.decision_history) > 10:
                recent_decisions = self.decision_history[-10:]
                decision_types = [d.action_type for d in recent_decisions]
                most_common = max(set(decision_types), key=decision_types.count)
                
                if decision_types.count(most_common) > 3:
                    insights.append(IntelligentInsight(
                        insight_id=f"insight_{datetime.now().strftime('%Y%m%d_%H%M%S')}_frequency",
                        category="pattern_analysis",
                        title="Frequent Automation Pattern Detected",
                        description=f"The system has triggered '{most_common}' automation {decision_types.count(most_common)} times recently. This may indicate a recurring issue.",
                        confidence=0.8,
                        impact_score=0.7,
                        suggested_actions=[
                            f"Investigate root cause of frequent {most_common} needs",
                            "Consider adjusting thresholds or adding preventive measures",
                            "Review system capacity planning"
                        ],
                        supporting_evidence={
                            "decision_count": decision_types.count(most_common),
                            "decision_type": most_common,
                            "time_period": "last_10_decisions"
                        },
                        generated_at=datetime.now()
                    ))
            
            # Insight about system health trends
            health_score = metrics.get("health_score", 100)
            if health_score < 85:
                insights.append(IntelligentInsight(
                    insight_id=f"insight_{datetime.now().strftime('%Y%m%d_%H%M%S')}_health",
                    category="system_health",
                    title="System Health Degradation Detected",
                    description=f"System health score has dropped to {health_score:.1f}%. Proactive automation may be needed.",
                    confidence=0.9,
                    impact_score=0.8,
                    suggested_actions=[
                        "Enable more aggressive automation rules",
                        "Schedule system maintenance",
                        "Review resource allocation"
                    ],
                    supporting_evidence={
                        "current_health_score": health_score,
                        "threshold": 85
                    },
                    generated_at=datetime.now()
                ))
            
            # Insight about cost optimization opportunities
            cpu_usage = metrics.get("cpu_usage", 0)
            if cpu_usage < 30:
                insights.append(IntelligentInsight(
                    insight_id=f"insight_{datetime.now().strftime('%Y%m%d_%H%M%S')}_cost",
                    category="cost_optimization",
                    title="Significant Cost Optimization Opportunity",
                    description=f"CPU utilization is only {cpu_usage:.1f}%. Significant cost savings possible through right-sizing.",
                    confidence=0.85,
                    impact_score=0.9,
                    suggested_actions=[
                        "Consider scaling down to smaller instance size",
                        "Implement scheduled scaling for low-usage periods",
                        "Review workload distribution"
                    ],
                    supporting_evidence={
                        "cpu_utilization": cpu_usage,
                        "potential_savings": "30-50%"
                    },
                    generated_at=datetime.now()
                ))
            
        except Exception as e:
            logger.error(f"Error generating intelligent insights: {e}")
        
        return insights
    
    async def record_automation_outcome(self, decision_id: str, execution_success: bool, 
                                      actual_outcome: Dict[str, Any]):
        """Record the outcome of an automation execution for learning"""
        try:
            # Find the corresponding decision
            decision = next(
                (d for d in self.decision_history if d.decision_id == decision_id),
                None
            )
            
            if not decision:
                logger.warning(f"Decision {decision_id} not found for outcome recording")
                return
            
            # Calculate performance delta
            expected_outcome = decision.expected_outcome
            performance_delta = self._calculate_performance_delta(expected_outcome, actual_outcome)
            
            # Generate lessons learned
            lessons_learned = self._generate_lessons_learned(decision, execution_success, 
                                                           expected_outcome, actual_outcome)
            
            # Create learning outcome
            learning_outcome = LearningOutcome(
                decision_id=decision_id,
                execution_success=execution_success,
                actual_outcome=actual_outcome,
                expected_outcome=expected_outcome,
                performance_delta=performance_delta,
                lessons_learned=lessons_learned,
                model_updates={}
            )
            
            self.learning_outcomes.append(learning_outcome)
            
            # Update rule success rate
            await self._update_rule_success_rate(decision.rule_id, execution_success)
            
            # Update RL agent with reward
            state = self._encode_system_state(actual_outcome)
            action = self._encode_decision_action(decision)
            reward = 1.0 if execution_success else -0.5
            
            self.rl_agent.update_q_table(state, action, reward)
            
            logger.info(f"Recorded automation outcome for decision {decision_id}: success={execution_success}")
            
        except Exception as e:
            logger.error(f"Error recording automation outcome: {e}")
    
    def _calculate_performance_delta(self, expected: Dict[str, Any], 
                                   actual: Dict[str, Any]) -> float:
        """Calculate the performance delta between expected and actual outcomes"""
        try:
            # Focus on key performance metrics
            performance_metrics = ["performance_improvement", "cost_impact", "success_probability"]
            
            total_delta = 0.0
            metric_count = 0
            
            for metric in performance_metrics:
                if metric in expected and metric in actual:
                    expected_val = expected[metric]
                    actual_val = actual[metric]
                    
                    # Calculate relative error
                    if expected_val != 0:
                        delta = abs(actual_val - expected_val) / abs(expected_val)
                        total_delta += delta
                        metric_count += 1
            
            return total_delta / metric_count if metric_count > 0 else 0.0
            
        except Exception as e:
            logger.error(f"Error calculating performance delta: {e}")
            return 0.5
    
    def _generate_lessons_learned(self, decision: AutomationDecision, execution_success: bool,
                                expected_outcome: Dict[str, Any], actual_outcome: Dict[str, Any]) -> List[str]:
        """Generate lessons learned from automation execution"""
        lessons = []
        
        if execution_success:
            if decision.confidence < 0.8:
                lessons.append("Low confidence decision succeeded - consider adjusting confidence thresholds")
            
            performance_improvement = actual_outcome.get("performance_improvement", 0)
            expected_improvement = expected_outcome.get("performance_improvement", 0)
            
            if performance_improvement > expected_improvement * 1.2:
                lessons.append("Automation performed better than expected - consider more aggressive automation")
            
        else:
            if decision.confidence > 0.8:
                lessons.append("High confidence decision failed - review decision criteria")
            
            risk_level = decision.risk_assessment.get("risk_level", "medium")
            if risk_level == "low":
                lessons.append("Low risk decision failed - investigate unexpected factors")
        
        return lessons
    
    async def _update_rule_success_rate(self, rule_id: str, execution_success: bool):
        """Update the success rate for an automation rule"""
        try:
            rule = next((r for r in self.automation_rules if r.rule_id == rule_id), None)
            if not rule:
                return
            
            # Update trigger count
            rule.trigger_count += 1
            rule.last_triggered = datetime.now()
            
            # Update success rate using exponential moving average
            if rule.trigger_count == 1:
                rule.success_rate = 1.0 if execution_success else 0.0
            else:
                alpha = 0.1  # Learning rate
                new_success = 1.0 if execution_success else 0.0
                rule.success_rate = (1 - alpha) * rule.success_rate + alpha * new_success
            
        except Exception as e:
            logger.error(f"Error updating rule success rate: {e}")
    
    async def get_automation_status(self) -> Dict[str, Any]:
        """Get comprehensive automation engine status"""
        try:
            active_rules = [rule for rule in self.automation_rules if rule.is_active]
            recent_decisions = self.decision_history[-10:] if self.decision_history else []
            recent_insights = self.intelligent_insights[-5:] if self.intelligent_insights else []
            
            # Calculate overall automation health
            avg_success_rate = sum(rule.success_rate for rule in active_rules) / len(active_rules) if active_rules else 0.0
            
            return {
                "automation_health": {
                    "overall_success_rate": avg_success_rate,
                    "active_rules_count": len(active_rules),
                    "total_decisions": len(self.decision_history),
                    "learning_outcomes": len(self.learning_outcomes)
                },
                "active_rules": [
                    {
                        "rule_id": rule.rule_id,
                        "name": rule.name,
                        "success_rate": rule.success_rate,
                        "trigger_count": rule.trigger_count,
                        "last_triggered": rule.last_triggered.isoformat() if rule.last_triggered else None
                    }
                    for rule in active_rules
                ],
                "recent_decisions": [
                    {
                        "decision_id": decision.decision_id,
                        "action_type": decision.action_type,
                        "confidence": decision.confidence,
                        "should_execute": decision.should_execute,
                        "human_approval_required": decision.human_approval_required
                    }
                    for decision in recent_decisions
                ],
                "intelligent_insights": [
                    {
                        "category": insight.category,
                        "title": insight.title,
                        "confidence": insight.confidence,
                        "impact_score": insight.impact_score
                    }
                    for insight in recent_insights
                ],
                "rl_agent_stats": {
                    "q_table_size": len(self.rl_agent.q_table),
                    "exploration_rate": self.rl_agent.epsilon
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting automation status: {e}")
            return {"error": str(e)}


class SimpleRLAgent:
    """Simple Q-learning agent for automation optimization"""
    
    def __init__(self, learning_rate=0.1, discount_factor=0.9, epsilon=0.1):
        self.q_table = {}
        self.learning_rate = learning_rate
        self.discount_factor = discount_factor
        self.epsilon = epsilon  # Exploration rate
    
    def get_q_value(self, state: str, action: str) -> float:
        """Get Q-value for state-action pair"""
        return self.q_table.get((state, action), 0.0)
    
    def update_q_table(self, state: str, action: str, reward: float, next_state: str = None):
        """Update Q-table with new experience"""
        current_q = self.get_q_value(state, action)
        
        if next_state is None:
            # Simple update without next state
            new_q = current_q + self.learning_rate * (reward - current_q)
        else:
            # Q-learning update with next state
            max_next_q = max([self.get_q_value(next_state, a) for a in self._get_possible_actions(next_state)], default=0.0)
            new_q = current_q + self.learning_rate * (reward + self.discount_factor * max_next_q - current_q)
        
        self.q_table[(state, action)] = new_q
    
    def _get_possible_actions(self, state: str) -> List[str]:
        """Get possible actions for a state"""
        # Return actions that have been seen for this state
        return [action for (s, action) in self.q_table.keys() if s == state]
    
    def choose_action(self, state: str, possible_actions: List[str]) -> str:
        """Choose action using epsilon-greedy policy"""
        if random.random() < self.epsilon:
            # Explore
            return random.choice(possible_actions) if possible_actions else "no_action"
        else:
            # Exploit
            if not possible_actions:
                return "no_action"
            
            best_action = max(possible_actions, key=lambda a: self.get_q_value(state, a))
            return best_action


# Global intelligent automation engine instance
intelligent_automation_engine: Optional[IntelligentAutomationEngine] = None

def get_intelligent_automation_engine() -> IntelligentAutomationEngine:
    """Get global intelligent automation engine instance"""
    global intelligent_automation_engine
    if intelligent_automation_engine is None:
        intelligent_automation_engine = IntelligentAutomationEngine()
    return intelligent_automation_engine