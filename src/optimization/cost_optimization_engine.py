#!/usr/bin/env python3
"""
Advanced Cost Optimization Engine
AI-driven cost optimization with predictive analytics and automated savings recommendations
"""

import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, asdict
import asyncio
import json

# ML for optimization
from sklearn.cluster import KMeans
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LinearRegression

from ..config.basic_config import get_config
from ..azure.cost_tracker import get_cost_tracker
from ..ml.advanced_ml_engine import get_advanced_ml_engine

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class CostOptimizationOpportunity:
    """Cost optimization opportunity"""
    opportunity_id: str
    title: str
    description: str
    category: str  # 'rightsizing', 'scheduling', 'reserved_instances', 'spot_instances', 'storage'
    potential_savings: float  # Monthly savings in USD
    confidence: float  # 0.0 to 1.0
    effort_level: str  # 'low', 'medium', 'high'
    implementation_steps: List[str]
    risk_assessment: str  # 'low', 'medium', 'high'
    affected_resources: List[str]
    estimated_implementation_time: int  # hours
    priority_score: float

@dataclass
class CostPrediction:
    """Cost prediction and forecast"""
    period: str  # 'daily', 'weekly', 'monthly'
    predicted_cost: float
    confidence_interval: Tuple[float, float]
    cost_drivers: Dict[str, float]
    trend: str  # 'increasing', 'decreasing', 'stable'
    seasonal_factors: Dict[str, float]
    anomaly_probability: float

@dataclass
class ResourceRightsizingRecommendation:
    """Resource rightsizing recommendation"""
    resource_id: str
    resource_type: str
    current_size: str
    recommended_size: str
    current_cost: float
    projected_cost: float
    monthly_savings: float
    performance_impact: str  # 'none', 'minimal', 'moderate', 'significant'
    utilization_metrics: Dict[str, float]
    confidence: float

@dataclass
class SchedulingOpportunity:
    """Automated scheduling opportunity"""
    resource_id: str
    resource_type: str
    schedule_type: str  # 'shutdown', 'scale_down', 'hibernate'
    schedule_pattern: Dict[str, Any]
    monthly_savings: float
    availability_impact: str
    business_hours_analysis: Dict[str, Any]

class CostOptimizationEngine:
    """Advanced cost optimization engine with AI-driven recommendations"""
    
    def __init__(self):
        self.config = get_config()
        self.cost_tracker = get_cost_tracker()
        self.ml_engine = get_advanced_ml_engine()
        
        # Optimization state
        self.optimization_opportunities = []
        self.implemented_optimizations = []
        self.cost_predictions = {}
        self.rightsizing_recommendations = []
        self.scheduling_opportunities = []
        
        # ML models for cost optimization
        self.cost_predictor = None
        self.utilization_analyzer = KMeans(n_clusters=5, random_state=42)
        self.efficiency_model = RandomForestRegressor(n_estimators=100, random_state=42)
        
        # Azure pricing data
        self.vm_pricing = self._initialize_vm_pricing()
        self.storage_pricing = self._initialize_storage_pricing()
        
        # Optimization parameters
        self.min_savings_threshold = 10.0  # Minimum $10/month savings to recommend
        self.max_performance_impact = 0.15  # Maximum 15% performance impact
        
        logger.info("Cost Optimization Engine initialized")
    
    def _initialize_vm_pricing(self) -> Dict[str, Dict[str, float]]:
        """Initialize Azure VM pricing data"""
        # Simplified Azure VM pricing (UK South region)
        return {
            "Standard_B1s": {"cpu": 1, "memory": 1, "cost_per_hour": 0.0104},
            "Standard_B1ms": {"cpu": 1, "memory": 2, "cost_per_hour": 0.0208},
            "Standard_B2s": {"cpu": 2, "memory": 4, "cost_per_hour": 0.0416},
            "Standard_B2ms": {"cpu": 2, "memory": 8, "cost_per_hour": 0.0832},
            "Standard_B4ms": {"cpu": 4, "memory": 16, "cost_per_hour": 0.1664},
            "Standard_D2s_v3": {"cpu": 2, "memory": 8, "cost_per_hour": 0.0960},
            "Standard_D4s_v3": {"cpu": 4, "memory": 16, "cost_per_hour": 0.1920},
            "Standard_D8s_v3": {"cpu": 8, "memory": 32, "cost_per_hour": 0.3840},
            "Standard_E2s_v3": {"cpu": 2, "memory": 16, "cost_per_hour": 0.1344},
            "Standard_E4s_v3": {"cpu": 4, "memory": 32, "cost_per_hour": 0.2688},
            "Standard_F2s_v2": {"cpu": 2, "memory": 4, "cost_per_hour": 0.0850},
            "Standard_F4s_v2": {"cpu": 4, "memory": 8, "cost_per_hour": 0.1700}
        }
    
    def _initialize_storage_pricing(self) -> Dict[str, float]:
        """Initialize Azure storage pricing"""
        return {
            "standard_hdd": 0.0208,  # per GB/month
            "standard_ssd": 0.0960,  # per GB/month
            "premium_ssd": 0.1350,   # per GB/month
            "ultra_ssd": 0.2500      # per GB/month
        }
    
    async def analyze_cost_optimization_opportunities(self, analysis_period_days: int = 30) -> List[CostOptimizationOpportunity]:
        """Analyze and identify cost optimization opportunities"""
        try:
            logger.info(f"Analyzing cost optimization opportunities for {analysis_period_days} days")
            
            opportunities = []
            
            # Get historical cost and usage data
            cost_data = await self._get_historical_cost_data(analysis_period_days)
            usage_data = await self._get_historical_usage_data(analysis_period_days)
            
            # Analyze different optimization categories
            rightsizing_ops = await self._analyze_rightsizing_opportunities(usage_data, cost_data)
            scheduling_ops = await self._analyze_scheduling_opportunities(usage_data, cost_data)
            reserved_instance_ops = await self._analyze_reserved_instance_opportunities(cost_data)
            storage_ops = await self._analyze_storage_optimization_opportunities(usage_data)
            spot_instance_ops = await self._analyze_spot_instance_opportunities(usage_data, cost_data)
            
            opportunities.extend(rightsizing_ops)
            opportunities.extend(scheduling_ops)
            opportunities.extend(reserved_instance_ops)
            opportunities.extend(storage_ops)
            opportunities.extend(spot_instance_ops)
            
            # Calculate priority scores and sort
            for opportunity in opportunities:
                opportunity.priority_score = self._calculate_priority_score(opportunity)
            
            opportunities.sort(key=lambda x: x.priority_score, reverse=True)
            
            # Filter by minimum savings threshold
            filtered_opportunities = [
                op for op in opportunities 
                if op.potential_savings >= self.min_savings_threshold
            ]
            
            self.optimization_opportunities = filtered_opportunities
            logger.info(f"Identified {len(filtered_opportunities)} cost optimization opportunities")
            
            return filtered_opportunities
            
        except Exception as e:
            logger.error(f"Error analyzing cost optimization opportunities: {e}")
            return []
    
    async def _get_historical_cost_data(self, days: int) -> pd.DataFrame:
        """Get historical cost data"""
        try:
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)
            
            # Get cost data from cost tracker
            cost_df = self.cost_tracker.get_daily_cost_trend(days)
            
            if cost_df.empty:
                # Generate sample data if no real data available
                cost_df = self._generate_sample_cost_data(start_date, end_date)
            
            return cost_df
            
        except Exception as e:
            logger.error(f"Error getting historical cost data: {e}")
            return pd.DataFrame()
    
    async def _get_historical_usage_data(self, days: int) -> pd.DataFrame:
        """Get historical usage data"""
        try:
            # In a real implementation, this would query the metrics collector
            # For now, generate realistic usage data
            
            end_date = datetime.utcnow()
            start_date = end_date - timedelta(days=days)
            
            dates = pd.date_range(start=start_date, end=end_date, freq='H')
            
            usage_data = []
            for date in dates:
                # Simulate realistic usage patterns
                hour = date.hour
                day_of_week = date.weekday()
                
                # Business hours pattern
                if 9 <= hour <= 17 and day_of_week < 5:
                    base_cpu = 70
                    base_memory = 65
                elif 18 <= hour <= 22 or day_of_week >= 5:
                    base_cpu = 45
                    base_memory = 40
                else:
                    base_cpu = 25
                    base_memory = 30
                
                # Add some noise and trends
                cpu_usage = max(0, min(100, base_cpu + np.random.normal(0, 10)))
                memory_usage = max(0, min(100, base_memory + np.random.normal(0, 8)))
                
                usage_data.append({
                    'timestamp': date,
                    'cpu_usage': cpu_usage,
                    'memory_usage': memory_usage,
                    'disk_io': np.random.uniform(500, 2000),  # MB/s
                    'network_io': np.random.uniform(100, 800),  # MB/s
                    'hour': hour,
                    'day_of_week': day_of_week,
                    'is_business_hours': 9 <= hour <= 17 and day_of_week < 5
                })
            
            return pd.DataFrame(usage_data)
            
        except Exception as e:
            logger.error(f"Error getting historical usage data: {e}")
            return pd.DataFrame()
    
    def _generate_sample_cost_data(self, start_date: datetime, end_date: datetime) -> pd.DataFrame:
        """Generate sample cost data for demonstration"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        
        cost_data = []
        base_daily_cost = 2.50  # $2.50 per day baseline
        
        for i, date in enumerate(dates):
            # Add weekly patterns and trends
            weekday_multiplier = 1.3 if date.weekday() < 5 else 0.7
            trend_multiplier = 1 + (i * 0.002)  # Slight upward trend
            random_multiplier = np.random.normal(1.0, 0.15)
            
            daily_cost = base_daily_cost * weekday_multiplier * trend_multiplier * random_multiplier
            daily_cost = max(1.0, daily_cost)  # Minimum cost
            
            cost_data.append({
                'date': date.date(),
                'cost_usd': daily_cost,
                'usage_hours': 24.0,
                'hourly_rate': daily_cost / 24.0
            })
        
        return pd.DataFrame(cost_data)
    
    async def _analyze_rightsizing_opportunities(self, usage_data: pd.DataFrame, 
                                               cost_data: pd.DataFrame) -> List[CostOptimizationOpportunity]:
        """Analyze VM rightsizing opportunities"""
        opportunities = []
        
        try:
            if usage_data.empty:
                return opportunities
            
            # Analyze CPU and memory utilization patterns
            avg_cpu = usage_data['cpu_usage'].mean()
            max_cpu = usage_data['cpu_usage'].quantile(0.95)  # 95th percentile
            avg_memory = usage_data['memory_usage'].mean()
            max_memory = usage_data['memory_usage'].quantile(0.95)
            
            current_vm_size = "Standard_B2s"  # Assume current size
            current_cost = self.vm_pricing[current_vm_size]["cost_per_hour"] * 24 * 30  # Monthly
            
            # Check for underutilization (potential downsize)
            if max_cpu < 60 and max_memory < 60:
                # Recommend smaller VM size
                recommended_sizes = self._find_suitable_vm_sizes(max_cpu, max_memory, downsize=True)
                
                for rec_size in recommended_sizes[:2]:  # Top 2 recommendations
                    rec_cost = self.vm_pricing[rec_size]["cost_per_hour"] * 24 * 30
                    monthly_savings = current_cost - rec_cost
                    
                    if monthly_savings > self.min_savings_threshold:
                        opportunity = CostOptimizationOpportunity(
                            opportunity_id=f"rightsize_down_{rec_size}",
                            title=f"Downsize VM to {rec_size}",
                            description=f"Current VM is underutilized (CPU: {avg_cpu:.1f}%, Memory: {avg_memory:.1f}%). Downsize to {rec_size} for cost savings.",
                            category="rightsizing",
                            potential_savings=monthly_savings,
                            confidence=0.85 if max_cpu < 50 else 0.75,
                            effort_level="low",
                            implementation_steps=[
                                f"Stop VM during maintenance window",
                                f"Resize VM to {rec_size}",
                                f"Start VM and verify performance",
                                f"Monitor for 24-48 hours"
                            ],
                            risk_assessment="low" if max_cpu < 50 else "medium",
                            affected_resources=[current_vm_size],
                            estimated_implementation_time=2,
                            priority_score=0.0  # Will be calculated later
                        )
                        opportunities.append(opportunity)
            
            # Check for over-utilization (potential upsize)
            elif max_cpu > 85 or max_memory > 85:
                # Recommend larger VM size
                recommended_sizes = self._find_suitable_vm_sizes(max_cpu, max_memory, downsize=False)
                
                if recommended_sizes:
                    rec_size = recommended_sizes[0]
                    rec_cost = self.vm_pricing[rec_size]["cost_per_hour"] * 24 * 30
                    monthly_cost_increase = rec_cost - current_cost
                    
                    # This is a performance optimization, not cost savings
                    opportunity = CostOptimizationOpportunity(
                        opportunity_id=f"rightsize_up_{rec_size}",
                        title=f"Upsize VM to {rec_size} for Performance",
                        description=f"Current VM shows high utilization (CPU: {avg_cpu:.1f}%, Memory: {avg_memory:.1f}%). Upsize to {rec_size} to prevent performance issues.",
                        category="rightsizing",
                        potential_savings=-monthly_cost_increase,  # Negative savings (cost increase)
                        confidence=0.90,
                        effort_level="low",
                        implementation_steps=[
                            f"Schedule maintenance window",
                            f"Stop VM and resize to {rec_size}",
                            f"Start VM and verify improved performance",
                            f"Monitor performance metrics"
                        ],
                        risk_assessment="low",
                        affected_resources=[current_vm_size],
                        estimated_implementation_time=2,
                        priority_score=0.0
                    )
                    opportunities.append(opportunity)
            
        except Exception as e:
            logger.error(f"Error analyzing rightsizing opportunities: {e}")
        
        return opportunities
    
    def _find_suitable_vm_sizes(self, max_cpu: float, max_memory: float, downsize: bool = True) -> List[str]:
        """Find suitable VM sizes based on utilization"""
        suitable_sizes = []
        
        current_size = "Standard_B2s"
        current_specs = self.vm_pricing[current_size]
        
        for vm_size, specs in self.vm_pricing.items():
            if downsize:
                # For downsizing, find smaller VMs that can still handle peak load
                if (specs["cpu"] < current_specs["cpu"] or specs["memory"] < current_specs["memory"]):
                    # Estimate if this size can handle the load (with some safety margin)
                    cpu_capacity = (max_cpu / current_specs["cpu"]) * specs["cpu"]
                    memory_capacity = (max_memory / current_specs["memory"]) * specs["memory"]
                    
                    if cpu_capacity <= 80 and memory_capacity <= 80:  # 80% max utilization safety
                        suitable_sizes.append(vm_size)
            else:
                # For upsizing, find larger VMs
                if (specs["cpu"] > current_specs["cpu"] and specs["memory"] > current_specs["memory"]):
                    suitable_sizes.append(vm_size)
        
        # Sort by cost efficiency
        suitable_sizes.sort(key=lambda x: self.vm_pricing[x]["cost_per_hour"])
        
        return suitable_sizes
    
    async def _analyze_scheduling_opportunities(self, usage_data: pd.DataFrame, 
                                              cost_data: pd.DataFrame) -> List[CostOptimizationOpportunity]:
        """Analyze automated scheduling opportunities"""
        opportunities = []
        
        try:
            if usage_data.empty:
                return opportunities
            
            # Analyze usage patterns by hour and day
            hourly_usage = usage_data.groupby('hour').agg({
                'cpu_usage': 'mean',
                'memory_usage': 'mean'
            })
            
            # Identify low-usage periods
            low_usage_hours = hourly_usage[
                (hourly_usage['cpu_usage'] < 20) & (hourly_usage['memory_usage'] < 30)
            ].index.tolist()
            
            if len(low_usage_hours) >= 6:  # At least 6 hours of low usage
                # Calculate potential savings from shutdown/scale-down
                total_hours_per_month = 24 * 30
                low_usage_hours_per_month = len(low_usage_hours) * 30
                
                current_hourly_cost = self.vm_pricing["Standard_B2s"]["cost_per_hour"]
                
                # Option 1: Complete shutdown during low usage
                shutdown_savings = low_usage_hours_per_month * current_hourly_cost
                
                opportunity = CostOptimizationOpportunity(
                    opportunity_id="schedule_shutdown",
                    title="Automated VM Shutdown Schedule",
                    description=f"Automatically shutdown VM during {len(low_usage_hours)} hours of low usage daily (avg CPU: {hourly_usage.loc[low_usage_hours, 'cpu_usage'].mean():.1f}%)",
                    category="scheduling",
                    potential_savings=shutdown_savings,
                    confidence=0.80,
                    effort_level="medium",
                    implementation_steps=[
                        "Implement Azure Automation runbook",
                        "Configure shutdown schedule",
                        "Set up startup schedule",
                        "Test automated scheduling",
                        "Monitor for business impact"
                    ],
                    risk_assessment="medium",
                    affected_resources=["VM", "Dependent Applications"],
                    estimated_implementation_time=4,
                    priority_score=0.0
                )
                opportunities.append(opportunity)
                
                # Option 2: Scale down during low usage
                smaller_vm_cost = self.vm_pricing["Standard_B1s"]["cost_per_hour"]
                scale_down_savings = low_usage_hours_per_month * (current_hourly_cost - smaller_vm_cost)
                
                if scale_down_savings > self.min_savings_threshold:
                    opportunity = CostOptimizationOpportunity(
                        opportunity_id="schedule_scale_down",
                        title="Automated VM Scale-Down Schedule",
                        description=f"Automatically scale VM to B1s during low usage hours for partial cost savings",
                        category="scheduling",
                        potential_savings=scale_down_savings,
                        confidence=0.75,
                        effort_level="high",
                        implementation_steps=[
                            "Implement scaling automation",
                            "Test scale-down and scale-up procedures",
                            "Configure monitoring for scale events",
                            "Validate application compatibility"
                        ],
                        risk_assessment="medium",
                        affected_resources=["VM"],
                        estimated_implementation_time=8,
                        priority_score=0.0
                    )
                    opportunities.append(opportunity)
            
        except Exception as e:
            logger.error(f"Error analyzing scheduling opportunities: {e}")
        
        return opportunities
    
    async def _analyze_reserved_instance_opportunities(self, cost_data: pd.DataFrame) -> List[CostOptimizationOpportunity]:
        """Analyze reserved instance opportunities"""
        opportunities = []
        
        try:
            # Calculate average monthly cost
            if not cost_data.empty:
                avg_monthly_cost = cost_data['cost_usd'].sum() * (30 / len(cost_data))
            else:
                avg_monthly_cost = 2.50 * 30  # Sample monthly cost
            
            # Assume 1-year reserved instance discount of 30-40%
            one_year_discount = 0.35
            three_year_discount = 0.55
            
            # 1-year reserved instance
            one_year_savings = avg_monthly_cost * one_year_discount
            
            if one_year_savings > self.min_savings_threshold:
                opportunity = CostOptimizationOpportunity(
                    opportunity_id="reserved_instance_1year",
                    title="1-Year Azure Reserved Instance",
                    description=f"Purchase 1-year reserved instance for consistent workload to save {one_year_discount:.0%} on compute costs",
                    category="reserved_instances",
                    potential_savings=one_year_savings,
                    confidence=0.90,
                    effort_level="low",
                    implementation_steps=[
                        "Analyze current VM usage patterns",
                        "Purchase 1-year reserved instance through Azure portal",
                        "Verify reservation is applied to VM",
                        "Monitor cost savings"
                    ],
                    risk_assessment="low",
                    affected_resources=["VM Compute Costs"],
                    estimated_implementation_time=1,
                    priority_score=0.0
                )
                opportunities.append(opportunity)
            
            # 3-year reserved instance (higher savings, higher commitment)
            three_year_savings = avg_monthly_cost * three_year_discount
            
            if three_year_savings > one_year_savings * 1.2:  # Only if significantly better
                opportunity = CostOptimizationOpportunity(
                    opportunity_id="reserved_instance_3year",
                    title="3-Year Azure Reserved Instance",
                    description=f"Purchase 3-year reserved instance for long-term workload to save {three_year_discount:.0%} on compute costs",
                    category="reserved_instances",
                    potential_savings=three_year_savings,
                    confidence=0.70,  # Lower confidence due to long commitment
                    effort_level="low",
                    implementation_steps=[
                        "Assess long-term capacity planning",
                        "Get approval for 3-year commitment",
                        "Purchase 3-year reserved instance",
                        "Set up cost monitoring and tracking"
                    ],
                    risk_assessment="medium",
                    affected_resources=["VM Compute Costs"],
                    estimated_implementation_time=2,
                    priority_score=0.0
                )
                opportunities.append(opportunity)
            
        except Exception as e:
            logger.error(f"Error analyzing reserved instance opportunities: {e}")
        
        return opportunities
    
    async def _analyze_storage_optimization_opportunities(self, usage_data: pd.DataFrame) -> List[CostOptimizationOpportunity]:
        """Analyze storage optimization opportunities"""
        opportunities = []
        
        try:
            # Analyze disk I/O patterns
            if not usage_data.empty and 'disk_io' in usage_data.columns:
                avg_disk_io = usage_data['disk_io'].mean()
                max_disk_io = usage_data['disk_io'].quantile(0.95)
                
                # Assume current setup uses Premium SSD
                current_storage_size = 128  # GB
                current_storage_type = "premium_ssd"
                current_monthly_cost = current_storage_size * self.storage_pricing[current_storage_type]
                
                # If I/O is low, recommend Standard SSD
                if max_disk_io < 1000:  # Low I/O workload
                    new_storage_type = "standard_ssd"
                    new_monthly_cost = current_storage_size * self.storage_pricing[new_storage_type]
                    monthly_savings = current_monthly_cost - new_monthly_cost
                    
                    if monthly_savings > self.min_savings_threshold:
                        opportunity = CostOptimizationOpportunity(
                            opportunity_id="storage_tier_downgrade",
                            title="Downgrade to Standard SSD",
                            description=f"Low I/O usage (avg: {avg_disk_io:.0f} MB/s) suggests Standard SSD is sufficient, reducing storage costs",
                            category="storage",
                            potential_savings=monthly_savings,
                            confidence=0.80,
                            effort_level="medium",
                            implementation_steps=[
                                "Create snapshot of current disk",
                                "Create new Standard SSD disk from snapshot",
                                "Stop VM and swap disks",
                                "Test application performance",
                                "Delete old premium disk"
                            ],
                            risk_assessment="low",
                            affected_resources=["VM Storage"],
                            estimated_implementation_time=3,
                            priority_score=0.0
                        )
                        opportunities.append(opportunity)
                
                # Check for oversized storage
                # This would require additional analysis of actual storage usage
                # For now, suggest storage cleanup
                opportunity = CostOptimizationOpportunity(
                    opportunity_id="storage_cleanup",
                    title="Storage Cleanup and Optimization",
                    description="Review and clean up unused files, logs, and temporary data to reduce storage costs",
                    category="storage",
                    potential_savings=current_monthly_cost * 0.2,  # Assume 20% cleanup potential
                    confidence=0.60,
                    effort_level="low",
                    implementation_steps=[
                        "Analyze disk usage with disk analyzer tools",
                        "Identify large files and directories",
                        "Clean up log files and temporary data",
                        "Implement automated cleanup policies",
                        "Resize disk if significant space freed"
                    ],
                    risk_assessment="low",
                    affected_resources=["VM Storage"],
                    estimated_implementation_time=2,
                    priority_score=0.0
                )
                opportunities.append(opportunity)
            
        except Exception as e:
            logger.error(f"Error analyzing storage optimization opportunities: {e}")
        
        return opportunities
    
    async def _analyze_spot_instance_opportunities(self, usage_data: pd.DataFrame, 
                                                 cost_data: pd.DataFrame) -> List[CostOptimizationOpportunity]:
        """Analyze spot instance opportunities"""
        opportunities = []
        
        try:
            # Spot instances are good for fault-tolerant, flexible workloads
            # Analyze workload characteristics
            
            if not usage_data.empty:
                # Check usage variability - spot instances work well for batch/flexible workloads
                cpu_std = usage_data['cpu_usage'].std()
                usage_variability = cpu_std / usage_data['cpu_usage'].mean()
                
                # If workload is highly variable or has periods of low usage, spot instances might work
                if usage_variability > 0.3:  # High variability suggests flexible workload
                    
                    # Spot instances typically offer 60-90% discount
                    current_hourly_cost = self.vm_pricing["Standard_B2s"]["cost_per_hour"]
                    spot_discount = 0.75  # 75% discount
                    spot_hourly_cost = current_hourly_cost * (1 - spot_discount)
                    monthly_savings = (current_hourly_cost - spot_hourly_cost) * 24 * 30
                    
                    opportunity = CostOptimizationOpportunity(
                        opportunity_id="spot_instance_migration",
                        title="Migrate to Azure Spot Instances",
                        description=f"Workload shows high variability ({usage_variability:.2f}), making it suitable for spot instances with {spot_discount:.0%} cost savings",
                        category="spot_instances",
                        potential_savings=monthly_savings,
                        confidence=0.65,  # Lower confidence due to eviction risk
                        effort_level="high",
                        implementation_steps=[
                            "Assess application fault tolerance",
                            "Implement checkpointing/state persistence",
                            "Create spot instance with eviction handling",
                            "Test application resilience to interruptions",
                            "Monitor spot pricing and availability"
                        ],
                        risk_assessment="high",
                        affected_resources=["VM", "Application Availability"],
                        estimated_implementation_time=16,
                        priority_score=0.0
                    )
                    opportunities.append(opportunity)
            
        except Exception as e:
            logger.error(f"Error analyzing spot instance opportunities: {e}")
        
        return opportunities
    
    def _calculate_priority_score(self, opportunity: CostOptimizationOpportunity) -> float:
        """Calculate priority score for optimization opportunity"""
        try:
            # Weighted scoring based on multiple factors
            savings_score = min(1.0, opportunity.potential_savings / 100.0)  # Normalized to $100
            confidence_score = opportunity.confidence
            
            # Effort level scoring (lower effort = higher score)
            effort_scores = {"low": 1.0, "medium": 0.7, "high": 0.4}
            effort_score = effort_scores.get(opportunity.effort_level, 0.5)
            
            # Risk assessment scoring (lower risk = higher score)
            risk_scores = {"low": 1.0, "medium": 0.7, "high": 0.4}
            risk_score = risk_scores.get(opportunity.risk_assessment, 0.5)
            
            # Implementation time scoring (shorter time = higher score)
            time_score = max(0.1, 1.0 - (opportunity.estimated_implementation_time / 24.0))
            
            # Calculate weighted priority score
            priority_score = (
                savings_score * 0.35 +
                confidence_score * 0.25 +
                effort_score * 0.15 +
                risk_score * 0.15 +
                time_score * 0.10
            )
            
            return priority_score
            
        except Exception as e:
            logger.error(f"Error calculating priority score: {e}")
            return 0.5
    
    async def predict_future_costs(self, prediction_horizon_days: int = 90) -> Dict[str, CostPrediction]:
        """Predict future costs using ML models"""
        try:
            predictions = {}
            
            # Get historical cost data
            historical_data = await self._get_historical_cost_data(30)
            
            if historical_data.empty:
                return self._generate_sample_cost_predictions(prediction_horizon_days)
            
            # Prepare data for ML prediction
            X, y = self._prepare_cost_prediction_data(historical_data)
            
            if len(X) < 10:
                return self._generate_sample_cost_predictions(prediction_horizon_days)
            
            # Train simple linear regression model
            model = LinearRegression()
            model.fit(X, y)
            
            # Generate predictions for different periods
            prediction_periods = ['daily', 'weekly', 'monthly']
            
            for period in prediction_periods:
                if period == 'daily':
                    days_ahead = 1
                elif period == 'weekly':
                    days_ahead = 7
                else:  # monthly
                    days_ahead = 30
                
                # Create feature vector for prediction
                last_day_num = len(historical_data)
                future_features = np.array([[last_day_num + days_ahead]])
                
                predicted_cost = model.predict(future_features)[0]
                
                # Calculate confidence interval (simplified)
                std_error = np.std(y - model.predict(X))
                confidence_interval = (
                    predicted_cost - 1.96 * std_error,
                    predicted_cost + 1.96 * std_error
                )
                
                # Determine trend
                recent_costs = historical_data['cost_usd'].tail(7).mean()
                older_costs = historical_data['cost_usd'].head(7).mean()
                
                if recent_costs > older_costs * 1.05:
                    trend = "increasing"
                elif recent_costs < older_costs * 0.95:
                    trend = "decreasing"
                else:
                    trend = "stable"
                
                predictions[period] = CostPrediction(
                    period=period,
                    predicted_cost=max(0, predicted_cost),
                    confidence_interval=confidence_interval,
                    cost_drivers={"compute": 0.7, "storage": 0.2, "network": 0.1},
                    trend=trend,
                    seasonal_factors={"weekday": 1.2, "weekend": 0.8},
                    anomaly_probability=0.05
                )
            
            self.cost_predictions = predictions
            return predictions
            
        except Exception as e:
            logger.error(f"Error predicting future costs: {e}")
            return self._generate_sample_cost_predictions(prediction_horizon_days)
    
    def _prepare_cost_prediction_data(self, historical_data: pd.DataFrame) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare data for cost prediction ML model"""
        try:
            # Create features: day number, day of week, trend
            X = []
            y = []
            
            for i, row in historical_data.iterrows():
                features = [
                    i,  # Day number (trend)
                    row['date'].weekday() if hasattr(row['date'], 'weekday') else 0,  # Day of week
                ]
                X.append(features)
                y.append(row['cost_usd'])
            
            return np.array(X), np.array(y)
            
        except Exception as e:
            logger.error(f"Error preparing cost prediction data: {e}")
            return np.array([]), np.array([])
    
    def _generate_sample_cost_predictions(self, horizon_days: int) -> Dict[str, CostPrediction]:
        """Generate sample cost predictions when real data is not available"""
        return {
            'daily': CostPrediction(
                period='daily',
                predicted_cost=2.45,
                confidence_interval=(2.20, 2.70),
                cost_drivers={"compute": 0.70, "storage": 0.20, "network": 0.10},
                trend="stable",
                seasonal_factors={"weekday": 1.2, "weekend": 0.8},
                anomaly_probability=0.05
            ),
            'weekly': CostPrediction(
                period='weekly',
                predicted_cost=16.80,
                confidence_interval=(15.50, 18.10),
                cost_drivers={"compute": 0.70, "storage": 0.20, "network": 0.10},
                trend="stable",
                seasonal_factors={"weekday": 1.2, "weekend": 0.8},
                anomaly_probability=0.08
            ),
            'monthly': CostPrediction(
                period='monthly',
                predicted_cost=73.50,
                confidence_interval=(68.00, 79.00),
                cost_drivers={"compute": 0.70, "storage": 0.20, "network": 0.10},
                trend="increasing",
                seasonal_factors={"weekday": 1.2, "weekend": 0.8},
                anomaly_probability=0.12
            )
        }
    
    def get_optimization_summary(self) -> Dict[str, Any]:
        """Get comprehensive cost optimization summary"""
        try:
            total_potential_savings = sum(op.potential_savings for op in self.optimization_opportunities)
            
            # Group opportunities by category
            by_category = {}
            for opportunity in self.optimization_opportunities:
                category = opportunity.category
                if category not in by_category:
                    by_category[category] = {
                        'count': 0,
                        'total_savings': 0,
                        'avg_confidence': 0,
                        'opportunities': []
                    }
                
                by_category[category]['count'] += 1
                by_category[category]['total_savings'] += opportunity.potential_savings
                by_category[category]['avg_confidence'] += opportunity.confidence
                by_category[category]['opportunities'].append({
                    'id': opportunity.opportunity_id,
                    'title': opportunity.title,
                    'savings': opportunity.potential_savings,
                    'confidence': opportunity.confidence,
                    'effort': opportunity.effort_level
                })
            
            # Calculate average confidence by category
            for category in by_category:
                if by_category[category]['count'] > 0:
                    by_category[category]['avg_confidence'] /= by_category[category]['count']
            
            # Top recommendations (highest priority)
            top_recommendations = sorted(
                self.optimization_opportunities,
                key=lambda x: x.priority_score,
                reverse=True
            )[:5]
            
            return {
                "optimization_summary": {
                    "total_opportunities": len(self.optimization_opportunities),
                    "total_potential_monthly_savings": total_potential_savings,
                    "average_confidence": np.mean([op.confidence for op in self.optimization_opportunities]) if self.optimization_opportunities else 0,
                    "implementation_timeframe": "1-4 weeks"
                },
                "opportunities_by_category": by_category,
                "top_recommendations": [
                    {
                        "id": op.opportunity_id,
                        "title": op.title,
                        "category": op.category,
                        "savings": op.potential_savings,
                        "confidence": op.confidence,
                        "effort": op.effort_level,
                        "priority_score": op.priority_score
                    }
                    for op in top_recommendations
                ],
                "cost_predictions": {
                    period: {
                        "predicted_cost": pred.predicted_cost,
                        "trend": pred.trend,
                        "confidence_interval": pred.confidence_interval
                    }
                    for period, pred in self.cost_predictions.items()
                },
                "quick_wins": [
                    op for op in self.optimization_opportunities
                    if op.effort_level == "low" and op.potential_savings > 20
                ]
            }
            
        except Exception as e:
            logger.error(f"Error generating optimization summary: {e}")
            return {"error": str(e)}


# Global cost optimization engine instance
cost_optimization_engine: Optional[CostOptimizationEngine] = None

def get_cost_optimization_engine() -> CostOptimizationEngine:
    """Get global cost optimization engine instance"""
    global cost_optimization_engine
    if cost_optimization_engine is None:
        cost_optimization_engine = CostOptimizationEngine()
    return cost_optimization_engine