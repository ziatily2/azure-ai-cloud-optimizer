"""
Executor Agent for Azure Cloud Management System
Executes scaling operations on Azure VMs and tracks costs
"""

import asyncio
import logging
import json
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
import time

# Azure imports - using simple auth
from src.config.simple_auth import SimpleAzureCredential, SimpleAzureComputeClient

# Core imports
from src.config.basic_config import get_config
from src.core import AgentKafkaInterface, get_kafka_manager, Message

logger = logging.getLogger(__name__)

@dataclass
class VMState:
    """Track VM state and cost information"""
    vm_name: str
    current_size: str
    target_size: Optional[str]
    last_update_time: datetime
    total_cost: float
    scaling_in_progress: bool
    last_scaling_action: Optional[str]
    scaling_history: List[Dict[str, Any]]

@dataclass
class ScalingOperation:
    """Scaling operation details"""
    vm_name: str
    operation_id: str
    from_size: str
    to_size: str
    start_time: datetime
    end_time: Optional[datetime]
    status: str  # pending, in_progress, completed, failed
    cost_impact: float
    error_message: Optional[str]

class CostTracker:
    """Track and calculate Azure VM costs"""
    
    # Azure B-series VM pricing (UK South, per hour in USD)
    VM_HOURLY_COSTS = {
        "Standard_B1s": 0.0104,   # 1 vCPU, 1 GB RAM
        "Standard_B2s": 0.0416,   # 2 vCPU, 4 GB RAM  
        "Standard_B4ms": 0.1664,  # 4 vCPU, 16 GB RAM
        "Standard_D2s_v3": 0.096, # 2 vCPU, 8 GB RAM
        "Standard_D4s_v3": 0.192, # 4 vCPU, 16 GB RAM
    }
    
    def __init__(self):
        self.vm_costs: Dict[str, float] = {}
        self.cost_history: Dict[str, List[Dict[str, Any]]] = {}
    
    def get_hourly_cost(self, vm_size: str) -> float:
        """Get hourly cost for VM size"""
        return self.VM_HOURLY_COSTS.get(vm_size, 0.0416)  # Default to B2s
    
    def update_vm_cost(self, vm_name: str, vm_size: str, duration_hours: float):
        """Update cost for a VM"""
        hourly_cost = self.get_hourly_cost(vm_size)
        cost_increment = hourly_cost * duration_hours
        
        if vm_name not in self.vm_costs:
            self.vm_costs[vm_name] = 0.0
        
        self.vm_costs[vm_name] += cost_increment
        
        # Record in history
        if vm_name not in self.cost_history:
            self.cost_history[vm_name] = []
        
        self.cost_history[vm_name].append({
            'timestamp': datetime.now(timezone.utc).isoformat(),
            'vm_size': vm_size,
            'duration_hours': duration_hours,
            'cost_increment': cost_increment,
            'total_cost': self.vm_costs[vm_name]
        })
        
        # Keep only last 100 entries per VM
        if len(self.cost_history[vm_name]) > 100:
            self.cost_history[vm_name] = self.cost_history[vm_name][-100:]
    
    def get_vm_cost(self, vm_name: str) -> float:
        """Get total cost for a VM"""
        return self.vm_costs.get(vm_name, 0.0)
    
    def get_total_cost(self) -> float:
        """Get total cost across all VMs"""
        return sum(self.vm_costs.values())
    
    def calculate_scaling_impact(self, vm_name: str, from_size: str, to_size: str, hours: float = 24) -> float:
        """Calculate cost impact of scaling operation"""
        from_cost = self.get_hourly_cost(from_size)
        to_cost = self.get_hourly_cost(to_size)
        return (to_cost - from_cost) * hours  # Positive = increase, Negative = savings
    
    def get_cost_summary(self) -> Dict[str, Any]:
        """Get comprehensive cost summary"""
        return {
            'total_cost': self.get_total_cost(),
            'vm_costs': self.vm_costs.copy(),
            'cost_breakdown': {
                vm: {
                    'total_cost': cost,
                    'recent_entries': self.cost_history.get(vm, [])[-5:]  # Last 5 entries
                }
                for vm, cost in self.vm_costs.items()
            }
        }

class AzureResourceManager:
    """Manage Azure VM scaling operations"""
    
    def __init__(self, config):
        self.config = config
        self.credential = config.get_azure_credential()
        
        # Azure clients
        self.compute_client = SimpleAzureComputeClient(self.credential, config.azure.subscription_id)
        
        # Operation tracking
        self.active_operations: Dict[str, ScalingOperation] = {}
        self.operation_history: List[ScalingOperation] = []
    
    async def get_vm_details(self, vm_name: str) -> Optional[Dict[str, Any]]:
        """Get current VM details from Azure"""
        try:
            vm = self.compute_client.get_vm(
                self.config.azure.resource_group, 
                vm_name
            )
            
            # Get power state from simple VM object
            power_state = vm.power_state
            
            return {
                'name': vm.name,
                'size': vm.hardware_profile.vm_size,
                'location': vm.location,
                'power_state': power_state,
                'provisioning_state': vm.provisioning_state,
                'resource_group': self.config.azure.resource_group
            }
            
        except ResourceNotFoundError:
            logger.error(f"VM {vm_name} not found in resource group {self.config.azure.resource_group}")
            return None
        except Exception as e:
            logger.error(f"Failed to get VM details for {vm_name}: {e}")
            return None
    
    async def validate_scaling_operation(self, vm_name: str, target_size: str) -> Tuple[bool, str]:
        """Validate if scaling operation is possible"""
        try:
            # Get current VM details
            vm_details = await self.get_vm_details(vm_name)
            if not vm_details:
                return False, f"VM {vm_name} not found"
            
            current_size = vm_details['size']
            power_state = vm_details['power_state']
            
            # Check if VM is in a state that allows scaling
            if power_state not in ['running', 'stopped', 'deallocated']:
                return False, f"VM {vm_name} is in state '{power_state}', cannot scale"
            
            # Check if target size is different from current
            if current_size == target_size:
                return False, f"VM {vm_name} is already size {target_size}"
            
            # Check if target size is supported
            supported_sizes = ['Standard_B1s', 'Standard_B2s', 'Standard_B4ms', 
                             'Standard_D2s_v3', 'Standard_D4s_v3']
            if target_size not in supported_sizes:
                return False, f"Unsupported VM size: {target_size}"
            
            # Check if VM is currently being scaled
            if vm_name in self.active_operations:
                return False, f"VM {vm_name} is already being scaled"
            
            return True, "Validation passed"
            
        except Exception as e:
            return False, f"Validation failed: {str(e)}"
    
    async def execute_scaling_operation(self, vm_name: str, target_size: str, 
                                      operation_id: str) -> ScalingOperation:
        """Execute VM scaling operation"""
        
        # Get current VM details
        vm_details = await self.get_vm_details(vm_name)
        current_size = vm_details['size'] if vm_details else 'unknown'
        
        # Create operation record
        operation = ScalingOperation(
            vm_name=vm_name,
            operation_id=operation_id,
            from_size=current_size,
            to_size=target_size,
            start_time=datetime.now(timezone.utc),
            end_time=None,
            status='pending',
            cost_impact=0.0,
            error_message=None
        )
        
        self.active_operations[operation_id] = operation
        
        try:
            logger.info(f"Starting scaling operation for {vm_name}: {current_size} -> {target_size}")
            operation.status = 'in_progress'
            
            # Get VM object
            vm = self.compute_client.virtual_machines.get(
                self.config.azure.resource_group, 
                vm_name
            )
            
            # Update hardware profile
            vm_update = VirtualMachineUpdate()
            vm_update.hardware_profile = HardwareProfile(vm_size=target_size)
            
            # Start the update operation (async)
            async_operation = self.compute_client.virtual_machines.begin_update(
                self.config.azure.resource_group,
                vm_name,
                vm_update
            )
            
            # Wait for completion with timeout
            logger.info(f"Waiting for scaling operation to complete for {vm_name}...")
            result = async_operation.result(timeout=600)  # 10 minute timeout
            
            # Operation completed successfully
            operation.end_time = datetime.now(timezone.utc)
            operation.status = 'completed'
            
            # Calculate cost impact
            duration = (operation.end_time - operation.start_time).total_seconds() / 3600
            cost_tracker = CostTracker()
            operation.cost_impact = cost_tracker.calculate_scaling_impact(
                vm_name, current_size, target_size, 24  # 24 hour projection
            )
            
            logger.info(f"Successfully scaled {vm_name} from {current_size} to {target_size}")
            
        except Exception as e:
            # Operation failed
            operation.end_time = datetime.now(timezone.utc)
            operation.status = 'failed'
            operation.error_message = str(e)
            
            logger.error(f"Failed to scale {vm_name}: {e}")
        
        finally:
            # Move from active to history
            if operation_id in self.active_operations:
                del self.active_operations[operation_id]
            
            self.operation_history.append(operation)
            
            # Keep only last 100 operations
            if len(self.operation_history) > 100:
                self.operation_history = self.operation_history[-100:]
        
        return operation
    
    def get_scaling_history(self, vm_name: Optional[str] = None) -> List[ScalingOperation]:
        """Get scaling operation history"""
        if vm_name:
            return [op for op in self.operation_history if op.vm_name == vm_name]
        return self.operation_history.copy()
    
    def get_active_operations(self) -> List[ScalingOperation]:
        """Get currently active scaling operations"""
        return list(self.active_operations.values())

class ExecutorAgent:
    """
    Executor agent for Azure VM scaling operations
    """
    
    def __init__(self):
        self.config = get_config()
        self.kafka_interface = AgentKafkaInterface("executor_agent", get_kafka_manager())
        self.azure_manager = AzureResourceManager(self.config)
        self.cost_tracker = CostTracker()
        self.running = False
        
        # VM state tracking
        self.vm_states: Dict[str, VMState] = {}
        
        # Performance tracking
        self.execution_stats = {
            'total_operations': 0,
            'successful_operations': 0,
            'failed_operations': 0,
            'total_cost_impact': 0.0,
            'average_operation_time': 0.0
        }
        
        # Register message handlers
        kafka_manager = get_kafka_manager()
        kafka_manager.register_message_handler("scaling_decision", self.handle_scaling_decision)
    
    async def start(self):
        """Start the executor agent"""
        logger.info("Starting Executor Agent...")
        self.running = True
        
        # Initialize Kafka consumer
        kafka_manager = get_kafka_manager()
        kafka_manager.initialize_consumer(
            group_id=self.config.kafka.group_executor,
            topics=[self.config.kafka.topic_decisions]
        )
        kafka_manager.start_consuming(self.config.kafka.group_executor)
        
        # Initialize VM states
        await self.initialize_vm_states()
        
        # Start cost tracking loop
        cost_task = asyncio.create_task(self.cost_tracking_loop())
        
        # Start main execution loop
        await self.execution_loop()
    
    async def initialize_vm_states(self):
        """Initialize VM states from Azure"""
        try:
            # Get all VMs in resource group
            vms = self.azure_manager.compute_client.virtual_machines.list(
                self.config.azure.resource_group
            )
            
            for vm in vms:
                vm_state = VMState(
                    vm_name=vm.name,
                    current_size=vm.hardware_profile.vm_size,
                    target_size=None,
                    last_update_time=datetime.now(timezone.utc),
                    total_cost=0.0,
                    scaling_in_progress=False,
                    last_scaling_action=None,
                    scaling_history=[]
                )
                
                self.vm_states[vm.name] = vm_state
                logger.info(f"Initialized state for {vm.name} (size: {vm.hardware_profile.vm_size})")
        
        except Exception as e:
            logger.error(f"Failed to initialize VM states: {e}")
    
    def handle_scaling_decision(self, message: Message):
        """Handle scaling decision from decision agent"""
        try:
            payload = message.payload
            vm_name = payload.get('vm_name')
            decision = payload.get('decision')
            reasoning = payload.get('reasoning', '')
            
            if not vm_name or not decision:
                logger.warning("Invalid scaling decision message format")
                return
            
            if decision == "maintain":
                logger.debug(f"No action needed for {vm_name}")
                return
            
            # Queue scaling operation
            asyncio.create_task(self.execute_scaling_decision(vm_name, decision, reasoning))
            
        except Exception as e:
            logger.error(f"Error handling scaling decision: {e}")
    
    async def execute_scaling_decision(self, vm_name: str, decision: str, reasoning: str):
        """Execute a scaling decision"""
        try:
            logger.info(f"Executing scaling decision for {vm_name}: {decision}")
            
            # Get current VM state
            if vm_name not in self.vm_states:
                logger.error(f"Unknown VM: {vm_name}")
                await self.send_action_result(vm_name, decision, False, "Unknown VM")
                return
            
            vm_state = self.vm_states[vm_name]
            
            # Check if scaling is already in progress
            if vm_state.scaling_in_progress:
                logger.warning(f"Scaling already in progress for {vm_name}")
                await self.send_action_result(vm_name, decision, False, "Scaling already in progress")
                return
            
            # Determine target size
            current_size = vm_state.current_size
            target_size = None
            
            if decision == "scale_up":
                target_size = self._get_next_size_up(current_size)
            elif decision == "scale_down":
                target_size = self._get_next_size_down(current_size)
            
            if not target_size:
                error_msg = f"Cannot {decision} from {current_size} (no valid target size)"
                logger.warning(error_msg)
                await self.send_action_result(vm_name, decision, False, error_msg)
                return
            
            # Validate scaling operation
            is_valid, validation_message = await self.azure_manager.validate_scaling_operation(
                vm_name, target_size
            )
            
            if not is_valid:
                logger.warning(f"Scaling validation failed for {vm_name}: {validation_message}")
                await self.send_action_result(vm_name, decision, False, validation_message)
                return
            
            # Mark scaling in progress
            vm_state.scaling_in_progress = True
            vm_state.target_size = target_size
            
            # Generate operation ID
            operation_id = f"{vm_name}_{decision}_{int(time.time())}"
            
            # Execute scaling operation
            operation = await self.azure_manager.execute_scaling_operation(
                vm_name, target_size, operation_id
            )
            
            # Update statistics
            self._update_execution_stats(operation)
            
            # Update VM state
            if operation.status == 'completed':
                vm_state.current_size = target_size
                vm_state.last_scaling_action = decision
                vm_state.scaling_history.append({
                    'timestamp': operation.end_time.isoformat(),
                    'action': decision,
                    'from_size': operation.from_size,
                    'to_size': operation.to_size,
                    'duration_seconds': (operation.end_time - operation.start_time).total_seconds(),
                    'cost_impact': operation.cost_impact
                })
                
                # Keep only last 20 scaling operations per VM
                if len(vm_state.scaling_history) > 20:
                    vm_state.scaling_history = vm_state.scaling_history[-20:]
                
                logger.info(f"Successfully {decision} {vm_name}: {operation.from_size} -> {operation.to_size}")
                await self.send_action_result(
                    vm_name, 
                    f"{decision}: {operation.from_size} -> {operation.to_size}", 
                    True,
                    f"Operation completed in {(operation.end_time - operation.start_time).total_seconds():.1f}s"
                )
            else:
                logger.error(f"Failed to {decision} {vm_name}: {operation.error_message}")
                await self.send_action_result(vm_name, decision, False, operation.error_message or "Operation failed")
            
            # Clear scaling in progress
            vm_state.scaling_in_progress = False
            vm_state.target_size = None
            vm_state.last_update_time = datetime.now(timezone.utc)
            
        except Exception as e:
            logger.error(f"Error executing scaling decision for {vm_name}: {e}")
            
            # Ensure we clear the scaling in progress flag
            if vm_name in self.vm_states:
                self.vm_states[vm_name].scaling_in_progress = False
                self.vm_states[vm_name].target_size = None
            
            await self.send_action_result(vm_name, decision, False, f"Execution error: {str(e)}")
    
    def _get_next_size_up(self, current_size: str) -> Optional[str]:
        """Get next larger VM size"""
        size_progression = [
            "Standard_B1s", "Standard_B2s", "Standard_B4ms", 
            "Standard_D2s_v3", "Standard_D4s_v3"
        ]
        
        try:
            current_index = size_progression.index(current_size)
            return size_progression[current_index + 1] if current_index < len(size_progression) - 1 else None
        except ValueError:
            return "Standard_B2s"  # Default fallback
    
    def _get_next_size_down(self, current_size: str) -> Optional[str]:
        """Get next smaller VM size"""
        size_progression = [
            "Standard_B1s", "Standard_B2s", "Standard_B4ms", 
            "Standard_D2s_v3", "Standard_D4s_v3"
        ]
        
        try:
            current_index = size_progression.index(current_size)
            return size_progression[current_index - 1] if current_index > 0 else None
        except ValueError:
            return "Standard_B1s"  # Default fallback
    
    async def send_action_result(self, vm_name: str, action: str, success: bool, details: str):
        """Send action execution result via Kafka"""
        try:
            result_success = self.kafka_interface.send_action_result(vm_name, action, success, details)
            
            if result_success:
                logger.debug(f"Sent action result for {vm_name}: {action} - {'Success' if success else 'Failed'}")
            else:
                logger.error(f"Failed to send action result for {vm_name}")
        
        except Exception as e:
            logger.error(f"Error sending action result: {e}")
    
    async def cost_tracking_loop(self):
        """Track costs for all VMs"""
        while self.running:
            try:
                current_time = datetime.now(timezone.utc)
                
                for vm_name, vm_state in self.vm_states.items():
                    # Calculate time since last update
                    time_diff = current_time - vm_state.last_update_time
                    hours_elapsed = time_diff.total_seconds() / 3600
                    
                    if hours_elapsed > 0:
                        # Update cost
                        self.cost_tracker.update_vm_cost(vm_name, vm_state.current_size, hours_elapsed)
                        vm_state.total_cost = self.cost_tracker.get_vm_cost(vm_name)
                        vm_state.last_update_time = current_time
                
                # Log cost summary every hour
                if int(current_time.minute) == 0:  # Top of the hour
                    cost_summary = self.cost_tracker.get_cost_summary()
                    logger.info(f"Cost Summary - Total: ${cost_summary['total_cost']:.4f}")
                    for vm_name, cost in cost_summary['vm_costs'].items():
                        logger.info(f"  {vm_name}: ${cost:.4f}")
                
                # Update costs every 5 minutes
                await asyncio.sleep(300)
                
            except Exception as e:
                logger.error(f"Error in cost tracking loop: {e}")
                await asyncio.sleep(60)
    
    async def execution_loop(self):
        """Main execution loop"""
        while self.running:
            try:
                # Periodic status logging
                active_ops = self.azure_manager.get_active_operations()
                if active_ops:
                    logger.info(f"Active scaling operations: {[op.vm_name for op in active_ops]}")
                
                # Check for stuck operations (timeout after 15 minutes)
                current_time = datetime.now(timezone.utc)
                for op in active_ops:
                    if (current_time - op.start_time).total_seconds() > 900:  # 15 minutes
                        logger.warning(f"Scaling operation for {op.vm_name} appears stuck (15+ minutes)")
                
                await asyncio.sleep(60)  # Check every minute
                
            except Exception as e:
                logger.error(f"Error in execution loop: {e}")
                await asyncio.sleep(60)
    
    def _update_execution_stats(self, operation: ScalingOperation):
        """Update execution statistics"""
        self.execution_stats['total_operations'] += 1
        
        if operation.status == 'completed':
            self.execution_stats['successful_operations'] += 1
        else:
            self.execution_stats['failed_operations'] += 1
        
        self.execution_stats['total_cost_impact'] += operation.cost_impact
        
        # Update average operation time
        if operation.end_time:
            duration = (operation.end_time - operation.start_time).total_seconds()
            total_ops = self.execution_stats['total_operations']
            current_avg = self.execution_stats['average_operation_time']
            self.execution_stats['average_operation_time'] = (
                (current_avg * (total_ops - 1) + duration) / total_ops
            )
    
    def get_execution_statistics(self) -> Dict[str, Any]:
        """Get execution statistics"""
        return {
            **self.execution_stats,
            'cost_summary': self.cost_tracker.get_cost_summary(),
            'vm_states': {
                vm_name: {
                    'current_size': state.current_size,
                    'total_cost': state.total_cost,
                    'scaling_in_progress': state.scaling_in_progress,
                    'last_scaling_action': state.last_scaling_action,
                    'scaling_history_count': len(state.scaling_history)
                }
                for vm_name, state in self.vm_states.items()
            },
            'active_operations': len(self.azure_manager.get_active_operations()),
            'operation_history_count': len(self.azure_manager.get_scaling_history())
        }
    
    def stop(self):
        """Stop the executor agent"""
        logger.info("Stopping Executor Agent...")
        self.running = False

async def main():
    """Main function for running the executor agent"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('executor_agent.log'),
            logging.StreamHandler()
        ]
    )
    
    agent = ExecutorAgent()
    
    try:
        await agent.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        agent.stop()

if __name__ == "__main__":
    asyncio.run(main())