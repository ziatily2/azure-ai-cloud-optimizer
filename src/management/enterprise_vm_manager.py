"""
Enterprise VM Management System
Real-time VM control with advanced automation and monitoring
"""
import asyncio
import json
import logging
from datetime import datetime, timedelta
from dataclasses import dataclass, asdict
from typing import Dict, List, Optional, Any
from enum import Enum
import threading
import time
import requests
from concurrent.futures import ThreadPoolExecutor
import psutil

class VMAction(Enum):
    START = "start"
    STOP = "stop"
    RESTART = "restart"
    SCALE_UP = "scale_up"
    SCALE_DOWN = "scale_down"
    DEALLOCATE = "deallocate"

class VMStatus(Enum):
    RUNNING = "running"
    STOPPED = "stopped"
    STARTING = "starting"
    STOPPING = "stopping"
    DEALLOCATED = "deallocated"
    ERROR = "error"

@dataclass
class VMInstance:
    vm_id: str
    name: str
    resource_group: str
    size: str
    status: VMStatus
    location: str
    cost_per_hour: float
    cpu_usage: float = 0.0
    memory_usage: float = 0.0
    disk_usage: float = 0.0
    network_in: float = 0.0
    network_out: float = 0.0
    uptime: int = 0
    last_updated: datetime = None

@dataclass
class ScalingRule:
    rule_id: str
    vm_id: str
    metric: str
    threshold: float
    action: VMAction
    duration_minutes: int
    enabled: bool = True
    cooldown_minutes: int = 5

@dataclass
class VMOperation:
    operation_id: str
    vm_id: str
    action: VMAction
    status: str
    timestamp: datetime
    user: str
    result: Optional[str] = None
    duration_seconds: Optional[float] = None

class EnterpriseVMManager:
    def __init__(self):
        self.logger = logging.getLogger(__name__)
        self.vms: Dict[str, VMInstance] = {}
        self.scaling_rules: Dict[str, ScalingRule] = {}
        self.operations: List[VMOperation] = []
        self.executor = ThreadPoolExecutor(max_workers=10)
        self.monitoring_active = False
        self.auto_scaling_enabled = True
        
        # Azure API simulation (in production, use Azure SDK)
        self.azure_client = None
        self._initialize_demo_vms()
        self._start_monitoring()
    
    def _initialize_demo_vms(self):
        """Initialize demo VM instances"""
        demo_vms = [
            VMInstance(
                vm_id="vm-web-prod-01",
                name="WebServer-Production-01",
                resource_group="rg-production",
                size="Standard_D2s_v3",
                status=VMStatus.RUNNING,
                location="East US",
                cost_per_hour=0.096,
                cpu_usage=65.0,
                memory_usage=78.0,
                uptime=14400
            ),
            VMInstance(
                vm_id="vm-api-prod-01",
                name="APIServer-Production-01", 
                resource_group="rg-production",
                size="Standard_D4s_v3",
                status=VMStatus.RUNNING,
                location="East US",
                cost_per_hour=0.192,
                cpu_usage=45.0,
                memory_usage=52.0,
                uptime=21600
            ),
            VMInstance(
                vm_id="vm-db-prod-01",
                name="Database-Production-01",
                resource_group="rg-production", 
                size="Standard_E4s_v3",
                status=VMStatus.RUNNING,
                location="East US",
                cost_per_hour=0.252,
                cpu_usage=35.0,
                memory_usage=88.0,
                uptime=43200
            ),
            VMInstance(
                vm_id="vm-test-dev-01",
                name="TestServer-Development-01",
                resource_group="rg-development",
                size="Standard_B2s",
                status=VMStatus.STOPPED,
                location="West US",
                cost_per_hour=0.0416,
                cpu_usage=0.0,
                memory_usage=0.0,
                uptime=0
            )
        ]
        
        for vm in demo_vms:
            vm.last_updated = datetime.now()
            self.vms[vm.vm_id] = vm
        
        self._initialize_scaling_rules()
    
    def _initialize_scaling_rules(self):
        """Initialize auto-scaling rules"""
        rules = [
            ScalingRule(
                rule_id="rule-cpu-high",
                vm_id="vm-web-prod-01",
                metric="cpu_usage",
                threshold=80.0,
                action=VMAction.SCALE_UP,
                duration_minutes=5
            ),
            ScalingRule(
                rule_id="rule-cpu-low", 
                vm_id="vm-web-prod-01",
                metric="cpu_usage",
                threshold=20.0,
                action=VMAction.SCALE_DOWN,
                duration_minutes=15
            ),
            ScalingRule(
                rule_id="rule-memory-high",
                vm_id="vm-api-prod-01",
                metric="memory_usage", 
                threshold=90.0,
                action=VMAction.SCALE_UP,
                duration_minutes=3
            )
        ]
        
        for rule in rules:
            self.scaling_rules[rule.rule_id] = rule
    
    def _start_monitoring(self):
        """Start background monitoring thread"""
        if not self.monitoring_active:
            self.monitoring_active = True
            monitoring_thread = threading.Thread(target=self._monitoring_loop, daemon=True)
            monitoring_thread.start()
            self.logger.info("VM monitoring started")
    
    def _monitoring_loop(self):
        """Background monitoring and auto-scaling loop"""
        while self.monitoring_active:
            try:
                self._update_vm_metrics()
                self._evaluate_scaling_rules()
                time.sleep(30)  # Check every 30 seconds
            except Exception as e:
                self.logger.error(f"Monitoring error: {e}")
                time.sleep(60)
    
    def _update_vm_metrics(self):
        """Simulate updating VM metrics (in production, use Azure Monitor)"""
        import random
        
        for vm in self.vms.values():
            if vm.status == VMStatus.RUNNING:
                # Simulate metric fluctuations
                vm.cpu_usage += random.uniform(-5, 5)
                vm.cpu_usage = max(0, min(100, vm.cpu_usage))
                
                vm.memory_usage += random.uniform(-3, 3)
                vm.memory_usage = max(0, min(100, vm.memory_usage))
                
                vm.disk_usage += random.uniform(-1, 1)
                vm.disk_usage = max(0, min(100, vm.disk_usage))
                
                vm.network_in = random.uniform(0, 100)
                vm.network_out = random.uniform(0, 80)
                
                vm.uptime += 30
                vm.last_updated = datetime.now()
    
    def _evaluate_scaling_rules(self):
        """Evaluate auto-scaling rules"""
        if not self.auto_scaling_enabled:
            return
            
        for rule in self.scaling_rules.values():
            if not rule.enabled:
                continue
                
            vm = self.vms.get(rule.vm_id)
            if not vm or vm.status != VMStatus.RUNNING:
                continue
            
            current_value = getattr(vm, rule.metric, 0)
            
            # Check threshold breach
            threshold_breached = False
            if rule.action in [VMAction.SCALE_UP, VMAction.START]:
                threshold_breached = current_value > rule.threshold
            elif rule.action in [VMAction.SCALE_DOWN, VMAction.STOP]:
                threshold_breached = current_value < rule.threshold
            
            if threshold_breached:
                self.logger.info(f"Scaling rule triggered: {rule.rule_id} - {rule.metric}={current_value}")
                self._execute_auto_scaling(rule, vm)
    
    def _execute_auto_scaling(self, rule: ScalingRule, vm: VMInstance):
        """Execute auto-scaling action"""
        try:
            operation = VMOperation(
                operation_id=f"auto-{int(time.time())}",
                vm_id=vm.vm_id,
                action=rule.action,
                status="initiated",
                timestamp=datetime.now(),
                user="auto-scaler"
            )
            
            if rule.action == VMAction.SCALE_UP:
                success = self._scale_vm_up(vm.vm_id)
            elif rule.action == VMAction.SCALE_DOWN:
                success = self._scale_vm_down(vm.vm_id)
            else:
                success = self.execute_vm_action(vm.vm_id, rule.action, "auto-scaler")
            
            operation.status = "completed" if success else "failed"
            operation.duration_seconds = 2.0
            self.operations.append(operation)
            
        except Exception as e:
            self.logger.error(f"Auto-scaling execution error: {e}")
    
    async def execute_vm_action(self, vm_id: str, action: VMAction, user: str) -> bool:
        """Execute VM action with full audit trail"""
        vm = self.vms.get(vm_id)
        if not vm:
            self.logger.error(f"VM not found: {vm_id}")
            return False
        
        operation = VMOperation(
            operation_id=f"op-{int(time.time())}-{vm_id}",
            vm_id=vm_id,
            action=action,
            status="initiated",
            timestamp=datetime.now(),
            user=user
        )
        
        start_time = time.time()
        
        try:
            # Execute action based on type
            if action == VMAction.START:
                success = await self._start_vm(vm_id)
            elif action == VMAction.STOP:
                success = await self._stop_vm(vm_id)
            elif action == VMAction.RESTART:
                success = await self._restart_vm(vm_id)
            elif action == VMAction.SCALE_UP:
                success = self._scale_vm_up(vm_id)
            elif action == VMAction.SCALE_DOWN:
                success = self._scale_vm_down(vm_id)
            elif action == VMAction.DEALLOCATE:
                success = await self._deallocate_vm(vm_id)
            else:
                success = False
            
            operation.status = "completed" if success else "failed"
            operation.duration_seconds = time.time() - start_time
            operation.result = "Success" if success else "Failed"
            
            self.operations.append(operation)
            self.logger.info(f"VM action {action.value} on {vm_id}: {'Success' if success else 'Failed'}")
            
            return success
            
        except Exception as e:
            operation.status = "error"
            operation.result = str(e)
            operation.duration_seconds = time.time() - start_time
            self.operations.append(operation)
            self.logger.error(f"VM action error: {e}")
            return False
    
    async def _start_vm(self, vm_id: str) -> bool:
        """Start VM instance"""
        vm = self.vms[vm_id]
        if vm.status in [VMStatus.RUNNING, VMStatus.STARTING]:
            return False
        
        vm.status = VMStatus.STARTING
        await asyncio.sleep(2)  # Simulate startup time
        
        vm.status = VMStatus.RUNNING
        vm.uptime = 0
        vm.last_updated = datetime.now()
        return True
    
    async def _stop_vm(self, vm_id: str) -> bool:
        """Stop VM instance"""
        vm = self.vms[vm_id]
        if vm.status in [VMStatus.STOPPED, VMStatus.STOPPING]:
            return False
        
        vm.status = VMStatus.STOPPING
        await asyncio.sleep(1)  # Simulate stop time
        
        vm.status = VMStatus.STOPPED
        vm.cpu_usage = 0.0
        vm.memory_usage = 0.0
        vm.network_in = 0.0
        vm.network_out = 0.0
        vm.uptime = 0
        vm.last_updated = datetime.now()
        return True
    
    async def _restart_vm(self, vm_id: str) -> bool:
        """Restart VM instance"""
        success = await self._stop_vm(vm_id)
        if success:
            await asyncio.sleep(1)
            success = await self._start_vm(vm_id)
        return success
    
    def _scale_vm_up(self, vm_id: str) -> bool:
        """Scale VM to larger size"""
        vm = self.vms[vm_id]
        size_upgrades = {
            "Standard_B2s": "Standard_D2s_v3",
            "Standard_D2s_v3": "Standard_D4s_v3", 
            "Standard_D4s_v3": "Standard_D8s_v3",
            "Standard_E4s_v3": "Standard_E8s_v3"
        }
        
        new_size = size_upgrades.get(vm.size)
        if new_size:
            old_size = vm.size
            vm.size = new_size
            vm.cost_per_hour *= 2  # Approximate cost doubling
            vm.last_updated = datetime.now()
            self.logger.info(f"Scaled up {vm_id} from {old_size} to {new_size}")
            return True
        return False
    
    def _scale_vm_down(self, vm_id: str) -> bool:
        """Scale VM to smaller size"""
        vm = self.vms[vm_id]
        size_downgrades = {
            "Standard_D8s_v3": "Standard_D4s_v3",
            "Standard_D4s_v3": "Standard_D2s_v3",
            "Standard_D2s_v3": "Standard_B2s",
            "Standard_E8s_v3": "Standard_E4s_v3"
        }
        
        new_size = size_downgrades.get(vm.size)
        if new_size:
            old_size = vm.size
            vm.size = new_size
            vm.cost_per_hour /= 2  # Approximate cost halving
            vm.last_updated = datetime.now()
            self.logger.info(f"Scaled down {vm_id} from {old_size} to {new_size}")
            return True
        return False
    
    async def _deallocate_vm(self, vm_id: str) -> bool:
        """Deallocate VM to stop billing"""
        vm = self.vms[vm_id]
        vm.status = VMStatus.DEALLOCATED
        vm.cpu_usage = 0.0
        vm.memory_usage = 0.0
        vm.network_in = 0.0
        vm.network_out = 0.0
        vm.uptime = 0
        vm.cost_per_hour = 0.0  # No billing when deallocated
        vm.last_updated = datetime.now()
        return True
    
    def get_vm_list(self) -> List[Dict[str, Any]]:
        """Get list of all VMs with current status"""
        return [asdict(vm) for vm in self.vms.values()]
    
    def get_vm_details(self, vm_id: str) -> Optional[Dict[str, Any]]:
        """Get detailed VM information"""
        vm = self.vms.get(vm_id)
        if vm:
            return asdict(vm)
        return None
    
    def get_scaling_rules(self) -> List[Dict[str, Any]]:
        """Get all scaling rules"""
        return [asdict(rule) for rule in self.scaling_rules.values()]
    
    def update_scaling_rule(self, rule_id: str, updates: Dict[str, Any]) -> bool:
        """Update scaling rule configuration"""
        rule = self.scaling_rules.get(rule_id)
        if not rule:
            return False
        
        for key, value in updates.items():
            if hasattr(rule, key):
                setattr(rule, key, value)
        
        self.logger.info(f"Updated scaling rule {rule_id}")
        return True
    
    def get_operation_history(self, limit: int = 50) -> List[Dict[str, Any]]:
        """Get recent VM operations"""
        recent_ops = sorted(self.operations, key=lambda x: x.timestamp, reverse=True)[:limit]
        return [asdict(op) for op in recent_ops]
    
    def get_cost_analysis(self) -> Dict[str, Any]:
        """Get cost analysis for all VMs"""
        total_hourly = sum(vm.cost_per_hour for vm in self.vms.values())
        total_daily = total_hourly * 24
        total_monthly = total_daily * 30
        
        vm_costs = []
        for vm in self.vms.values():
            daily_cost = vm.cost_per_hour * 24
            vm_costs.append({
                "vm_id": vm.vm_id,
                "name": vm.name,
                "hourly_cost": vm.cost_per_hour,
                "daily_cost": daily_cost,
                "monthly_cost": daily_cost * 30,
                "status": vm.status.value
            })
        
        return {
            "total_hourly_cost": round(total_hourly, 3),
            "total_daily_cost": round(total_daily, 2),
            "total_monthly_cost": round(total_monthly, 2),
            "vm_breakdown": vm_costs,
            "cost_optimization_potential": self._calculate_optimization_potential()
        }
    
    def _calculate_optimization_potential(self) -> Dict[str, float]:
        """Calculate potential cost savings"""
        total_current = sum(vm.cost_per_hour for vm in self.vms.values())
        
        # Simulate optimization scenarios
        scenarios = {
            "stop_idle_vms": 0.0,
            "right_size_oversized": 0.0, 
            "use_reserved_instances": total_current * 0.3,  # 30% savings
            "schedule_dev_environments": 0.0
        }
        
        # Calculate idle VM savings
        for vm in self.vms.values():
            if vm.status == VMStatus.RUNNING and vm.cpu_usage < 10:
                scenarios["stop_idle_vms"] += vm.cost_per_hour
        
        # Calculate right-sizing savings
        for vm in self.vms.values():
            if vm.status == VMStatus.RUNNING and vm.cpu_usage < 30:
                scenarios["right_size_oversized"] += vm.cost_per_hour * 0.5
        
        # Schedule dev environment savings (50% uptime)
        for vm in self.vms.values():
            if "dev" in vm.resource_group.lower():
                scenarios["schedule_dev_environments"] += vm.cost_per_hour * 0.5
        
        return scenarios
    
    def enable_auto_scaling(self, enabled: bool = True):
        """Enable/disable auto-scaling"""
        self.auto_scaling_enabled = enabled
        self.logger.info(f"Auto-scaling {'enabled' if enabled else 'disabled'}")
    
    def get_system_health(self) -> Dict[str, Any]:
        """Get overall system health metrics"""
        running_vms = sum(1 for vm in self.vms.values() if vm.status == VMStatus.RUNNING)
        total_vms = len(self.vms)
        
        avg_cpu = sum(vm.cpu_usage for vm in self.vms.values() if vm.status == VMStatus.RUNNING) / max(running_vms, 1)
        avg_memory = sum(vm.memory_usage for vm in self.vms.values() if vm.status == VMStatus.RUNNING) / max(running_vms, 1)
        
        recent_operations = len([op for op in self.operations if op.timestamp > datetime.now() - timedelta(hours=1)])
        
        return {
            "total_vms": total_vms,
            "running_vms": running_vms,
            "stopped_vms": total_vms - running_vms,
            "average_cpu_usage": round(avg_cpu, 1),
            "average_memory_usage": round(avg_memory, 1),
            "recent_operations": recent_operations,
            "auto_scaling_enabled": self.auto_scaling_enabled,
            "monitoring_active": self.monitoring_active,
            "health_score": self._calculate_health_score()
        }
    
    def _calculate_health_score(self) -> float:
        """Calculate overall system health score (0-100)"""
        score = 100.0
        
        for vm in self.vms.values():
            if vm.status == VMStatus.ERROR:
                score -= 20
            elif vm.status == VMStatus.RUNNING:
                if vm.cpu_usage > 90:
                    score -= 5
                if vm.memory_usage > 95:
                    score -= 5
        
        return max(0, min(100, score))

# Global VM manager instance
vm_manager = EnterpriseVMManager()