"""
Simple Azure Authentication Module
Windows 3.9.0 compatible Azure authentication without azure-identity
"""

try:
    from .simple_auth import (
        SimpleAzureCredential,
        SimpleAzureComputeClient,
        SimpleAzureMonitorClient,
        SimpleVM,
        SimpleMetricsResponse
    )
except ImportError:
    pass

__all__ = [
    'SimpleAzureCredential',
    'SimpleAzureComputeClient', 
    'SimpleAzureMonitorClient',
    'SimpleVM',
    'SimpleMetricsResponse'
]