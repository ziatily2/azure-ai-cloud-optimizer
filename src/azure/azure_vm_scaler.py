#!/usr/bin/env python3
"""
Real Azure VM Scaler - Implements actual VM scaling using Azure REST API
Replaces simulated scaling with real Azure VM size changes
"""

import logging
import requests
import time
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

from src.config.basic_config import get_config
from src.config.simple_auth import SimpleAzureCredential

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VMSize(Enum):
    """Azure VM Size definitions with cost and specs"""
    STANDARD_B1S = ("Standard_B1s", 1, 1, 0.0145)  # vCPU, RAM(GB), Cost/hour USD
    STANDARD_B2S = ("Standard_B2s", 2, 4, 0.0416)
    STANDARD_B4MS = ("Standard_B4ms", 4, 16, 0.1664)
    STANDARD_B8MS = ("Standard_B8ms", 8, 32, 0.3328)
    STANDARD_D2S_V3 = ("Standard_D2s_v3", 2, 8, 0.096)
    STANDARD_D4S_V3 = ("Standard_D4s_v3", 4, 16, 0.192)
    STANDARD_D8S_V3 = ("Standard_D8s_v3", 8, 32, 0.384)

    def __init__(self, size_name: str, vcpus: int, ram_gb: int, cost_per_hour: float):
        self.size_name = size_name
        self.vcpus = vcpus
        self.ram_gb = ram_gb
        self.cost_per_hour = cost_per_hour

@dataclass
class ScalingAction:
    """Represents a VM scaling action"""
    vm_name: str
    from_size: VMSize
    to_size: VMSize
    timestamp: datetime
    reason: str
    estimated_cost_change: float
    success: bool = False
    error_message: str = ""
    operation_id: str = ""

@dataclass
class CostSavings:
    """Cost savings calculation"""
    previous_hourly_cost: float
    new_hourly_cost: float
    hourly_savings: float
    daily_savings: float
    monthly_savings: float
    percentage_change: float

class RealAzureVMScaler:
    """Real Azure VM Scaler using Azure REST API"""
    
    def __init__(self):
        self.config = get_config()
        self.credential = SimpleAzureCredential(
            tenant_id=self.config.azure.tenant_id,
            client_id=self.config.azure.client_id,
            client_secret=self.config.azure.client_secret
        )
        self.subscription_id = self.config.azure.subscription_id
        self.resource_group = self.config.azure.resource_group
        self.base_url = "https://management.azure.com"
        
        # Optimized scaling policies
        self.scaling_policies = {
            'max_scale_up_per_hour': 3,
            'max_scale_down_per_hour': 4,
            'cooldown_minutes': 10,
            'max_vm_size': VMSize.STANDARD_D8S_V3,
            'min_vm_size': VMSize.STANDARD_B1S,
            'cost_threshold_increase': 4.0,  # More flexible scaling
            'retry_attempts': 3,
            'retry_delay': 5
        }
        
        # Track scaling history
        self.scaling_history: List[ScalingAction] = []
        
        logger.info("Real Azure VM Scaler initialized")
    
    def get_current_vm_size(self, vm_name: str) -> str:
        """Get current VM size - compatibility method"""
        vm_size = self.get_vm_current_size(vm_name)
        if vm_size:
            return vm_size.size_name
        return "Standard_B2s"  # Default fallback
    
    def get_available_vm_sizes(self) -> List[str]:
        """Get list of available VM sizes"""
        return [vm_size.size_name for vm_size in VMSize]
    
    def _get_headers(self) -> Dict[str, str]:
        """Get headers with Azure access token"""
        token = self.credential.get_token()
        return {
            'Authorization': f'Bearer {token}',
            'Content-Type': 'application/json'
        }
    
    def get_vm_current_size(self, vm_name: str) -> Optional[VMSize]:
        """Get current VM size"""
        try:
            url = f"{self.base_url}/subscriptions/{self.subscription_id}/resourceGroups/{self.resource_group}/providers/Microsoft.Compute/virtualMachines/{vm_name}"
            params = {'api-version': '2023-03-01'}
            
            response = requests.get(url, headers=self._get_headers(), params=params)
            
            if response.status_code == 200:
                vm_data = response.json()
                current_size_name = vm_data['properties']['hardwareProfile']['vmSize']
                
                # Find matching VMSize enum
                for vm_size in VMSize:
                    if vm_size.size_name == current_size_name:
                        return vm_size
                
                logger.warning(f"Unknown VM size: {current_size_name}")
                return VMSize.STANDARD_B2S  # Default fallback
            else:
                logger.error(f"Failed to get VM size: {response.status_code} {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting VM size: {e}")
            return None
    
    def get_vm_power_state(self, vm_name: str) -> Optional[str]:
        """Get VM power state"""
        try:
            url = f"{self.base_url}/subscriptions/{self.subscription_id}/resourceGroups/{self.resource_group}/providers/Microsoft.Compute/virtualMachines/{vm_name}/instanceView"
            params = {'api-version': '2023-03-01'}
            
            response = requests.get(url, headers=self._get_headers(), params=params)
            
            if response.status_code == 200:
                instance_view = response.json()
                statuses = instance_view.get('statuses', [])
                
                for status in statuses:
                    if status.get('code', '').startswith('PowerState/'):
                        return status['displayStatus']
                        
                return "Unknown"
            else:
                logger.error(f"Failed to get VM power state: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Error getting VM power state: {e}")
            return None
    
    def resize_vm(self, vm_name: str, new_size: VMSize, reason: str) -> ScalingAction:
        """Resize VM to new size"""
        current_size = self.get_vm_current_size(vm_name)
        
        scaling_action = ScalingAction(
            vm_name=vm_name,
            from_size=current_size or VMSize.STANDARD_B2S,
            to_size=new_size,
            timestamp=datetime.utcnow(),
            reason=reason,
            estimated_cost_change=0.0
        )
        
        if not current_size:
            scaling_action.error_message = "Could not determine current VM size"
            return scaling_action
        
        if current_size == new_size:
            scaling_action.success = True
            scaling_action.error_message = "VM already at target size"
            return scaling_action
        
        # Calculate cost change
        scaling_action.estimated_cost_change = new_size.cost_per_hour - current_size.cost_per_hour
        
        # Check scaling policies
        policy_check = self._check_scaling_policies(scaling_action)
        if not policy_check[0]:
            scaling_action.error_message = policy_check[1]
            return scaling_action
        
        # Check VM power state
        power_state = self.get_vm_power_state(vm_name)
        if power_state != "VM running":
            scaling_action.error_message = f"VM must be running (current state: {power_state})"
            return scaling_action
        
        try:
            logger.info(f"Resizing {vm_name} from {current_size.size_name} to {new_size.size_name}")
            
            # Perform the resize operation
            url = f"{self.base_url}/subscriptions/{self.subscription_id}/resourceGroups/{self.resource_group}/providers/Microsoft.Compute/virtualMachines/{vm_name}"
            params = {'api-version': '2023-03-01'}
            
            # Prepare the update payload
            payload = {
                'properties': {
                    'hardwareProfile': {
                        'vmSize': new_size.size_name
                    }
                }
            }
            
            # Make the API call
            response = requests.patch(url, headers=self._get_headers(), params=params, json=payload)
            
            if response.status_code == 200:
                operation_data = response.json()
                scaling_action.operation_id = operation_data.get('name', 'unknown')
                
                # Wait for operation to start
                time.sleep(5)
                
                # Check operation status
                success = self._wait_for_resize_completion(vm_name, scaling_action.operation_id)
                scaling_action.success = success
                
                if success:
                    logger.info(f"✅ Successfully resized {vm_name} to {new_size.size_name}")
                    self._record_scaling_action(scaling_action)
                else:
                    scaling_action.error_message = "Resize operation timed out or failed"
                    logger.error(f"❌ Failed to resize {vm_name}")
                    
            elif response.status_code == 202:
                # Accepted - operation is running
                scaling_action.operation_id = response.headers.get('Azure-AsyncOperation', 'unknown')
                
                # Wait for completion
                success = self._wait_for_resize_completion(vm_name, scaling_action.operation_id)
                scaling_action.success = success
                
                if success:
                    logger.info(f"✅ Successfully resized {vm_name} to {new_size.size_name}")
                    self._record_scaling_action(scaling_action)
                else:
                    scaling_action.error_message = "Resize operation failed or timed out"
                    logger.error(f"❌ Failed to resize {vm_name}")
                    
            else:
                scaling_action.error_message = f"API error: {response.status_code} {response.text}"
                logger.error(f"Failed to resize VM: {response.status_code} {response.text}")
            
            return scaling_action
            
        except Exception as e:
            scaling_action.error_message = f"Exception during resize: {str(e)}"
            logger.error(f"Error resizing VM: {e}")
            return scaling_action
    
    def _wait_for_resize_completion(self, vm_name: str, operation_id: str, timeout_minutes: int = 10) -> bool:
        """Wait for resize operation to complete"""
        timeout_time = datetime.utcnow() + timedelta(minutes=timeout_minutes)
        
        while datetime.utcnow() < timeout_time:
            try:
                # Check VM status
                current_size = self.get_vm_current_size(vm_name)
                power_state = self.get_vm_power_state(vm_name)
                
                logger.info(f"Checking resize status: {vm_name} - Size: {current_size.size_name if current_size else 'Unknown'}, State: {power_state}")
                
                if power_state == "VM running":
                    logger.info("✅ VM resize completed successfully")
                    return True
                elif power_state in ["VM updating", "VM starting"]:
                    logger.info("⏳ VM resize in progress...")
                    time.sleep(30)
                    continue
                else:
                    logger.warning(f"Unexpected VM state during resize: {power_state}")
                    time.sleep(30)
                    continue
                    
            except Exception as e:
                logger.error(f"Error checking resize status: {e}")
                time.sleep(30)
        
        logger.error("Resize operation timed out")
        return False
    
    def _check_scaling_policies(self, action: ScalingAction) -> Tuple[bool, str]:
        """Check if scaling action violates policies"""
        
        # Check cooldown period
        recent_actions = [a for a in self.scaling_history 
                         if a.vm_name == action.vm_name and 
                         a.timestamp > datetime.utcnow() - timedelta(minutes=self.scaling_policies['cooldown_minutes'])]
        
        if recent_actions:
            return False, f"Cooldown period active. Last action: {recent_actions[-1].timestamp}"
        
        # Check hourly scaling limits
        hour_ago = datetime.utcnow() - timedelta(hours=1)
        recent_scale_ups = len([a for a in self.scaling_history 
                               if a.vm_name == action.vm_name and 
                               a.timestamp > hour_ago and 
                               a.to_size.cost_per_hour > a.from_size.cost_per_hour])
        
        recent_scale_downs = len([a for a in self.scaling_history 
                                 if a.vm_name == action.vm_name and 
                                 a.timestamp > hour_ago and 
                                 a.to_size.cost_per_hour < a.from_size.cost_per_hour])
        
        if action.to_size.cost_per_hour > action.from_size.cost_per_hour:
            if recent_scale_ups >= self.scaling_policies['max_scale_up_per_hour']:
                return False, f"Scale-up limit reached: {recent_scale_ups}/hour"
        else:
            if recent_scale_downs >= self.scaling_policies['max_scale_down_per_hour']:
                return False, f"Scale-down limit reached: {recent_scale_downs}/hour"
        
        # Check size limits
        if action.to_size.cost_per_hour > self.scaling_policies['max_vm_size'].cost_per_hour:
            return False, f"Target size exceeds maximum allowed: {self.scaling_policies['max_vm_size'].size_name}"
        
        if action.to_size.cost_per_hour < self.scaling_policies['min_vm_size'].cost_per_hour:
            return False, f"Target size below minimum allowed: {self.scaling_policies['min_vm_size'].size_name}"
        
        # Check cost increase threshold
        cost_multiplier = action.to_size.cost_per_hour / action.from_size.cost_per_hour
        if cost_multiplier > self.scaling_policies['cost_threshold_increase']:
            return False, f"Cost increase too large: {cost_multiplier:.1f}x (max: {self.scaling_policies['cost_threshold_increase']}x)"
        
        return True, "Policy check passed"
    
    def _record_scaling_action(self, action: ScalingAction):
        """Record scaling action in history"""
        self.scaling_history.append(action)
        
        # Keep only last 100 actions
        if len(self.scaling_history) > 100:
            self.scaling_history = self.scaling_history[-100:]
        
        # Log cost impact
        if action.success:
            savings = self.calculate_cost_savings(action.from_size, action.to_size)
            logger.info(f"💰 Cost impact: {savings.hourly_savings:+.4f} $/hour ({savings.percentage_change:+.1f}%)")
    
    def scale_up(self, vm_name: str, reason: str = "High resource usage") -> ScalingAction:
        """Scale up VM to next size tier"""
        current_size = self.get_vm_current_size(vm_name)
        if not current_size:
            return ScalingAction(vm_name, VMSize.STANDARD_B2S, VMSize.STANDARD_B2S, 
                               datetime.utcnow(), reason, 0.0, False, "Could not determine current size")
        
        # Determine next size up
        scale_up_map = {
            VMSize.STANDARD_B1S: VMSize.STANDARD_B2S,
            VMSize.STANDARD_B2S: VMSize.STANDARD_B4MS,
            VMSize.STANDARD_B4MS: VMSize.STANDARD_B8MS,
            VMSize.STANDARD_B8MS: VMSize.STANDARD_D2S_V3,
            VMSize.STANDARD_D2S_V3: VMSize.STANDARD_D4S_V3,
            VMSize.STANDARD_D4S_V3: VMSize.STANDARD_D8S_V3,
        }
        
        target_size = scale_up_map.get(current_size, current_size)
        if target_size == current_size:
            return ScalingAction(vm_name, current_size, current_size, 
                               datetime.utcnow(), reason, 0.0, False, "Already at maximum size")
        
        return self.resize_vm(vm_name, target_size, reason)
    
    def scale_down(self, vm_name: str, reason: str = "Low resource usage") -> ScalingAction:
        """Scale down VM to smaller size tier"""
        current_size = self.get_vm_current_size(vm_name)
        if not current_size:
            return ScalingAction(vm_name, VMSize.STANDARD_B2S, VMSize.STANDARD_B2S, 
                               datetime.utcnow(), reason, 0.0, False, "Could not determine current size")
        
        # Determine next size down
        scale_down_map = {
            VMSize.STANDARD_D8S_V3: VMSize.STANDARD_D4S_V3,
            VMSize.STANDARD_D4S_V3: VMSize.STANDARD_D2S_V3,
            VMSize.STANDARD_D2S_V3: VMSize.STANDARD_B8MS,
            VMSize.STANDARD_B8MS: VMSize.STANDARD_B4MS,
            VMSize.STANDARD_B4MS: VMSize.STANDARD_B2S,
            VMSize.STANDARD_B2S: VMSize.STANDARD_B1S,
        }
        
        target_size = scale_down_map.get(current_size, current_size)
        if target_size == current_size:
            return ScalingAction(vm_name, current_size, current_size, 
                               datetime.utcnow(), reason, 0.0, False, "Already at minimum size")
        
        return self.resize_vm(vm_name, target_size, reason)
    
    def calculate_cost_savings(self, from_size: VMSize, to_size: VMSize) -> CostSavings:
        """Calculate cost savings from size change"""
        hourly_savings = from_size.cost_per_hour - to_size.cost_per_hour
        daily_savings = hourly_savings * 24
        monthly_savings = hourly_savings * 24 * 30
        
        percentage_change = ((to_size.cost_per_hour - from_size.cost_per_hour) / 
                           from_size.cost_per_hour * 100) if from_size.cost_per_hour > 0 else 0
        
        return CostSavings(
            previous_hourly_cost=from_size.cost_per_hour,
            new_hourly_cost=to_size.cost_per_hour,
            hourly_savings=hourly_savings,
            daily_savings=daily_savings,
            monthly_savings=monthly_savings,
            percentage_change=percentage_change
        )
    
    def get_scaling_history(self, vm_name: str = None, hours: int = 24) -> List[ScalingAction]:
        """Get recent scaling history"""
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        history = [action for action in self.scaling_history 
                  if action.timestamp > cutoff_time]
        
        if vm_name:
            history = [action for action in history if action.vm_name == vm_name]
        
        return sorted(history, key=lambda x: x.timestamp, reverse=True)
    
    def get_cost_savings_summary(self, vm_name: str = None, days: int = 7) -> Dict:
        """Get cost savings summary"""
        cutoff_time = datetime.utcnow() - timedelta(days=days)
        
        relevant_actions = [action for action in self.scaling_history 
                          if action.timestamp > cutoff_time and action.success]
        
        if vm_name:
            relevant_actions = [action for action in relevant_actions if action.vm_name == vm_name]
        
        total_hourly_savings = sum(action.estimated_cost_change for action in relevant_actions)
        total_daily_savings = total_hourly_savings * 24
        total_period_savings = total_hourly_savings * 24 * days
        
        return {
            'period_days': days,
            'total_scaling_actions': len(relevant_actions),
            'successful_actions': len([a for a in relevant_actions if a.success]),
            'total_hourly_savings': total_hourly_savings,
            'total_daily_savings': total_daily_savings,
            'total_period_savings': total_period_savings,
            'scale_up_actions': len([a for a in relevant_actions if a.estimated_cost_change > 0]),
            'scale_down_actions': len([a for a in relevant_actions if a.estimated_cost_change < 0])
        }

# Global scaler instance
azure_scaler: Optional[RealAzureVMScaler] = None

def get_azure_scaler() -> RealAzureVMScaler:
    """Get global Azure scaler instance"""
    global azure_scaler
    if azure_scaler is None:
        azure_scaler = RealAzureVMScaler()
    return azure_scaler

# Alias for compatibility
AzureVMScaler = RealAzureVMScaler

if __name__ == "__main__":
    # Test the Azure VM scaler
    scaler = get_azure_scaler()
    
    print("=== REAL AZURE VM SCALER TEST ===")
    
    # Test VM from config
    config = get_config()
    vm_name = config.azure.monitor_vm_name
    
    print(f"Testing with VM: {vm_name}")
    
    # Get current VM information
    current_size = scaler.get_vm_current_size(vm_name)
    power_state = scaler.get_vm_power_state(vm_name)
    
    print(f"Current size: {current_size.size_name if current_size else 'Unknown'}")
    print(f"Power state: {power_state}")
    print(f"Hourly cost: ${current_size.cost_per_hour if current_size else 0:.4f}")
    
    # Show scaling options
    if current_size:
        print(f"\nScaling options from {current_size.size_name}:")
        print(f"Scale up cost impact: +${VMSize.STANDARD_B4MS.cost_per_hour - current_size.cost_per_hour:.4f}/hour")
        print(f"Scale down cost impact: ${VMSize.STANDARD_B1S.cost_per_hour - current_size.cost_per_hour:.4f}/hour")
    
    # Show recent scaling history
    history = scaler.get_scaling_history(vm_name, hours=24)
    if history:
        print(f"\nRecent scaling actions ({len(history)}):")
        for action in history[:5]:
            status = "✅" if action.success else "❌"
            print(f"  {status} {action.timestamp.strftime('%H:%M')} - {action.from_size.size_name} → {action.to_size.size_name}")
    
    # Show cost savings summary
    savings = scaler.get_cost_savings_summary(vm_name, days=7)
    print(f"\n7-day cost impact summary:")
    print(f"  Total actions: {savings['total_scaling_actions']}")
    print(f"  Hourly savings: ${savings['total_hourly_savings']:.4f}")
    print(f"  Weekly savings: ${savings['total_period_savings']:.2f}")