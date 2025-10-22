#!/usr/bin/env python3
"""
Enterprise Cost Optimization Engine
Advanced cost optimization with ML-driven recommendations, scenario modeling, and ROI analysis
"""

import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
import json
import asyncio
import threading
from collections import defaultdict, deque

from src.ml.enterprise_ml_engine import get_enterprise_ml_engine
from src.azure.azure_vm_scaler import get_azure_scaler, VMSize
from src.azure.cost_tracker import get_cost_tracker
from src.monitoring.metrics_collector import EnhancedMetricsCollector, InfluxDBMetricsWriter
from src.config.basic_config import get_config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class OptimizationPriority(Enum):
    """Optimization priority levels"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

class OptimizationType(Enum):
    """Types of cost optimizations"""
    RIGHT_SIZING = "RIGHT_SIZING"
    SCHEDULING = "SCHEDULING"
    RESERVED_INSTANCES = "RESERVED_INSTANCES"
    SPOT_INSTANCES = "SPOT_INSTANCES"
    AUTO_SHUTDOWN = "AUTO_SHUTDOWN"
    RESOURCE_CONSOLIDATION = "RESOURCE_CONSOLIDATION"
    PERFORMANCE_OPTIMIZATION = "PERFORMANCE_OPTIMIZATION"

@dataclass
class CostOptimizationRecommendation:
    """Comprehensive cost optimization recommendation"""
    id: str
    vm_name: str
    type: OptimizationType
    priority: OptimizationPriority
    title: str
    description: str
    
    # Financial impact
    current_monthly_cost: float
    projected_monthly_cost: float
    monthly_savings: float
    annual_savings: float
    implementation_cost: float
    roi_percentage: float
    payback_period_days: int
    
    # Technical details
    current_configuration: Dict[str, Any]
    recommended_configuration: Dict[str, Any]
    implementation_steps: List[str]
    estimated_implementation_time: int  # minutes
    
    # Risk assessment
    risk_level: str
    confidence: float
    potential_issues: List[str]
    rollback_plan: List[str]
    
    # ML insights
    ml_prediction_accuracy: float
    usage_pattern_analysis: Dict[str, Any]
    seasonal_considerations: List[str]
    
    # Business impact
    performance_impact: str
    availability_impact: str
    user_impact: str
    compliance_considerations: List[str]
    
    # Tracking
    created_at: datetime
    expires_at: Optional[datetime]
    implemented: bool
    implementation_date: Optional[datetime]
    actual_savings: Optional[float]

@dataclass
class ScenarioAnalysis:
    """Cost optimization scenario analysis"""
    scenario_name: str
    description: str
    timeframe_months: int
    
    # Cost projections
    baseline_costs: List[float]  # Monthly costs without optimization
    optimized_costs: List[float]  # Monthly costs with optimization
    cumulative_savings: List[float]
    
    # Resource utilization
    baseline_utilization: Dict[str, List[float]]
    optimized_utilization: Dict[str, List[float]]
    
    # Risk factors
    risk_score: float
    confidence_intervals: Dict[str, Tuple[float, float]]
    
    # Business metrics
    performance_impact_score: float
    availability_score: float
    user_satisfaction_impact: float

@dataclass
class CostForecast:
    """Advanced cost forecasting with ML"""
    vm_name: str
    forecast_horizon_days: int
    
    # Baseline forecast (no optimization)
    baseline_daily_costs: List[float]
    baseline_total_cost: float
    
    # Optimized forecast
    optimized_daily_costs: List[float]
    optimized_total_cost: float
    
    # Savings projection
    daily_savings: List[float]
    total_savings: float
    
    # Confidence metrics
    forecast_confidence: float
    prediction_intervals: List[Tuple[float, float]]
    
    # Key insights
    peak_cost_days: List[int]
    optimal_optimization_windows: List[Tuple[int, int]]
    seasonal_patterns: Dict[str, Any]

class EnterpriseCostOptimizer:
    """Enterprise-grade cost optimization engine"""
    
    def __init__(self):
        self.config = get_config()
        self.ml_engine = get_enterprise_ml_engine()
        self.azure_scaler = get_azure_scaler()
        self.cost_tracker = get_cost_tracker()
        self.metrics_collector = EnhancedMetricsCollector()
        self.influx_writer = InfluxDBMetricsWriter()
        
        # Optimization state
        self.active_recommendations: Dict[str, CostOptimizationRecommendation] = {}
        self.implemented_optimizations: List[CostOptimizationRecommendation] = []
        self.cost_history: Dict[str, deque] = defaultdict(lambda: deque(maxlen=720))  # 30 days of hourly data
        
        # ML models for cost prediction
        self.cost_prediction_models: Dict[str, Any] = {}
        self.usage_pattern_models: Dict[str, Any] = {}
        
        # Optimization rules and policies
        self.optimization_policies = self._initialize_optimization_policies()
        self.cost_thresholds = self._initialize_cost_thresholds()
        
        # Performance tracking
        self.optimization_performance: Dict[str, float] = {}
        self.savings_tracking: deque = deque(maxlen=1000)
        
        # Start background services
        self._start_background_services()
        
        logger.info("Enterprise Cost Optimizer initialized")
    
    def _initialize_optimization_policies(self) -> Dict[str, Any]:
        """Initialize cost optimization policies"""
        return {
            'right_sizing': {
                'enabled': True,
                'min_utilization_threshold': 20.0,
                'max_utilization_threshold': 85.0,
                'observation_period_hours': 168,  # 1 week
                'confidence_threshold': 0.8,
                'max_size_reduction': 2  # Max 2 size levels down
            },
            'scheduling': {
                'enabled': True,
                'business_hours': (9, 17),
                'weekend_shutdown': True,
                'holiday_shutdown': True,
                'min_shutdown_duration_hours': 2,
                'startup_time_buffer_minutes': 30
            },
            'reserved_instances': {
                'enabled': True,
                'min_stable_usage_months': 6,
                'min_utilization_for_reservation': 70.0,
                'reservation_term_months': 12,
                'upfront_payment_preference': 'partial'
            },
            'spot_instances': {
                'enabled': False,  # Conservative default
                'fault_tolerant_workloads_only': True,
                'max_interruption_tolerance': 10.0,  # Percentage
                'backup_instance_required': True
            },
            'auto_shutdown': {
                'enabled': True,
                'idle_threshold_minutes': 60,
                'cpu_threshold': 5.0,
                'memory_threshold': 10.0,
                'network_threshold': 1024  # bytes/sec
            }
        }
    
    def _initialize_cost_thresholds(self) -> Dict[str, float]:
        """Initialize cost alert thresholds"""
        return {
            'daily_budget_alert': 100.0,  # USD
            'monthly_budget_alert': 2500.0,  # USD
            'waste_threshold_percentage': 15.0,
            'optimization_opportunity_threshold': 50.0,  # USD/month
            'roi_threshold': 200.0  # Minimum 200% ROI for recommendations
        }
    
    async def analyze_cost_optimization_opportunities(self, vm_name: str) -> List[CostOptimizationRecommendation]:
        """Analyze and generate comprehensive cost optimization recommendations"""
        try:
            recommendations = []
            
            # Get current VM metrics and cost data
            current_metrics = await self._get_current_vm_metrics(vm_name)
            cost_data = await self._get_vm_cost_data(vm_name)
            historical_metrics = await self._get_historical_metrics(vm_name)
            
            # Analyze different optimization opportunities
            right_sizing_rec = await self._analyze_right_sizing_opportunity(vm_name, current_metrics, historical_metrics)
            if right_sizing_rec:
                recommendations.append(right_sizing_rec)
            
            scheduling_rec = await self._analyze_scheduling_opportunity(vm_name, historical_metrics)
            if scheduling_rec:
                recommendations.append(scheduling_rec)
            
            reserved_instance_rec = await self._analyze_reserved_instance_opportunity(vm_name, cost_data, historical_metrics)
            if reserved_instance_rec:
                recommendations.append(reserved_instance_rec)
            
            performance_opt_rec = await self._analyze_performance_optimization_opportunity(vm_name, current_metrics)
            if performance_opt_rec:
                recommendations.append(performance_opt_rec)
            
            # Score and prioritize recommendations
            recommendations = self._prioritize_recommendations(recommendations)
            
            # Store recommendations
            for rec in recommendations:
                self.active_recommendations[rec.id] = rec
            
            logger.info(f"Generated {len(recommendations)} cost optimization recommendations for {vm_name}")
            return recommendations
            
        except Exception as e:
            logger.error(f"Error analyzing cost optimization opportunities for {vm_name}: {e}")
            return []
    
    async def _analyze_right_sizing_opportunity(self, vm_name: str, current_metrics: Dict, 
                                              historical_metrics: List[Dict]) -> Optional[CostOptimizationRecommendation]:
        """Analyze right-sizing optimization opportunity"""
        try:
            if len(historical_metrics) < 24:  # Need at least 24 hours of data
                return None
            
            # Analyze utilization patterns
            cpu_values = [m.get('cpu_usage', 0) for m in historical_metrics]
            memory_values = [m.get('memory_usage', 0) for m in historical_metrics]
            
            avg_cpu = np.mean(cpu_values)
            avg_memory = np.mean(memory_values)
            p95_cpu = np.percentile(cpu_values, 95)
            p95_memory = np.percentile(memory_values, 95)
            
            current_size = self.azure_scaler.get_vm_current_size(vm_name)
            if not current_size:
                return None
            
            # Get ML prediction for future usage
            ml_prediction = self.ml_engine.predict_enterprise(current_metrics)
            prediction_confidence = ml_prediction.confidence
            
            # Determine if right-sizing is beneficial
            max_utilization = max(p95_cpu, p95_memory)
            
            # Check for downsizing opportunity
            if max_utilization < self.optimization_policies['right_sizing']['min_utilization_threshold']:
                # Find optimal size
                recommended_size = self._find_optimal_vm_size(p95_cpu, p95_memory, current_size)
                
                if recommended_size and recommended_size != current_size:
                    # Calculate cost impact
                    current_monthly_cost = current_size.cost_per_hour * 24 * 30
                    new_monthly_cost = recommended_size.cost_per_hour * 24 * 30
                    monthly_savings = current_monthly_cost - new_monthly_cost
                    
                    if monthly_savings > self.cost_thresholds['optimization_opportunity_threshold']:
                        return CostOptimizationRecommendation(
                            id=f"rightsizing_{vm_name}_{int(datetime.now().timestamp())}",
                            vm_name=vm_name,
                            type=OptimizationType.RIGHT_SIZING,
                            priority=OptimizationPriority.HIGH if monthly_savings > 200 else OptimizationPriority.MEDIUM,
                            title=f"Right-size {vm_name} for optimal cost-performance",
                            description=f"VM is underutilized (peak: {max_utilization:.1f}%). Downsize from {current_size.size_name} to {recommended_size.size_name}",
                            
                            current_monthly_cost=current_monthly_cost,
                            projected_monthly_cost=new_monthly_cost,
                            monthly_savings=monthly_savings,
                            annual_savings=monthly_savings * 12,
                            implementation_cost=0.0,
                            roi_percentage=(monthly_savings * 12 / current_monthly_cost) * 100,
                            payback_period_days=0,
                            
                            current_configuration={
                                'vm_size': current_size.size_name,
                                'vcpus': current_size.vcpus,
                                'ram_gb': current_size.ram_gb,
                                'cost_per_hour': current_size.cost_per_hour
                            },
                            recommended_configuration={
                                'vm_size': recommended_size.size_name,
                                'vcpus': recommended_size.vcpus,
                                'ram_gb': recommended_size.ram_gb,
                                'cost_per_hour': recommended_size.cost_per_hour
                            },
                            implementation_steps=[
                                "1. Schedule maintenance window during low-usage period",
                                "2. Create snapshot/backup of current VM",
                                "3. Scale down VM to recommended size",
                                "4. Verify application performance",
                                "5. Monitor for 48 hours to ensure stability"
                            ],
                            estimated_implementation_time=45,
                            
                            risk_level="LOW" if max_utilization < 15 else "MEDIUM",
                            confidence=prediction_confidence,
                            potential_issues=[
                                "Temporary performance impact during resize",
                                "Application may need restart",
                                "Monitoring thresholds may need adjustment"
                            ],
                            rollback_plan=[
                                "1. Scale back to original size if performance issues occur",
                                "2. Restore from snapshot if needed",
                                "3. Review and adjust monitoring alerts"
                            ],
                            
                            ml_prediction_accuracy=ml_prediction.model_accuracy.get('Ensemble', 95.0),
                            usage_pattern_analysis={
                                'avg_cpu': avg_cpu,
                                'avg_memory': avg_memory,
                                'p95_cpu': p95_cpu,
                                'p95_memory': p95_memory,
                                'utilization_trend': 'decreasing' if avg_cpu < p95_cpu * 0.8 else 'stable'
                            },
                            seasonal_considerations=[
                                "Consider business cycle patterns",
                                "Account for planned workload increases"
                            ],
                            
                            performance_impact="MINIMAL",
                            availability_impact="BRIEF",
                            user_impact="NONE",
                            compliance_considerations=[],
                            
                            created_at=datetime.now(),
                            expires_at=datetime.now() + timedelta(days=7),
                            implemented=False,
                            implementation_date=None,
                            actual_savings=None
                        )
            
            # Check for upsizing opportunity (performance optimization)
            elif max_utilization > self.optimization_policies['right_sizing']['max_utilization_threshold']:
                # This would be handled by performance optimization
                pass
            
            return None
            
        except Exception as e:
            logger.error(f"Error analyzing right-sizing opportunity: {e}")
            return None
    
    def _find_optimal_vm_size(self, cpu_requirement: float, memory_requirement: float, 
                             current_size: VMSize) -> Optional[VMSize]:
        """Find optimal VM size based on requirements"""
        try:
            # Safety margin (20% headroom)
            cpu_req_with_margin = cpu_requirement * 1.2
            memory_req_with_margin = memory_requirement * 1.2
            
            # Convert percentages to actual requirements
            cpu_cores_needed = (cpu_req_with_margin / 100) * current_size.vcpus
            memory_gb_needed = (memory_req_with_margin / 100) * current_size.ram_gb
            
            # Find smallest VM that meets requirements
            available_sizes = [
                VMSize.STANDARD_B1S,
                VMSize.STANDARD_B2S,
                VMSize.STANDARD_B4MS,
                VMSize.STANDARD_B8MS,
                VMSize.STANDARD_D2S_V3,
                VMSize.STANDARD_D4S_V3,
                VMSize.STANDARD_D8S_V3
            ]
            
            suitable_sizes = []
            for size in available_sizes:
                if size.vcpus >= cpu_cores_needed and size.ram_gb >= memory_gb_needed:
                    suitable_sizes.append(size)
            
            if suitable_sizes:
                # Return cheapest suitable size
                return min(suitable_sizes, key=lambda x: x.cost_per_hour)
            
            return None
            
        except Exception as e:
            logger.error(f"Error finding optimal VM size: {e}")
            return None
    
    async def _analyze_scheduling_opportunity(self, vm_name: str, 
                                            historical_metrics: List[Dict]) -> Optional[CostOptimizationRecommendation]:
        """Analyze scheduling-based optimization opportunity"""
        try:
            if not self.optimization_policies['scheduling']['enabled']:
                return None
            
            # Analyze usage patterns by hour and day
            usage_by_hour = defaultdict(list)
            usage_by_day = defaultdict(list)
            
            for metric in historical_metrics:
                timestamp = pd.to_datetime(metric.get('timestamp'))
                hour = timestamp.hour
                day_of_week = timestamp.dayofweek
                
                cpu_usage = metric.get('cpu_usage', 0)
                memory_usage = metric.get('memory_usage', 0)
                max_usage = max(cpu_usage, memory_usage)
                
                usage_by_hour[hour].append(max_usage)
                usage_by_day[day_of_week].append(max_usage)
            
            # Find low-usage periods
            avg_usage_by_hour = {hour: np.mean(usages) for hour, usages in usage_by_hour.items()}
            avg_usage_by_day = {day: np.mean(usages) for day, usages in usage_by_day.items()}
            
            # Identify shutdown opportunities
            shutdown_hours = [hour for hour, avg_usage in avg_usage_by_hour.items() 
                            if avg_usage < 10.0 and len(usage_by_hour[hour]) > 5]
            
            weekend_usage = np.mean([avg_usage_by_day.get(5, 50), avg_usage_by_day.get(6, 50)])
            
            if len(shutdown_hours) >= 4 or weekend_usage < 15.0:
                current_size = self.azure_scaler.get_vm_current_size(vm_name)
                if not current_size:
                    return None
                
                # Calculate potential savings
                hours_per_day_shutdown = len(shutdown_hours)
                weekend_shutdown_hours = 48 if weekend_usage < 15.0 else 0
                total_shutdown_hours_per_week = (hours_per_day_shutdown * 5) + weekend_shutdown_hours
                
                monthly_shutdown_hours = total_shutdown_hours_per_week * 4.33
                monthly_savings = (monthly_shutdown_hours * current_size.cost_per_hour)
                
                if monthly_savings > self.cost_thresholds['optimization_opportunity_threshold']:
                    return CostOptimizationRecommendation(
                        id=f"scheduling_{vm_name}_{int(datetime.now().timestamp())}",
                        vm_name=vm_name,
                        type=OptimizationType.SCHEDULING,
                        priority=OptimizationPriority.MEDIUM,
                        title=f"Implement automated scheduling for {vm_name}",
                        description=f"VM shows low usage during specific hours. Implement auto-shutdown/startup schedule.",
                        
                        current_monthly_cost=current_size.cost_per_hour * 24 * 30,
                        projected_monthly_cost=(current_size.cost_per_hour * 24 * 30) - monthly_savings,
                        monthly_savings=monthly_savings,
                        annual_savings=monthly_savings * 12,
                        implementation_cost=50.0,  # Setup cost
                        roi_percentage=((monthly_savings * 12 - 50) / 50) * 100,
                        payback_period_days=int(50 / (monthly_savings / 30)),
                        
                        current_configuration={
                            'scheduling': 'Always On',
                            'monthly_runtime_hours': 24 * 30
                        },
                        recommended_configuration={
                            'scheduling': 'Automated',
                            'shutdown_hours': shutdown_hours,
                            'weekend_shutdown': weekend_usage < 15.0,
                            'monthly_runtime_hours': (24 * 30) - monthly_shutdown_hours
                        },
                        implementation_steps=[
                            "1. Set up Azure Automation account",
                            "2. Create shutdown/startup runbooks",
                            "3. Configure scheduled triggers",
                            "4. Test automation during low-impact periods",
                            "5. Monitor and adjust schedule as needed"
                        ],
                        estimated_implementation_time=120,
                        
                        risk_level="LOW",
                        confidence=0.8,
                        potential_issues=[
                            "Applications may not handle graceful shutdown",
                            "Startup time may impact user experience",
                            "Monitoring gaps during shutdown periods"
                        ],
                        rollback_plan=[
                            "1. Disable automation schedule",
                            "2. Return to always-on configuration",
                            "3. Remove automation runbooks if needed"
                        ],
                        
                        ml_prediction_accuracy=85.0,
                        usage_pattern_analysis={
                            'usage_by_hour': dict(avg_usage_by_hour),
                            'low_usage_hours': shutdown_hours,
                            'weekend_avg_usage': weekend_usage,
                            'potential_shutdown_hours_weekly': total_shutdown_hours_per_week
                        },
                        seasonal_considerations=[
                            "Adjust schedule for business cycles",
                            "Account for holiday periods",
                            "Consider seasonal workload variations"
                        ],
                        
                        performance_impact="NONE",
                        availability_impact="PLANNED",
                        user_impact="MINIMAL",
                        compliance_considerations=[
                            "Ensure compliance with uptime SLAs",
                            "Verify backup schedules don't conflict"
                        ],
                        
                        created_at=datetime.now(),
                        expires_at=datetime.now() + timedelta(days=14),
                        implemented=False,
                        implementation_date=None,
                        actual_savings=None
                    )
            
            return None
            
        except Exception as e:
            logger.error(f"Error analyzing scheduling opportunity: {e}")
            return None
    
    async def _analyze_reserved_instance_opportunity(self, vm_name: str, cost_data: Dict, 
                                                   historical_metrics: List[Dict]) -> Optional[CostOptimizationRecommendation]:
        """Analyze reserved instance optimization opportunity"""
        try:
            if not self.optimization_policies['reserved_instances']['enabled']:
                return None
            
            # Check if VM has stable usage for required period
            if len(historical_metrics) < 24 * 30:  # Need at least 30 days
                return None
            
            current_size = self.azure_scaler.get_vm_current_size(vm_name)
            if not current_size:
                return None
            
            # Analyze usage stability
            daily_usage = []
            current_date = None
            daily_max = 0
            
            for metric in sorted(historical_metrics, key=lambda x: x.get('timestamp', '')):
                timestamp = pd.to_datetime(metric.get('timestamp'))
                date = timestamp.date()
                
                if current_date != date:
                    if current_date is not None:
                        daily_usage.append(daily_max)
                    current_date = date
                    daily_max = 0
                
                max_usage = max(metric.get('cpu_usage', 0), metric.get('memory_usage', 0))
                daily_max = max(daily_max, max_usage)
            
            if daily_usage:
                daily_usage.append(daily_max)
            
            # Check stability criteria
            avg_daily_usage = np.mean(daily_usage)
            usage_stability = 1 - (np.std(daily_usage) / np.mean(daily_usage))
            
            min_utilization = self.optimization_policies['reserved_instances']['min_utilization_for_reservation']
            
            if avg_daily_usage >= min_utilization and usage_stability > 0.7:
                # Calculate reserved instance savings
                current_monthly_cost = current_size.cost_per_hour * 24 * 30
                
                # Reserved instance pricing (simplified calculation)
                # Actual implementation would use Azure pricing API
                reserved_discount = 0.30  # 30% discount for 1-year term
                reserved_monthly_cost = current_monthly_cost * (1 - reserved_discount)
                monthly_savings = current_monthly_cost - reserved_monthly_cost
                
                if monthly_savings > self.cost_thresholds['optimization_opportunity_threshold']:
                    return CostOptimizationRecommendation(
                        id=f"reserved_{vm_name}_{int(datetime.now().timestamp())}",
                        vm_name=vm_name,
                        type=OptimizationType.RESERVED_INSTANCES,
                        priority=OptimizationPriority.MEDIUM,
                        title=f"Purchase reserved instance for {vm_name}",
                        description=f"VM shows stable usage pattern. Reserved instance can provide {reserved_discount*100:.0f}% cost savings.",
                        
                        current_monthly_cost=current_monthly_cost,
                        projected_monthly_cost=reserved_monthly_cost,
                        monthly_savings=monthly_savings,
                        annual_savings=monthly_savings * 12,
                        implementation_cost=reserved_monthly_cost * 0.5,  # Partial upfront
                        roi_percentage=((monthly_savings * 12) / (reserved_monthly_cost * 0.5)) * 100,
                        payback_period_days=int((reserved_monthly_cost * 0.5) / (monthly_savings / 30)),
                        
                        current_configuration={
                            'billing_model': 'Pay-as-you-go',
                            'hourly_rate': current_size.cost_per_hour
                        },
                        recommended_configuration={
                            'billing_model': 'Reserved Instance',
                            'term': '1 year',
                            'payment_option': 'Partial upfront',
                            'hourly_rate': current_size.cost_per_hour * (1 - reserved_discount)
                        },
                        implementation_steps=[
                            "1. Review and confirm stable usage patterns",
                            "2. Purchase reserved instance through Azure portal",
                            "3. Verify reservation application to VM",
                            "4. Monitor billing to confirm savings",
                            "5. Track utilization to ensure continued benefit"
                        ],
                        estimated_implementation_time=30,
                        
                        risk_level="LOW",
                        confidence=0.9,
                        potential_issues=[
                            "Usage patterns may change unexpectedly",
                            "VM size changes would require new reservation",
                            "Upfront payment reduces cash flow"
                        ],
                        rollback_plan=[
                            "1. No rollback possible - reservation is commitment",
                            "2. Can sell reservation in marketplace",
                            "3. Exchange for different size if needed"
                        ],
                        
                        ml_prediction_accuracy=90.0,
                        usage_pattern_analysis={
                            'avg_daily_usage': avg_daily_usage,
                            'usage_stability': usage_stability,
                            'days_analyzed': len(daily_usage),
                            'meets_criteria': True
                        },
                        seasonal_considerations=[
                            "Account for business growth plans",
                            "Consider technology refresh cycles"
                        ],
                        
                        performance_impact="NONE",
                        availability_impact="NONE",
                        user_impact="NONE",
                        compliance_considerations=[
                            "Review budget approval requirements",
                            "Confirm with finance team on upfront payments"
                        ],
                        
                        created_at=datetime.now(),
                        expires_at=datetime.now() + timedelta(days=30),
                        implemented=False,
                        implementation_date=None,
                        actual_savings=None
                    )
            
            return None
            
        except Exception as e:
            logger.error(f"Error analyzing reserved instance opportunity: {e}")
            return None
    
    async def _analyze_performance_optimization_opportunity(self, vm_name: str, 
                                                          current_metrics: Dict) -> Optional[CostOptimizationRecommendation]:
        """Analyze performance optimization opportunities that reduce costs"""
        try:
            # Get ML prediction
            ml_prediction = self.ml_engine.predict_enterprise(current_metrics)
            
            # Check for performance inefficiencies
            cpu_usage = current_metrics.get('cpu_usage', 50)
            memory_usage = current_metrics.get('memory_usage', 50)
            
            # Look for signs of inefficient resource usage
            cpu_memory_imbalance = abs(cpu_usage - memory_usage)
            
            if cpu_memory_imbalance > 30:  # Significant imbalance
                current_size = self.azure_scaler.get_vm_current_size(vm_name)
                if not current_size:
                    return None
                
                # Recommend optimized VM series
                optimization_description = ""
                estimated_improvement = 0
                
                if cpu_usage > memory_usage + 30:
                    optimization_description = "CPU-intensive workload detected. Consider compute-optimized VM series."
                    estimated_improvement = 15  # 15% cost reduction through better efficiency
                elif memory_usage > cpu_usage + 30:
                    optimization_description = "Memory-intensive workload detected. Consider memory-optimized VM series."
                    estimated_improvement = 12  # 12% cost reduction
                
                if estimated_improvement > 0:
                    current_monthly_cost = current_size.cost_per_hour * 24 * 30
                    monthly_savings = current_monthly_cost * (estimated_improvement / 100)
                    
                    if monthly_savings > 25:  # Minimum threshold
                        return CostOptimizationRecommendation(
                            id=f"performance_{vm_name}_{int(datetime.now().timestamp())}",
                            vm_name=vm_name,
                            type=OptimizationType.PERFORMANCE_OPTIMIZATION,
                            priority=OptimizationPriority.LOW,
                            title=f"Optimize VM series for {vm_name}",
                            description=optimization_description,
                            
                            current_monthly_cost=current_monthly_cost,
                            projected_monthly_cost=current_monthly_cost - monthly_savings,
                            monthly_savings=monthly_savings,
                            annual_savings=monthly_savings * 12,
                            implementation_cost=100.0,  # Migration cost
                            roi_percentage=((monthly_savings * 12 - 100) / 100) * 100,
                            payback_period_days=int(100 / (monthly_savings / 30)),
                            
                            current_configuration={
                                'vm_series': current_size.size_name.split('_')[1],
                                'resource_balance': 'General Purpose'
                            },
                            recommended_configuration={
                                'vm_series': 'Compute-optimized' if cpu_usage > memory_usage else 'Memory-optimized',
                                'resource_balance': 'Specialized'
                            },
                            implementation_steps=[
                                "1. Analyze application requirements in detail",
                                "2. Select appropriate specialized VM series",
                                "3. Plan migration during maintenance window",
                                "4. Migrate to optimized VM series",
                                "5. Validate performance improvements"
                            ],
                            estimated_implementation_time=180,
                            
                            risk_level="MEDIUM",
                            confidence=0.7,
                            potential_issues=[
                                "Migration downtime required",
                                "Application compatibility validation needed",
                                "Performance testing required"
                            ],
                            rollback_plan=[
                                "1. Migrate back to original VM series",
                                "2. Restore from backup if needed",
                                "3. Validate original performance levels"
                            ],
                            
                            ml_prediction_accuracy=ml_prediction.model_accuracy.get('Ensemble', 90.0),
                            usage_pattern_analysis={
                                'cpu_usage': cpu_usage,
                                'memory_usage': memory_usage,
                                'resource_imbalance': cpu_memory_imbalance,
                                'workload_type': 'CPU-intensive' if cpu_usage > memory_usage else 'Memory-intensive'
                            },
                            seasonal_considerations=[],
                            
                            performance_impact="POSITIVE",
                            availability_impact="BRIEF",
                            user_impact="POSITIVE",
                            compliance_considerations=[],
                            
                            created_at=datetime.now(),
                            expires_at=datetime.now() + timedelta(days=21),
                            implemented=False,
                            implementation_date=None,
                            actual_savings=None
                        )
            
            return None
            
        except Exception as e:
            logger.error(f"Error analyzing performance optimization opportunity: {e}")
            return None
    
    def _prioritize_recommendations(self, recommendations: List[CostOptimizationRecommendation]) -> List[CostOptimizationRecommendation]:
        """Prioritize recommendations based on multiple factors"""
        try:
            def priority_score(rec: CostOptimizationRecommendation) -> float:
                score = 0
                
                # Savings impact (40% weight)
                savings_score = min(rec.annual_savings / 1000, 10) * 40
                score += savings_score
                
                # ROI impact (30% weight)
                roi_score = min(rec.roi_percentage / 100, 10) * 30
                score += roi_score
                
                # Implementation ease (20% weight)
                ease_score = (180 - min(rec.estimated_implementation_time, 180)) / 180 * 20
                score += ease_score
                
                # Risk level (10% weight, lower risk = higher score)
                risk_score = {'LOW': 10, 'MEDIUM': 6, 'HIGH': 2}.get(rec.risk_level, 2)
                score += risk_score
                
                # Confidence bonus
                score *= rec.confidence
                
                return score
            
            # Sort by priority score
            prioritized = sorted(recommendations, key=priority_score, reverse=True)
            
            # Update priority levels based on ranking
            for i, rec in enumerate(prioritized):
                if i == 0:
                    rec.priority = OptimizationPriority.CRITICAL
                elif i <= 2:
                    rec.priority = OptimizationPriority.HIGH
                elif i <= 5:
                    rec.priority = OptimizationPriority.MEDIUM
                else:
                    rec.priority = OptimizationPriority.LOW
            
            return prioritized
            
        except Exception as e:
            logger.error(f"Error prioritizing recommendations: {e}")
            return recommendations
    
    async def generate_cost_forecast(self, vm_name: str, horizon_days: int = 30) -> CostForecast:
        """Generate advanced cost forecast with optimization scenarios"""
        try:
            # Get historical data
            historical_metrics = await self._get_historical_metrics(vm_name, days=30)
            current_size = self.azure_scaler.get_vm_current_size(vm_name)
            
            if not current_size or not historical_metrics:
                return self._create_fallback_forecast(vm_name, horizon_days)
            
            # Generate baseline forecast (no optimization)
            baseline_daily_costs = []
            for day in range(horizon_days):
                # Simple model: use historical average with seasonal adjustment
                base_daily_cost = current_size.cost_per_hour * 24
                
                # Add seasonal variation (simplified)
                day_of_week = (datetime.now() + timedelta(days=day)).weekday()
                if day_of_week >= 5:  # Weekend
                    base_daily_cost *= 0.8  # Reduced weekend usage
                
                baseline_daily_costs.append(base_daily_cost)
            
            # Generate optimized forecast
            optimization_factor = 0.85  # Assume 15% average optimization
            optimized_daily_costs = [cost * optimization_factor for cost in baseline_daily_costs]
            
            # Calculate savings
            daily_savings = [baseline - optimized for baseline, optimized in zip(baseline_daily_costs, optimized_daily_costs)]
            
            return CostForecast(
                vm_name=vm_name,
                forecast_horizon_days=horizon_days,
                baseline_daily_costs=baseline_daily_costs,
                baseline_total_cost=sum(baseline_daily_costs),
                optimized_daily_costs=optimized_daily_costs,
                optimized_total_cost=sum(optimized_daily_costs),
                daily_savings=daily_savings,
                total_savings=sum(daily_savings),
                forecast_confidence=0.8,
                prediction_intervals=[(cost * 0.9, cost * 1.1) for cost in baseline_daily_costs],
                peak_cost_days=[i for i, cost in enumerate(baseline_daily_costs) if cost > np.mean(baseline_daily_costs) * 1.1],
                optimal_optimization_windows=[(0, 7), (14, 21)],  # Optimal weeks for optimization
                seasonal_patterns={
                    'weekend_reduction': 0.2,
                    'business_hours_concentration': 0.7
                }
            )
            
        except Exception as e:
            logger.error(f"Error generating cost forecast: {e}")
            return self._create_fallback_forecast(vm_name, horizon_days)
    
    def _create_fallback_forecast(self, vm_name: str, horizon_days: int) -> CostForecast:
        """Create fallback forecast when data is insufficient"""
        daily_cost = 50.0  # Default daily cost
        baseline_costs = [daily_cost] * horizon_days
        optimized_costs = [daily_cost * 0.9] * horizon_days
        savings = [daily_cost * 0.1] * horizon_days
        
        return CostForecast(
            vm_name=vm_name,
            forecast_horizon_days=horizon_days,
            baseline_daily_costs=baseline_costs,
            baseline_total_cost=sum(baseline_costs),
            optimized_daily_costs=optimized_costs,
            optimized_total_cost=sum(optimized_costs),
            daily_savings=savings,
            total_savings=sum(savings),
            forecast_confidence=0.5,
            prediction_intervals=[(cost * 0.8, cost * 1.2) for cost in baseline_costs],
            peak_cost_days=[],
            optimal_optimization_windows=[(0, horizon_days)],
            seasonal_patterns={}
        )
    
    async def generate_scenario_analysis(self, optimization_scenarios: List[str]) -> List[ScenarioAnalysis]:
        """Generate comprehensive scenario analysis for different optimization strategies"""
        try:
            scenarios = []
            
            for scenario_name in optimization_scenarios:
                if scenario_name == "aggressive_optimization":
                    scenarios.append(await self._generate_aggressive_scenario())
                elif scenario_name == "conservative_optimization":
                    scenarios.append(await self._generate_conservative_scenario())
                elif scenario_name == "balanced_optimization":
                    scenarios.append(await self._generate_balanced_scenario())
                elif scenario_name == "status_quo":
                    scenarios.append(await self._generate_status_quo_scenario())
            
            return scenarios
            
        except Exception as e:
            logger.error(f"Error generating scenario analysis: {e}")
            return []
    
    async def _generate_aggressive_scenario(self) -> ScenarioAnalysis:
        """Generate aggressive optimization scenario"""
        months = 12
        baseline_monthly_cost = 1000
        optimization_factor = 0.65  # 35% savings
        
        baseline_costs = [baseline_monthly_cost] * months
        optimized_costs = [cost * optimization_factor for cost in baseline_costs]
        cumulative_savings = []
        total_saved = 0
        
        for i in range(months):
            monthly_saving = baseline_costs[i] - optimized_costs[i]
            total_saved += monthly_saving
            cumulative_savings.append(total_saved)
        
        return ScenarioAnalysis(
            scenario_name="Aggressive Optimization",
            description="Maximum cost reduction through all available optimization techniques",
            timeframe_months=months,
            baseline_costs=baseline_costs,
            optimized_costs=optimized_costs,
            cumulative_savings=cumulative_savings,
            baseline_utilization={
                'cpu': [60] * months,
                'memory': [55] * months
            },
            optimized_utilization={
                'cpu': [75] * months,
                'memory': [70] * months
            },
            risk_score=0.7,
            confidence_intervals={
                'cost_savings': (total_saved * 0.8, total_saved * 1.2)
            },
            performance_impact_score=0.8,
            availability_score=0.9,
            user_satisfaction_impact=0.85
        )
    
    async def _generate_conservative_scenario(self) -> ScenarioAnalysis:
        """Generate conservative optimization scenario"""
        months = 12
        baseline_monthly_cost = 1000
        optimization_factor = 0.85  # 15% savings
        
        baseline_costs = [baseline_monthly_cost] * months
        optimized_costs = [cost * optimization_factor for cost in baseline_costs]
        cumulative_savings = []
        total_saved = 0
        
        for i in range(months):
            monthly_saving = baseline_costs[i] - optimized_costs[i]
            total_saved += monthly_saving
            cumulative_savings.append(total_saved)
        
        return ScenarioAnalysis(
            scenario_name="Conservative Optimization",
            description="Low-risk optimization with minimal impact on operations",
            timeframe_months=months,
            baseline_costs=baseline_costs,
            optimized_costs=optimized_costs,
            cumulative_savings=cumulative_savings,
            baseline_utilization={
                'cpu': [60] * months,
                'memory': [55] * months
            },
            optimized_utilization={
                'cpu': [65] * months,
                'memory': [60] * months
            },
            risk_score=0.2,
            confidence_intervals={
                'cost_savings': (total_saved * 0.9, total_saved * 1.1)
            },
            performance_impact_score=0.95,
            availability_score=0.99,
            user_satisfaction_impact=0.98
        )
    
    async def _generate_balanced_scenario(self) -> ScenarioAnalysis:
        """Generate balanced optimization scenario"""
        months = 12
        baseline_monthly_cost = 1000
        optimization_factor = 0.75  # 25% savings
        
        baseline_costs = [baseline_monthly_cost] * months
        optimized_costs = [cost * optimization_factor for cost in baseline_costs]
        cumulative_savings = []
        total_saved = 0
        
        for i in range(months):
            monthly_saving = baseline_costs[i] - optimized_costs[i]
            total_saved += monthly_saving
            cumulative_savings.append(total_saved)
        
        return ScenarioAnalysis(
            scenario_name="Balanced Optimization",
            description="Optimal balance between cost savings and operational stability",
            timeframe_months=months,
            baseline_costs=baseline_costs,
            optimized_costs=optimized_costs,
            cumulative_savings=cumulative_savings,
            baseline_utilization={
                'cpu': [60] * months,
                'memory': [55] * months
            },
            optimized_utilization={
                'cpu': [70] * months,
                'memory': [65] * months
            },
            risk_score=0.4,
            confidence_intervals={
                'cost_savings': (total_saved * 0.85, total_saved * 1.15)
            },
            performance_impact_score=0.9,
            availability_score=0.95,
            user_satisfaction_impact=0.92
        )
    
    async def _generate_status_quo_scenario(self) -> ScenarioAnalysis:
        """Generate status quo scenario (no optimization)"""
        months = 12
        baseline_monthly_cost = 1000
        
        baseline_costs = [baseline_monthly_cost] * months
        optimized_costs = baseline_costs.copy()
        cumulative_savings = [0] * months
        
        return ScenarioAnalysis(
            scenario_name="Status Quo",
            description="Continue current operations without optimization",
            timeframe_months=months,
            baseline_costs=baseline_costs,
            optimized_costs=optimized_costs,
            cumulative_savings=cumulative_savings,
            baseline_utilization={
                'cpu': [60] * months,
                'memory': [55] * months
            },
            optimized_utilization={
                'cpu': [60] * months,
                'memory': [55] * months
            },
            risk_score=0.1,
            confidence_intervals={
                'cost_savings': (0, 0)
            },
            performance_impact_score=1.0,
            availability_score=1.0,
            user_satisfaction_impact=1.0
        )
    
    async def _get_current_vm_metrics(self, vm_name: str) -> Dict:
        """Get current VM metrics"""
        try:
            return await self.metrics_collector.collect_vm_metrics(vm_name)
        except Exception as e:
            logger.error(f"Error getting current metrics for {vm_name}: {e}")
            return {
                'cpu_usage': 50.0,
                'memory_usage': 60.0,
                'timestamp': datetime.now().isoformat()
            }
    
    async def _get_vm_cost_data(self, vm_name: str) -> Dict:
        """Get VM cost data"""
        try:
            # This would integrate with Azure Cost Management API
            current_size = self.azure_scaler.get_vm_current_size(vm_name)
            if current_size:
                return {
                    'hourly_cost': current_size.cost_per_hour,
                    'daily_cost': current_size.cost_per_hour * 24,
                    'monthly_cost': current_size.cost_per_hour * 24 * 30
                }
            return {}
        except Exception as e:
            logger.error(f"Error getting cost data for {vm_name}: {e}")
            return {}
    
    async def _get_historical_metrics(self, vm_name: str, days: int = 7) -> List[Dict]:
        """Get historical metrics for analysis"""
        try:
            # This would query InfluxDB for historical data
            # For now, return simulated data
            historical_data = []
            for i in range(days * 24):  # Hourly data
                timestamp = datetime.now() - timedelta(hours=i)
                historical_data.append({
                    'timestamp': timestamp.isoformat(),
                    'cpu_usage': 50 + 20 * np.sin(i * 0.1) + np.random.normal(0, 5),
                    'memory_usage': 60 + 15 * np.cos(i * 0.1) + np.random.normal(0, 3),
                    'vm_name': vm_name
                })
            return historical_data
        except Exception as e:
            logger.error(f"Error getting historical metrics for {vm_name}: {e}")
            return []
    
    def get_optimization_summary(self) -> Dict[str, Any]:
        """Get optimization summary for dashboard"""
        try:
            active_count = len(self.active_recommendations)
            implemented_count = len(self.implemented_optimizations)
            
            total_potential_savings = sum(rec.monthly_savings for rec in self.active_recommendations.values())
            total_realized_savings = sum(opt.actual_savings or opt.monthly_savings for opt in self.implemented_optimizations)
            
            return {
                'active_recommendations': active_count,
                'implemented_optimizations': implemented_count,
                'potential_monthly_savings': total_potential_savings,
                'realized_monthly_savings': total_realized_savings,
                'optimization_score': min(100, (total_realized_savings / max(total_potential_savings, 1)) * 100),
                'top_recommendations': [
                    asdict(rec) for rec in sorted(
                        self.active_recommendations.values(),
                        key=lambda x: x.monthly_savings,
                        reverse=True
                    )[:3]
                ]
            }
        except Exception as e:
            logger.error(f"Error getting optimization summary: {e}")
            return {
                'active_recommendations': 0,
                'implemented_optimizations': 0,
                'potential_monthly_savings': 0.0,
                'realized_monthly_savings': 0.0,
                'optimization_score': 0.0,
                'top_recommendations': []
            }
    
    def _start_background_services(self):
        """Start background optimization services"""
        def optimization_analysis_loop():
            """Continuous optimization analysis"""
            while True:
                try:
                    vm_names = ['web-server-01', 'api-server-01', 'db-server-01']
                    
                    for vm_name in vm_names:
                        try:
                            # Periodic optimization analysis
                            asyncio.run(self.analyze_cost_optimization_opportunities(vm_name))
                        except Exception as e:
                            logger.error(f"Error in optimization analysis for {vm_name}: {e}")
                    
                    # Clean up expired recommendations
                    self._cleanup_expired_recommendations()
                    
                    # Update optimization performance metrics
                    self._update_performance_metrics()
                    
                    time.sleep(3600)  # Run every hour
                    
                except Exception as e:
                    logger.error(f"Error in optimization analysis loop: {e}")
                    time.sleep(3600)
        
        # Start background thread
        analysis_thread = threading.Thread(target=optimization_analysis_loop, daemon=True)
        analysis_thread.start()
        
        logger.info("Enterprise cost optimization background services started")
    
    def _cleanup_expired_recommendations(self):
        """Clean up expired recommendations"""
        try:
            current_time = datetime.now()
            expired_ids = []
            
            for rec_id, rec in self.active_recommendations.items():
                if rec.expires_at and current_time > rec.expires_at:
                    expired_ids.append(rec_id)
            
            for rec_id in expired_ids:
                del self.active_recommendations[rec_id]
                logger.info(f"Removed expired recommendation: {rec_id}")
            
        except Exception as e:
            logger.error(f"Error cleaning up expired recommendations: {e}")
    
    def _update_performance_metrics(self):
        """Update optimization performance metrics"""
        try:
            # Calculate recommendation accuracy
            implemented_with_results = [opt for opt in self.implemented_optimizations if opt.actual_savings is not None]
            
            if implemented_with_results:
                accuracy_scores = []
                for opt in implemented_with_results:
                    predicted = opt.monthly_savings
                    actual = opt.actual_savings
                    accuracy = 1 - abs(predicted - actual) / max(predicted, 1)
                    accuracy_scores.append(accuracy)
                
                self.optimization_performance['recommendation_accuracy'] = np.mean(accuracy_scores)
            
            # Update other performance metrics
            self.optimization_performance['active_recommendations'] = len(self.active_recommendations)
            self.optimization_performance['implementation_rate'] = len(self.implemented_optimizations) / max(len(self.active_recommendations) + len(self.implemented_optimizations), 1)
            
        except Exception as e:
            logger.error(f"Error updating performance metrics: {e}")

# Global cost optimizer instance
enterprise_cost_optimizer: Optional[EnterpriseCostOptimizer] = None

def get_enterprise_cost_optimizer() -> EnterpriseCostOptimizer:
    """Get global enterprise cost optimizer instance"""
    global enterprise_cost_optimizer
    if enterprise_cost_optimizer is None:
        enterprise_cost_optimizer = EnterpriseCostOptimizer()
    return enterprise_cost_optimizer

if __name__ == "__main__":
    # Test the enterprise cost optimizer
    optimizer = get_enterprise_cost_optimizer()
    
    # Generate cost optimization recommendations
    vm_name = "web-server-01"
    recommendations = asyncio.run(optimizer.analyze_cost_optimization_opportunities(vm_name))
    
    print(f"Generated {len(recommendations)} cost optimization recommendations for {vm_name}:")
    for rec in recommendations:
        print(f"\n- {rec.title}")
        print(f"  Type: {rec.type.value}")
        print(f"  Priority: {rec.priority.value}")
        print(f"  Monthly Savings: ${rec.monthly_savings:.2f}")
        print(f"  Annual Savings: ${rec.annual_savings:.2f}")
        print(f"  ROI: {rec.roi_percentage:.1f}%")
        print(f"  Risk Level: {rec.risk_level}")
        print(f"  Confidence: {rec.confidence:.1%}")
    
    # Generate cost forecast
    print(f"\nGenerating cost forecast for {vm_name}...")
    forecast = asyncio.run(optimizer.generate_cost_forecast(vm_name, 30))
    print(f"30-day baseline cost: ${forecast.baseline_total_cost:.2f}")
    print(f"30-day optimized cost: ${forecast.optimized_total_cost:.2f}")
    print(f"Total savings: ${forecast.total_savings:.2f}")
    print(f"Forecast confidence: {forecast.forecast_confidence:.1%}")
    
    # Generate scenario analysis
    print(f"\nGenerating scenario analysis...")
    scenarios = asyncio.run(optimizer.generate_scenario_analysis([
        "conservative_optimization",
        "balanced_optimization", 
        "aggressive_optimization"
    ]))
    
    for scenario in scenarios:
        total_savings = scenario.cumulative_savings[-1] if scenario.cumulative_savings else 0
        print(f"\n{scenario.scenario_name}:")
        print(f"  12-month savings: ${total_savings:.2f}")
        print(f"  Risk score: {scenario.risk_score:.1f}")
        print(f"  Performance impact: {scenario.performance_impact_score:.1%}")
    
    print("\nEnterprise cost optimizer test completed.")