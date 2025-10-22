#!/usr/bin/env python3
"""
Simple ML Predictor for Azure VM Management
Focused on essential resource prediction for thesis demonstration
"""

import logging
from datetime import datetime, timedelta
from typing import Dict, Optional
from dataclasses import dataclass
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.preprocessing import StandardScaler
import joblib
import os

from src.config.basic_config import get_config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class SimplePrediction:
    """Simple prediction result"""
    predicted_cpu: float
    predicted_memory: float
    confidence: float
    risk_level: str
    recommendations: list

class SimplePredictor:
    """Simple ML predictor for VM resource management"""
    
    def __init__(self):
        self.config = get_config()
        self.model = RandomForestRegressor(n_estimators=50, random_state=42)
        self.scaler = StandardScaler()
        self.is_trained = False
        self.historical_data = []
        
        # Try to load existing model
        self._load_model()
        
        logger.info("Simple ML Predictor initialized")
    
    def add_metrics(self, metrics: Dict[str, float]):
        """Add metrics to historical data for training"""
        if not metrics or 'cpu_usage' not in metrics:
            return
        
        # Create feature vector
        features = [
            metrics.get('cpu_usage', 0),
            metrics.get('memory_usage', 0),
            metrics.get('disk_read_bytes', 0) / 1000000,  # Convert to MB
            metrics.get('disk_write_bytes', 0) / 1000000,
            metrics.get('network_in_bytes', 0) / 1000000,
            metrics.get('network_out_bytes', 0) / 1000000,
            datetime.now().hour,  # Time of day
            datetime.now().weekday()  # Day of week
        ]
        
        self.historical_data.append(features)
        
        # Show progress for data collection
        data_count = len(self.historical_data)
        if data_count % 5 == 0:
            print(f"[DATA] Collected {data_count} data points (CPU: {metrics.get('cpu_usage', 0):.1f}%, Memory: {metrics.get('memory_usage', 0):.1f}%)")
        
        # Keep only last 100 data points
        if len(self.historical_data) > 100:
            self.historical_data.pop(0)
            if data_count == 100:
                print(f"[DATA] Reached maximum data points (100), starting to rotate old data")
        
        # Auto-train when we have enough data
        if len(self.historical_data) >= 20 and len(self.historical_data) % 10 == 0:
            print(f"[AUTO-TRAIN] Triggering automatic training with {data_count} data points...")
            self._train_model()
    
    def _train_model(self):
        """Train the prediction model with progress output"""
        try:
            if len(self.historical_data) < 10:
                return
            
            print(f"\n[TRAINING] Starting ML model training...")
            print(f"[TRAINING] Data points available: {len(self.historical_data)}")
            
            # Prepare training data
            X = np.array(self.historical_data[:-2])  # Features
            y_cpu = np.array([row[0] for row in self.historical_data[2:]])  # Predict CPU 2 steps ahead
            y_memory = np.array([row[1] for row in self.historical_data[2:]])  # Predict Memory 2 steps ahead
            
            if len(X) < 5:
                print("[TRAINING] Insufficient data for training (need at least 5 samples)")
                return
            
            print(f"[TRAINING] Preparing {len(X)} samples for training...")
            
            # Scale features
            print("[TRAINING] Scaling features...")
            X_scaled = self.scaler.fit_transform(X)
            
            # Train model for CPU prediction
            print("[TRAINING] Training Random Forest model...")
            y_combined = np.column_stack([y_cpu, y_memory])
            self.model.fit(X_scaled, y_combined)
            
            # Calculate training accuracy
            try:
                y_pred = self.model.predict(X_scaled)
                from sklearn.metrics import mean_absolute_error, r2_score
                mae = mean_absolute_error(y_combined, y_pred)
                r2 = r2_score(y_combined, y_pred)
                
                print(f"[TRAINING] Training completed successfully!")
                print(f"[TRAINING] Model Performance:")
                print(f"[TRAINING]   - Mean Absolute Error: {mae:.2f}")
                print(f"[TRAINING]   - R2 Score: {r2:.3f}")
                print(f"[TRAINING]   - Training samples: {len(X)}")
                
                # Feature importance
                if hasattr(self.model, 'feature_importances_'):
                    feature_names = ['CPU', 'Memory', 'Disk_Read', 'Disk_Write', 'Net_In', 'Net_Out', 'Hour', 'Day']
                    importance_pairs = list(zip(feature_names, self.model.feature_importances_))
                    importance_pairs.sort(key=lambda x: x[1], reverse=True)
                    
                    print(f"[TRAINING] Top 3 Important Features:")
                    for i, (feature, importance) in enumerate(importance_pairs[:3]):
                        print(f"[TRAINING]   {i+1}. {feature}: {importance:.3f}")
                        
            except Exception as perf_e:
                logger.warning(f"Could not calculate performance metrics: {perf_e}")
            
            self.is_trained = True
            self._save_model()
            
            print(f"[TRAINING] Model saved successfully!")
            logger.info(f"Model trained with {len(X)} data points")
            
        except Exception as e:
            print(f"[TRAINING] ERROR: {e}")
            logger.error(f"Error training model: {e}")
    
    def predict(self, current_metrics: Dict[str, float]) -> SimplePrediction:
        """Make prediction based on current metrics"""
        try:
            if not self.is_trained:
                return self._fallback_prediction(current_metrics)
            
            # Create feature vector
            features = np.array([[
                current_metrics.get('cpu_usage', 0),
                current_metrics.get('memory_usage', 0),
                current_metrics.get('disk_read_bytes', 0) / 1000000,
                current_metrics.get('disk_write_bytes', 0) / 1000000,
                current_metrics.get('network_in_bytes', 0) / 1000000,
                current_metrics.get('network_out_bytes', 0) / 1000000,
                datetime.now().hour,
                datetime.now().weekday()
            ]])
            
            # Scale and predict
            features_scaled = self.scaler.transform(features)
            prediction = self.model.predict(features_scaled)[0]
            
            predicted_cpu = max(0, min(100, prediction[0]))
            predicted_memory = max(0, min(100, prediction[1]))
            
            # Calculate confidence based on prediction stability
            confidence = self._calculate_confidence(predicted_cpu, predicted_memory, current_metrics)
            
            # Assess risk level
            risk_level = self._assess_risk(predicted_cpu, predicted_memory)
            
            # Generate recommendations
            recommendations = self._generate_recommendations(predicted_cpu, predicted_memory, current_metrics)
            
            return SimplePrediction(
                predicted_cpu=predicted_cpu,
                predicted_memory=predicted_memory,
                confidence=confidence,
                risk_level=risk_level,
                recommendations=recommendations
            )
            
        except Exception as e:
            logger.error(f"Error making prediction: {e}")
            return self._fallback_prediction(current_metrics)
    
    def _fallback_prediction(self, current_metrics: Dict[str, float]) -> SimplePrediction:
        """Fallback prediction when model is not trained"""
        cpu = current_metrics.get('cpu_usage', 50)
        memory = current_metrics.get('memory_usage', 50)
        
        # Simple trend-based prediction
        predicted_cpu = cpu * 1.1  # Assume 10% increase
        predicted_memory = memory * 1.05  # Assume 5% increase
        
        return SimplePrediction(
            predicted_cpu=min(100, predicted_cpu),
            predicted_memory=min(100, predicted_memory),
            confidence=0.5,
            risk_level=self._assess_risk(predicted_cpu, predicted_memory),
            recommendations=["Model training in progress for better predictions"]
        )
    
    def _calculate_confidence(self, pred_cpu: float, pred_memory: float, current: Dict[str, float]) -> float:
        """Calculate prediction confidence"""
        current_cpu = current.get('cpu_usage', 50)
        current_memory = current.get('memory_usage', 50)
        
        # Lower confidence for large changes
        cpu_change = abs(pred_cpu - current_cpu)
        memory_change = abs(pred_memory - current_memory)
        
        # Base confidence decreases with prediction change
        confidence = 0.9 - (cpu_change + memory_change) / 200
        
        return max(0.3, min(0.95, confidence))
    
    def _assess_risk(self, cpu: float, memory: float) -> str:
        """Assess risk level based on predictions"""
        max_usage = max(cpu, memory)
        
        if max_usage > 85:
            return "HIGH"
        elif max_usage > 65:
            return "MEDIUM"
        else:
            return "LOW"
    
    def _generate_recommendations(self, pred_cpu: float, pred_memory: float, current: Dict[str, float]) -> list:
        """Generate actionable recommendations"""
        recommendations = []
        
        if pred_cpu > 80:
            recommendations.append("Scale up VM or optimize CPU-intensive processes")
        elif pred_cpu < 20:
            recommendations.append("Consider scaling down VM to reduce costs")
        
        if pred_memory > 80:
            recommendations.append("Increase memory allocation or investigate memory leaks")
        
        if pred_cpu > 70 and pred_memory > 70:
            recommendations.append("VM approaching capacity limits - plan scaling action")
        
        if not recommendations:
            recommendations.append("VM operating within normal parameters")
        
        return recommendations[:3]  # Limit to 3 recommendations
    
    def _save_model(self):
        """Save trained model"""
        try:
            os.makedirs('models', exist_ok=True)
            joblib.dump({
                'model': self.model,
                'scaler': self.scaler,
                'is_trained': self.is_trained
            }, 'models/simple_predictor.pkl')
        except Exception as e:
            logger.error(f"Error saving model: {e}")
    
    def _load_model(self):
        """Load saved model"""
        try:
            if os.path.exists('models/simple_predictor.pkl'):
                data = joblib.load('models/simple_predictor.pkl')
                self.model = data['model']
                self.scaler = data['scaler']
                self.is_trained = data['is_trained']
                logger.info("Loaded existing model")
        except Exception as e:
            logger.error(f"Error loading model: {e}")

# Global predictor instance
predictor: Optional[SimplePredictor] = None

def get_predictor() -> SimplePredictor:
    """Get global predictor instance"""
    global predictor
    if predictor is None:
        predictor = SimplePredictor()
    return predictor

if __name__ == "__main__":
    # Test the predictor
    pred = get_predictor()
    
    # Add some test data
    test_metrics = {
        'cpu_usage': 65.5,
        'memory_usage': 72.3,
        'disk_read_bytes': 1024000,
        'disk_write_bytes': 512000,
        'network_in_bytes': 2048000,
        'network_out_bytes': 1536000
    }
    
    pred.add_metrics(test_metrics)
    result = pred.predict(test_metrics)
    
    print(f"Prediction: CPU {result.predicted_cpu:.1f}%, Memory {result.predicted_memory:.1f}%")
    print(f"Confidence: {result.confidence:.2f}, Risk: {result.risk_level}")
    print("Recommendations:")
    for rec in result.recommendations:
        print(f"  - {rec}")