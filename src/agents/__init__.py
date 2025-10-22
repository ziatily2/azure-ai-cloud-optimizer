"""
Azure Cloud Management System - Agents Package
Multi-agent system for intelligent Azure resource management
"""

from .monitoring_agent import MonitoringAgent
from .prediction_agent import PredictionAgent
from .decision_agent import DecisionAgent
from .executor_agent import ExecutorAgent

__all__ = [
    'MonitoringAgent',
    'PredictionAgent', 
    'DecisionAgent',
    'ExecutorAgent'
]

__version__ = "1.0.0"
__author__ = "Azure Cloud Management System"
__description__ = "AI-powered multi-agent system for Azure cloud resource management"