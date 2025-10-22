"""
AI-Powered Prediction Agent for Azure Resource Forecasting
Uses machine learning to predict future resource needs and scaling requirements
"""

import asyncio
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta, timezone
from typing import Dict, Any, List, Optional, Tuple
from dataclasses import dataclass
import pickle
import json
from pathlib import Path

# ML imports
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error
import joblib

# Azure and core imports
from src.config.simple_auth import SimpleAzureCredential, SimpleAzureComputeClient, SimpleAzureMonitorClient
from src.config.basic_config import get_config
from src.core import AgentKafkaInterface, get_kafka_manager, Message

logger = logging.getLogger(__name__)

@dataclass
class MetricPoint:
    """Single metric data point"""
    timestamp: datetime
    vm_name: str
    cpu_usage: float
    memory_usage: float
    disk_io: float
    network_io: float
    vm_size: str

@dataclass
class PredictionResult:
    """Prediction result container"""
    vm_name: str
    forecast_horizon_hours: int
    predicted_cpu: List[float]
    predicted_memory: List[float]
    predicted_disk_io: List[float]
    predicted_network_io: List[float]
    confidence_score: float
    recommended_action: str
    reasoning: str

class ResourcePredictor:
    """
    Machine Learning model for resource prediction
    """
    
    def __init__(self):
        self.models = {
            'cpu': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'memory': GradientBoostingRegressor(n_estimators=100, random_state=42),
            'disk_io': RandomForestRegressor(n_estimators=100, random_state=42),
            'network_io': RandomForestRegressor(n_estimators=100, random_state=42)
        }
        self.scalers = {
            'cpu': StandardScaler(),
            'memory': StandardScaler(),
            'disk_io': StandardScaler(),
            'network_io': StandardScaler()
        }
        self.feature_columns = []
        self.is_trained = False
    
    def create_features(self, df: pd.DataFrame) -> pd.DataFrame:
        """Create time-based and lag features from metrics data"""
        # Time-based features
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        df['day_of_month'] = df['timestamp'].dt.day
        df['is_weekend'] = df['day_of_week'].isin([5, 6]).astype(int)
        
        # Business hours feature (9 AM to 6 PM)
        df['is_business_hours'] = ((df['hour'] >= 9) & (df['hour'] <= 18)).astype(int)
        
        # Lag features (previous values)
        for metric in ['cpu_usage', 'memory_usage', 'disk_io', 'network_io']:
            df[f'{metric}_lag_1'] = df.groupby('vm_name')[metric].shift(1)
            df[f'{metric}_lag_3'] = df.groupby('vm_name')[metric].shift(3)
            df[f'{metric}_lag_6'] = df.groupby('vm_name')[metric].shift(6)
            
            # Rolling averages
            df[f'{metric}_rolling_3'] = df.groupby('vm_name')[metric].rolling(3).mean().values
            df[f'{metric}_rolling_6'] = df.groupby('vm_name')[metric].rolling(6).mean().values
            
            # Rolling standard deviation (volatility)
            df[f'{metric}_rolling_std_3'] = df.groupby('vm_name')[metric].rolling(3).std().values
        
        # VM size encoding
        vm_size_map = {'Standard_B1s': 1, 'Standard_B2s': 2, 'Standard_B4ms': 4}
        df['vm_size_encoded'] = df['vm_size'].map(vm_size_map).fillna(1)
        
        return df
    
    def prepare_training_data(self, metrics_data: List[MetricPoint]) -> pd.DataFrame:
        """Convert metrics data to DataFrame with features"""
        # Convert to DataFrame
        data = []
        for point in metrics_data:
            data.append({
                'timestamp': point.timestamp,
                'vm_name': point.vm_name,
                'cpu_usage': point.cpu_usage,
                'memory_usage': point.memory_usage,
                'disk_io': point.disk_io,
                'network_io': point.network_io,
                'vm_size': point.vm_size
            })
        
        df = pd.DataFrame(data)
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        df = df.sort_values(['vm_name', 'timestamp'])
        
        # Create features
        df = self.create_features(df)
        
        # Remove rows with NaN values (due to lag features)
        df = df.dropna()
        
        return df
    
    def train(self, metrics_data: List[MetricPoint]) -> Dict[str, float]:
        """Train prediction models on historical data"""
        logger.info(f"Training prediction models with {len(metrics_data)} data points")
        
        if len(metrics_data) < 50:  # Minimum data points needed
            raise ValueError("Insufficient data for training. Need at least 50 data points.")
        
        # Prepare data
        df = self.prepare_training_data(metrics_data)
        
        if len(df) == 0:
            raise ValueError("No valid data after feature engineering")
        
        # Define feature columns (exclude target and non-feature columns)
        exclude_cols = ['timestamp', 'vm_name', 'cpu_usage', 'memory_usage', 'disk_io', 'network_io', 'vm_size']
        self.feature_columns = [col for col in df.columns if col not in exclude_cols]
        
        X = df[self.feature_columns]
        
        # Train models for each metric
        results = {}
        targets = ['cpu_usage', 'memory_usage', 'disk_io', 'network_io']
        
        for target in targets:
            y = df[target]
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
            
            # Scale features
            X_train_scaled = self.scalers[target].fit_transform(X_train)
            X_test_scaled = self.scalers[target].transform(X_test)
            
            # Train model
            self.models[target].fit(X_train_scaled, y_train)
            
            # Evaluate
            y_pred = self.models[target].predict(X_test_scaled)
            mae = mean_absolute_error(y_test, y_pred)
            rmse = np.sqrt(mean_squared_error(y_test, y_pred))
            
            results[f'{target}_mae'] = mae
            results[f'{target}_rmse'] = rmse
            
            logger.info(f"Model {target} - MAE: {mae:.3f}, RMSE: {rmse:.3f}")
        
        self.is_trained = True
        logger.info("Model training completed successfully")
        return results
    
    def predict(self, recent_data: List[MetricPoint], forecast_hours: int = 24) -> Dict[str, PredictionResult]:
        """Make predictions for future resource usage"""
        if not self.is_trained:
            raise ValueError("Model must be trained before making predictions")
        
        # Group data by VM
        vm_data = {}
        for point in recent_data:
            if point.vm_name not in vm_data:
                vm_data[point.vm_name] = []
            vm_data[point.vm_name].append(point)
        
        predictions = {}
        
        for vm_name, data_points in vm_data.items():
            if len(data_points) < 6:  # Need enough recent data for features
                logger.warning(f"Insufficient recent data for {vm_name}")
                continue
            
            # Sort by timestamp
            data_points.sort(key=lambda x: x.timestamp)
            
            # Create DataFrame for this VM
            df = self.prepare_training_data(data_points)
            
            if len(df) == 0:
                continue
            
            # Get the most recent data point for forecasting
            latest_row = df.iloc[-1:][self.feature_columns]
            latest_scaled = {
                metric: self.scalers[metric].transform(latest_row) 
                for metric in ['cpu_usage', 'memory_usage', 'disk_io', 'network_io']
            }
            
            # Make predictions
            predictions_dict = {}
            for metric in ['cpu_usage', 'memory_usage', 'disk_io', 'network_io']:
                # For simplicity, repeat the prediction for each hour
                # In a more sophisticated model, you'd predict each time step
                pred = self.models[metric].predict(latest_scaled[metric])[0]
                predictions_dict[f'predicted_{metric.replace("_usage", "").replace("_", "_")}'] = [pred] * forecast_hours
            
            # Calculate confidence score based on recent volatility
            recent_cpu_std = np.std([p.cpu_usage for p in data_points[-6:]])
            confidence = max(0.1, 1.0 - (recent_cpu_std / 100.0))  # Higher volatility = lower confidence
            
            # Determine recommended action
            avg_cpu_pred = np.mean(predictions_dict['predicted_cpu'])
            avg_memory_pred = np.mean(predictions_dict['predicted_memory'])
            
            if avg_cpu_pred > 80 or avg_memory_pred > 80:
                action = "scale_up"
                reasoning = f"Predicted high resource usage (CPU: {avg_cpu_pred:.1f}%, Memory: {avg_memory_pred:.1f}%)"
            elif avg_cpu_pred < 20 and avg_memory_pred < 20:
                action = "scale_down"
                reasoning = f"Predicted low resource usage (CPU: {avg_cpu_pred:.1f}%, Memory: {avg_memory_pred:.1f}%)"
            else:
                action = "maintain"
                reasoning = f"Predicted normal resource usage (CPU: {avg_cpu_pred:.1f}%, Memory: {avg_memory_pred:.1f}%)"
            
            predictions[vm_name] = PredictionResult(
                vm_name=vm_name,
                forecast_horizon_hours=forecast_hours,
                predicted_cpu=predictions_dict['predicted_cpu'],
                predicted_memory=predictions_dict['predicted_memory'],
                predicted_disk_io=predictions_dict['predicted_disk_io'],
                predicted_network_io=predictions_dict['predicted_network_io'],
                confidence_score=confidence,
                recommended_action=action,
                reasoning=reasoning
            )
        
        return predictions
    
    def save_model(self, filepath: str):
        """Save trained model to disk"""
        model_data = {
            'models': self.models,
            'scalers': self.scalers,
            'feature_columns': self.feature_columns,
            'is_trained': self.is_trained
        }
        
        Path(filepath).parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(model_data, filepath)
        logger.info(f"Model saved to {filepath}")
    
    def load_model(self, filepath: str):
        """Load trained model from disk"""
        if not Path(filepath).exists():
            logger.warning(f"Model file {filepath} not found")
            return False
        
        try:
            model_data = joblib.load(filepath)
            self.models = model_data['models']
            self.scalers = model_data['scalers']
            self.feature_columns = model_data['feature_columns']
            self.is_trained = model_data['is_trained']
            logger.info(f"Model loaded from {filepath}")
            return True
        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            return False

class PredictionAgent:
    """
    AI-powered prediction agent for resource forecasting
    """
    
    def __init__(self):
        self.config = get_config()
        self.kafka_interface = AgentKafkaInterface("prediction_agent", get_kafka_manager())
        self.predictor = ResourcePredictor()
        self.metrics_history: List[MetricPoint] = []
        self.running = False
        
        # Azure clients
        self.credential = self.config.get_azure_credential()
        self.metrics_client = SimpleAzureMonitorClient(self.credential)
        self.compute_client = SimpleAzureComputeClient(self.credential, self.config.azure.subscription_id)
        
        # Load existing model if available
        model_path = Path(self.config.ml.model_path)
        if model_path.exists():
            self.predictor.load_model(str(model_path))
        
        # Register message handlers
        kafka_manager = get_kafka_manager()
        kafka_manager.register_message_handler("metrics_data", self.handle_metrics_data)
        kafka_manager.register_message_handler("retrain_request", self.handle_retrain_request)
    
    async def start(self):
        """Start the prediction agent"""
        logger.info("Starting Prediction Agent...")
        self.running = True
        
        # Initialize Kafka consumer
        kafka_manager = get_kafka_manager()
        kafka_manager.initialize_consumer(
            group_id=self.config.kafka.group_prediction,
            topics=[self.config.kafka.topic_metrics]
        )
        kafka_manager.start_consuming(self.config.kafka.group_prediction)
        
        # Load historical data and train model if needed
        await self.initialize_model()
        
        # Start prediction loop
        await self.prediction_loop()
    
    async def initialize_model(self):
        """Initialize or retrain the prediction model"""
        try:
            # Load historical data from Azure
            historical_data = await self.load_historical_data(days=self.config.ml.history_days)
            
            if len(historical_data) >= 50:
                logger.info(f"Training model with {len(historical_data)} historical data points")
                training_results = self.predictor.train(historical_data)
                logger.info(f"Model training results: {training_results}")
                
                # Save the trained model
                self.predictor.save_model(self.config.ml.model_path)
            else:
                logger.warning("Insufficient historical data for training. Using real-time data collection.")
        
        except Exception as e:
            logger.error(f"Failed to initialize model: {e}")
    
    async def load_historical_data(self, days: int = 30) -> List[MetricPoint]:
        """Load historical metrics data from Azure Monitor"""
        historical_data = []
        end_time = datetime.now(timezone.utc)
        start_time = end_time - timedelta(days=days)
        
        # Get list of VMs
        vms = list(self.compute_client.virtual_machines.list(self.config.azure.resource_group))
        
        for vm in vms:
            try:
                resource_uri = f"/subscriptions/{self.config.azure.subscription_id}/resourceGroups/{self.config.azure.resource_group}/providers/Microsoft.Compute/virtualMachines/{vm.name}"
                
                # Query metrics
                response = self.metrics_client.query_resource(
                    resource_uri=resource_uri,
                    metric_names=["Percentage CPU", "Available Memory Bytes", "Disk Read Bytes", "Network In Total"],
                    timespan=(start_time, end_time),
                    granularity=timedelta(hours=1)  # Hourly data
                )
                
                # Process metrics
                data_points = {}  # timestamp -> metrics
                
                for metric in response.metrics:
                    if not metric.timeseries:
                        continue
                    
                    for data_point in metric.timeseries[0].data:
                        timestamp = data_point.timestamp
                        
                        if timestamp not in data_points:
                            data_points[timestamp] = {
                                'timestamp': timestamp,
                                'vm_name': vm.name,
                                'vm_size': vm.hardware_profile.vm_size,
                                'cpu_usage': 0.0,
                                'memory_usage': 0.0,
                                'disk_io': 0.0,
                                'network_io': 0.0
                            }
                        
                        if metric.name.value == "Percentage CPU":
                            data_points[timestamp]['cpu_usage'] = data_point.average or 0.0
                        elif metric.name.value == "Available Memory Bytes":
                            # Convert to usage percentage
                            available_mb = (data_point.average or 0.0) / (1024 * 1024)
                            total_memory_map = {"Standard_B1s": 1024, "Standard_B2s": 4096, "Standard_B4ms": 16384}
                            total_mb = total_memory_map.get(vm.hardware_profile.vm_size, 1024)
                            usage_percent = ((total_mb - available_mb) / total_mb) * 100
                            data_points[timestamp]['memory_usage'] = max(0, min(100, usage_percent))
                        elif metric.name.value == "Disk Read Bytes":
                            data_points[timestamp]['disk_io'] = (data_point.total or 0.0) / (1024 * 1024)  # MB
                        elif metric.name.value == "Network In Total":
                            data_points[timestamp]['network_io'] = (data_point.total or 0.0) / (1024 * 1024)  # MB
                
                # Convert to MetricPoint objects
                for data in data_points.values():
                    historical_data.append(MetricPoint(**data))
                
                logger.info(f"Loaded {len(data_points)} historical data points for {vm.name}")
                
            except Exception as e:
                logger.error(f"Failed to load historical data for {vm.name}: {e}")
        
        return historical_data
    
    def handle_metrics_data(self, message: Message):
        """Handle incoming metrics data"""
        try:
            payload = message.payload
            vm_name = payload.get('vm_name')
            metrics = payload.get('metrics', {})
            timestamp_str = payload.get('timestamp')
            
            if not all([vm_name, metrics, timestamp_str]):
                logger.warning("Invalid metrics message format")
                return
            
            # Convert to MetricPoint
            metric_point = MetricPoint(
                timestamp=datetime.fromisoformat(timestamp_str.replace('Z', '+00:00')),
                vm_name=vm_name,
                cpu_usage=metrics.get('cpu_usage', 0.0),
                memory_usage=metrics.get('memory_usage', 0.0),
                disk_io=metrics.get('disk_io', 0.0),
                network_io=metrics.get('network_io', 0.0),
                vm_size=metrics.get('vm_size', 'Standard_B1s')
            )
            
            # Add to history (keep only recent data)
            self.metrics_history.append(metric_point)
            
            # Keep only last 1000 points per VM to manage memory
            vm_counts = {}
            filtered_history = []
            
            for point in reversed(self.metrics_history):
                vm_counts[point.vm_name] = vm_counts.get(point.vm_name, 0) + 1
                if vm_counts[point.vm_name] <= 500:  # Keep 500 points per VM
                    filtered_history.append(point)
            
            self.metrics_history = list(reversed(filtered_history))
            
        except Exception as e:
            logger.error(f"Error handling metrics data: {e}")
    
    def handle_retrain_request(self, message: Message):
        """Handle model retraining request"""
        try:
            logger.info("Received model retraining request")
            
            if len(self.metrics_history) >= 50:
                training_results = self.predictor.train(self.metrics_history)
                self.predictor.save_model(self.config.ml.model_path)
                logger.info(f"Model retrained successfully: {training_results}")
            else:
                logger.warning("Insufficient data for retraining")
                
        except Exception as e:
            logger.error(f"Error during model retraining: {e}")
    
    async def prediction_loop(self):
        """Main prediction loop"""
        while self.running:
            try:
                if not self.predictor.is_trained:
                    logger.info("Model not trained yet, waiting...")
                    await asyncio.sleep(300)  # Wait 5 minutes
                    continue
                
                # Make predictions if we have recent data
                if len(self.metrics_history) >= 6:
                    recent_data = self.metrics_history[-50:]  # Use last 50 points
                    predictions = self.predictor.predict(recent_data, self.config.ml.forecast_hours)
                    
                    # Send predictions
                    for vm_name, prediction in predictions.items():
                        await self.send_prediction(prediction)
                    
                    logger.info(f"Generated predictions for {len(predictions)} VMs")
                
                # Wait before next prediction cycle (every 30 minutes)
                await asyncio.sleep(1800)
                
            except Exception as e:
                logger.error(f"Error in prediction loop: {e}")
                await asyncio.sleep(60)  # Wait 1 minute before retrying
    
    async def send_prediction(self, prediction: PredictionResult):
        """Send prediction result via Kafka"""
        predictions_data = {
            'forecast_horizon_hours': prediction.forecast_horizon_hours,
            'predicted_cpu_avg': np.mean(prediction.predicted_cpu),
            'predicted_memory_avg': np.mean(prediction.predicted_memory),
            'predicted_disk_io_avg': np.mean(prediction.predicted_disk_io),
            'predicted_network_io_avg': np.mean(prediction.predicted_network_io),
            'confidence_score': prediction.confidence_score,
            'recommended_action': prediction.recommended_action,
            'reasoning': prediction.reasoning
        }
        
        success = self.kafka_interface.send_prediction(prediction.vm_name, predictions_data)
        
        if success:
            logger.info(f"Sent prediction for {prediction.vm_name}: {prediction.recommended_action}")
        else:
            logger.error(f"Failed to send prediction for {prediction.vm_name}")
    
    def stop(self):
        """Stop the prediction agent"""
        logger.info("Stopping Prediction Agent...")
        self.running = False

async def main():
    """Main function for running the prediction agent"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler('prediction_agent.log'),
            logging.StreamHandler()
        ]
    )
    
    agent = PredictionAgent()
    
    try:
        await agent.start()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        agent.stop()

if __name__ == "__main__":
    asyncio.run(main())