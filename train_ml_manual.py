#!/usr/bin/env python3
"""
Manual ML Training Triggers
Interactive script to manually trigger ML training and see progress
"""

import sys
import os
sys.path.append('.')

import numpy as np
from datetime import datetime, timedelta
import time
import random

def generate_realistic_data(num_points=100, pattern='normal'):
    """Generate realistic training data with different patterns"""
    print(f"\n[GENERATOR] Creating {num_points} data points with '{pattern}' pattern...")
    
    data = []
    base_time = datetime.now() - timedelta(hours=num_points)
    
    for i in range(num_points):
        timestamp = base_time + timedelta(hours=i)
        hour = timestamp.hour
        day_of_week = timestamp.weekday()
        
        if pattern == 'normal':
            # Normal daily pattern
            base_cpu = 30 + 25 * np.sin(2 * np.pi * i / 24)
            base_memory = 40 + 20 * np.cos(2 * np.pi * i / 24)
        elif pattern == 'spike':
            # Spike pattern - sudden increases
            base_cpu = 30 + (50 if i % 20 < 3 else 10) + 10 * np.sin(2 * np.pi * i / 24)
            base_memory = 40 + (30 if i % 15 < 2 else 5) + 10 * np.cos(2 * np.pi * i / 24)
        elif pattern == 'weekend':
            # Weekend pattern - lower usage on weekends
            weekend_factor = 0.5 if day_of_week >= 5 else 1.0
            base_cpu = (30 + 25 * np.sin(2 * np.pi * i / 24)) * weekend_factor
            base_memory = (40 + 20 * np.cos(2 * np.pi * i / 24)) * weekend_factor
        else:
            # Random pattern
            base_cpu = random.uniform(20, 80)
            base_memory = random.uniform(30, 75)
        
        # Add business hours effect
        business_boost = 15 if 9 <= hour <= 17 and day_of_week < 5 else 0
        
        cpu = max(5, min(95, base_cpu + business_boost + np.random.normal(0, 8)))
        memory = max(10, min(90, base_memory + business_boost * 0.6 + np.random.normal(0, 5)))
        
        metrics = {
            'cpu_usage': round(cpu, 2),
            'memory_usage': round(memory, 2),
            'disk_read_bytes': max(0, int(np.random.normal(1200000, 400000))),
            'disk_write_bytes': max(0, int(np.random.normal(600000, 200000))),
            'network_in_bytes': max(0, int(cpu * 20000 + np.random.normal(0, 100000))),
            'network_out_bytes': max(0, int(memory * 15000 + np.random.normal(0, 80000)))
        }
        data.append(metrics)
        
        # Show progress every 20 points
        if (i + 1) % 20 == 0:
            print(f"[GENERATOR] Generated {i+1}/{num_points} data points...")
    
    print(f"[GENERATOR] Completed generating {len(data)} data points")
    return data

def manual_training_session():
    """Interactive manual training session"""
    print("="*70)
    print("MANUAL ML TRAINING SESSION")
    print("="*70)
    
    try:
        from src.ml.ml_engine import get_predictor
        predictor = get_predictor()
        
        while True:
            print("\nSelect training option:")
            print("1. Train with normal daily pattern (50 points)")
            print("2. Train with spike pattern (40 points)")
            print("3. Train with weekend pattern (70 points)")
            print("4. Train with random pattern (30 points)")
            print("5. Force manual training (current data)")
            print("6. Show current model status")
            print("7. Make test prediction")
            print("8. Clear training data")
            print("9. Exit")
            
            choice = input("\nEnter choice (1-9): ").strip()
            
            if choice == '1':
                data = generate_realistic_data(50, 'normal')
                train_with_data(predictor, data)
            elif choice == '2':
                data = generate_realistic_data(40, 'spike')
                train_with_data(predictor, data)
            elif choice == '3':
                data = generate_realistic_data(70, 'weekend')
                train_with_data(predictor, data)
            elif choice == '4':
                data = generate_realistic_data(30, 'random')
                train_with_data(predictor, data)
            elif choice == '5':
                print("\n[MANUAL] Forcing manual training...")
                if len(predictor.historical_data) >= 10:
                    predictor._train_model()
                else:
                    print("[MANUAL] Need at least 10 data points for training")
            elif choice == '6':
                show_model_status(predictor)
            elif choice == '7':
                make_test_prediction(predictor)
            elif choice == '8':
                predictor.historical_data.clear()
                predictor.is_trained = False
                print("[CLEAR] Training data cleared, model reset")
            elif choice == '9':
                print("Exiting manual training session...")
                break
            else:
                print("Invalid choice. Please try again.")
                
    except Exception as e:
        print(f"Error in manual training session: {e}")
        import traceback
        traceback.print_exc()

def train_with_data(predictor, data):
    """Train predictor with given data and show progress"""
    print(f"\n[TRAINING] Adding {len(data)} data points to predictor...")
    
    start_time = time.time()
    for i, metrics in enumerate(data):
        predictor.add_metrics(metrics)
        
        # Small delay to see real-time progress
        time.sleep(0.01)
        
        # Show progress every 10 points
        if (i + 1) % 10 == 0:
            elapsed = time.time() - start_time
            rate = (i + 1) / elapsed
            print(f"[PROGRESS] {i+1}/{len(data)} points added ({rate:.1f} points/sec)")
    
    total_time = time.time() - start_time
    print(f"[COMPLETED] Added all {len(data)} points in {total_time:.2f} seconds")

def show_model_status(predictor):
    """Show current model status"""
    print("\n" + "="*50)
    print("CURRENT MODEL STATUS")
    print("="*50)
    print(f"Training Data Points: {len(predictor.historical_data)}")
    print(f"Model Trained: {'YES' if predictor.is_trained else 'NO'}")
    
    if len(predictor.historical_data) > 0:
        recent_data = predictor.historical_data[-5:]  # Last 5 points
        print(f"\nRecent Data (last 5 points):")
        for i, point in enumerate(recent_data, 1):
            print(f"  {i}. CPU: {point[0]:.1f}%, Memory: {point[1]:.1f}%")
    
    if predictor.is_trained:
        print(f"\nModel Type: Random Forest Regressor")
        print(f"Features: 8 (CPU, Memory, Disk I/O, Network I/O, Time)")
        if hasattr(predictor.model, 'n_estimators'):
            print(f"Estimators: {predictor.model.n_estimators}")
    
    print("="*50)

def make_test_prediction(predictor):
    """Make a test prediction"""
    print("\n[PREDICTION] Making test prediction...")
    
    if not predictor.is_trained:
        print("[PREDICTION] Model not trained yet. Train first!")
        return
    
    # Generate test scenario
    scenarios = {
        '1': {'name': 'Low Load', 'cpu': 25, 'memory': 35},
        '2': {'name': 'Normal Load', 'cpu': 55, 'memory': 60},
        '3': {'name': 'High Load', 'cpu': 80, 'memory': 75},
        '4': {'name': 'Critical Load', 'cpu': 95, 'memory': 90},
        '5': {'name': 'Custom', 'cpu': None, 'memory': None}
    }
    
    print("\nSelect test scenario:")
    for key, scenario in scenarios.items():
        if scenario['cpu'] is not None:
            print(f"{key}. {scenario['name']} (CPU: {scenario['cpu']}%, Memory: {scenario['memory']}%)")
        else:
            print(f"{key}. {scenario['name']} (Enter your own values)")
    
    choice = input("Enter choice (1-5): ").strip()
    
    if choice in scenarios:
        if choice == '5':
            try:
                cpu = float(input("Enter CPU usage (0-100): "))
                memory = float(input("Enter Memory usage (0-100): "))
            except ValueError:
                print("Invalid input. Using default values.")
                cpu, memory = 50, 60
        else:
            cpu = scenarios[choice]['cpu']
            memory = scenarios[choice]['memory']
        
        test_metrics = {
            'cpu_usage': cpu,
            'memory_usage': memory,
            'disk_read_bytes': 1000000,
            'disk_write_bytes': 500000,
            'network_in_bytes': cpu * 20000,
            'network_out_bytes': memory * 15000
        }
        
        print(f"\n[PREDICTION] Testing with CPU: {cpu}%, Memory: {memory}%")
        
        result = predictor.predict(test_metrics)
        
        print(f"\n" + "="*50)
        print(f"PREDICTION RESULTS")
        print(f"="*50)
        print(f"Input:  CPU {cpu:.1f}%, Memory {memory:.1f}%")
        print(f"Predicted CPU:    {result.predicted_cpu:.1f}%")
        print(f"Predicted Memory: {result.predicted_memory:.1f}%")
        print(f"Confidence:       {result.confidence:.2f}")
        print(f"Risk Level:       {result.risk_level}")
        print(f"\nRecommendations:")
        for i, rec in enumerate(result.recommendations, 1):
            print(f"  {i}. {rec}")
        print(f"="*50)
    else:
        print("Invalid choice.")

def quick_demo():
    """Quick demo of training progress"""
    print("="*70)
    print("QUICK ML TRAINING DEMO")
    print("="*70)
    
    try:
        from src.ml.ml_engine import get_predictor
        predictor = get_predictor()
        
        # Clear any existing data for clean demo
        predictor.historical_data.clear()
        predictor.is_trained = False
        
        print("\n[DEMO] Starting quick training demo...")
        print("[DEMO] Generating realistic data and training in real-time")
        print("[DEMO] Watch the training progress output!\n")
        
        # Generate data and add it gradually
        data = generate_realistic_data(35, 'normal')
        
        print("\n[DEMO] Adding data points one by one...")
        for i, metrics in enumerate(data):
            predictor.add_metrics(metrics)
            
            # Add delay to see real-time progress
            time.sleep(0.05)
            
            # Show major milestones
            if len(predictor.historical_data) in [10, 20, 30]:
                print(f"\n[MILESTONE] Reached {len(predictor.historical_data)} data points!")
        
        print("\n[DEMO] Training complete! Making final prediction...")
        
        # Make a prediction
        test_metrics = {
            'cpu_usage': 70,
            'memory_usage': 65,
            'disk_read_bytes': 1200000,
            'disk_write_bytes': 600000,
            'network_in_bytes': 1400000,
            'network_out_bytes': 975000
        }
        
        result = predictor.predict(test_metrics)
        
        print(f"\n" + "="*50)
        print(f"FINAL DEMO PREDICTION")
        print(f"="*50)
        print(f"Predicted CPU:    {result.predicted_cpu:.1f}%")
        print(f"Predicted Memory: {result.predicted_memory:.1f}%")
        print(f"Risk Level:       {result.risk_level}")
        print(f"="*50)
        
    except Exception as e:
        print(f"Demo error: {e}")

def main():
    """Main function"""
    if len(sys.argv) > 1 and sys.argv[1] == 'demo':
        quick_demo()
    else:
        manual_training_session()

if __name__ == "__main__":
    main()