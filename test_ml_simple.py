#!/usr/bin/env python3
"""
Simple ML Training Test - Basic functionality test
"""

import sys
import os
sys.path.append('.')

import numpy as np
from datetime import datetime, timedelta
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def generate_test_data(num_points=100):
    """Generate simple test data"""
    logger.info(f"Generating {num_points} test data points...")
    
    data = []
    for i in range(num_points):
        timestamp = datetime.now() - timedelta(hours=num_points-i)
        
        # Simple sinusoidal pattern with noise
        cpu = 50 + 20 * np.sin(i * 0.1) + np.random.normal(0, 5)
        memory = 60 + 15 * np.cos(i * 0.1) + np.random.normal(0, 3)
        
        metrics = {
            'cpu_usage': max(10, min(90, cpu)),
            'memory_usage': max(15, min(85, memory)),
            'disk_read_bytes': int(np.random.normal(1000000, 200000)),
            'disk_write_bytes': int(np.random.normal(500000, 100000)),
            'network_in_bytes': int(np.random.normal(2000000, 400000)),
            'network_out_bytes': int(np.random.normal(1500000, 300000))
        }
        data.append(metrics)
    
    logger.info(f"Generated {len(data)} test data points")
    return data

def test_simple_predictor():
    """Test simple ML predictor"""
    logger.info("=== Testing Simple ML Predictor ===")
    
    try:
        from src.ml.ml_engine import get_predictor
        predictor = get_predictor()
        
        # Generate and add training data
        training_data = generate_test_data(50)
        
        logger.info("Adding training data...")
        for i, metrics in enumerate(training_data):
            predictor.add_metrics(metrics)
            if (i + 1) % 10 == 0:
                logger.info(f"Added {i+1}/{len(training_data)} metrics")
        
        # Test prediction
        test_metrics = {
            'cpu_usage': 65.0,
            'memory_usage': 70.0,
            'disk_read_bytes': 1000000,
            'disk_write_bytes': 500000,
            'network_in_bytes': 2000000,
            'network_out_bytes': 1500000
        }
        
        logger.info("Making prediction...")
        result = predictor.predict(test_metrics)
        
        logger.info("PREDICTION RESULTS:")
        logger.info(f"  CPU: {result.predicted_cpu:.1f}%")
        logger.info(f"  Memory: {result.predicted_memory:.1f}%")
        logger.info(f"  Confidence: {result.confidence:.2f}")
        logger.info(f"  Risk: {result.risk_level}")
        
        return True
        
    except Exception as e:
        logger.error(f"Simple predictor test failed: {e}")
        import traceback
        traceback.print_exc()
        return False

def main():
    print("=" * 60)
    print("ML TRAINING TEST")
    print("=" * 60)
    
    success = test_simple_predictor()
    
    print("\n" + "=" * 60)
    if success:
        print("SUCCESS: ML training is working!")
        print("Ready to add progress monitoring and triggers.")
    else:
        print("FAILED: Need to fix ML training issues.")
    print("=" * 60)

if __name__ == "__main__":
    main()