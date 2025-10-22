#!/usr/bin/env python3
"""
Advanced Neural Network Models
Deep learning models for resource prediction, anomaly detection, and optimization
"""

import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
import joblib
import os

# Deep Learning
import tensorflow as tf
from tensorflow.keras.models import Sequential, Model, load_model
from tensorflow.keras.layers import (
    Dense, LSTM, GRU, Conv1D, MaxPooling1D, Flatten, Dropout, 
    BatchNormalization, Input, Attention, MultiHeadAttention,
    LayerNormalization, Embedding, Concatenate
)
from tensorflow.keras.optimizers import Adam, RMSprop
from tensorflow.keras.callbacks import EarlyStopping, ModelCheckpoint, ReduceLROnPlateau
from tensorflow.keras.regularizers import l1_l2
from tensorflow.keras import backend as K

# Advanced ML
from sklearn.preprocessing import MinMaxScaler, StandardScaler, LabelEncoder
from sklearn.metrics import mean_squared_error, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from ..config.basic_config import get_config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class ModelPrediction:
    """Neural network model prediction result"""
    predicted_values: np.ndarray
    confidence: float
    uncertainty: float
    feature_importance: Dict[str, float]
    model_name: str
    prediction_horizon: int

@dataclass
class ModelPerformance:
    """Model performance metrics"""
    mae: float
    rmse: float
    r2_score: float
    mape: float  # Mean Absolute Percentage Error
    directional_accuracy: float
    confidence_interval: Tuple[float, float]

class TransformerTimeSeriesModel:
    """Transformer-based time series prediction model"""
    
    def __init__(self, sequence_length: int = 48, features: int = 8, 
                 d_model: int = 64, num_heads: int = 4, num_layers: int = 2):
        self.sequence_length = sequence_length
        self.features = features
        self.d_model = d_model
        self.num_heads = num_heads
        self.num_layers = num_layers
        self.model = None
        self.scaler = MinMaxScaler()
        self.is_trained = False
        
    def build_model(self) -> Model:
        """Build Transformer model for time series prediction"""
        # Input layer
        inputs = Input(shape=(self.sequence_length, self.features))
        
        # Positional encoding
        x = self._add_positional_encoding(inputs)
        
        # Transformer blocks
        for _ in range(self.num_layers):
            x = self._transformer_block(x)
        
        # Global average pooling
        x = tf.keras.layers.GlobalAveragePooling1D()(x)
        
        # Output layers
        x = Dense(128, activation='relu')(x)
        x = Dropout(0.2)(x)
        x = Dense(64, activation='relu')(x)
        x = Dropout(0.1)(x)
        
        # Multi-output prediction (CPU, Memory, multiple horizons)
        outputs = Dense(6, name='predictions')(x)  # 3 horizons × 2 metrics
        
        model = Model(inputs=inputs, outputs=outputs)
        
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='mse',
            metrics=['mae']
        )
        
        return model
    
    def _add_positional_encoding(self, x):
        """Add positional encoding to input"""
        seq_len = self.sequence_length
        d_model = self.d_model
        
        # Create positional encoding
        position = np.arange(seq_len)[:, np.newaxis]
        div_term = np.exp(np.arange(0, d_model, 2) * -(np.log(10000.0) / d_model))
        
        pos_encoding = np.zeros((seq_len, d_model))
        pos_encoding[:, 0::2] = np.sin(position * div_term)
        pos_encoding[:, 1::2] = np.cos(position * div_term)
        
        # Project input to d_model dimensions
        x = Dense(self.d_model)(x)
        
        # Add positional encoding
        pos_encoding_tensor = tf.constant(pos_encoding[np.newaxis, :, :], dtype=tf.float32)
        x = x + pos_encoding_tensor
        
        return x
    
    def _transformer_block(self, x):
        """Transformer block with multi-head attention"""
        # Multi-head attention
        attention_output = MultiHeadAttention(
            num_heads=self.num_heads, 
            key_dim=self.d_model // self.num_heads
        )(x, x)
        
        # Add & Norm
        attention_output = Dropout(0.1)(attention_output)
        x1 = LayerNormalization()(x + attention_output)
        
        # Feed forward
        ff_output = Dense(self.d_model * 2, activation='relu')(x1)
        ff_output = Dense(self.d_model)(ff_output)
        ff_output = Dropout(0.1)(ff_output)
        
        # Add & Norm
        return LayerNormalization()(x1 + ff_output)
    
    def train(self, data: List[Dict]) -> bool:
        """Train the Transformer model"""
        try:
            if len(data) < self.sequence_length * 2:
                logger.warning("Insufficient data for Transformer training")
                return False
            
            # Prepare data
            X, y = self._prepare_data(data)
            
            if len(X) < 20:
                logger.warning("Insufficient sequences for training")
                return False
            
            # Split data
            X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)
            
            # Build model
            self.model = self.build_model()
            
            # Callbacks
            callbacks = [
                EarlyStopping(patience=15, restore_best_weights=True),
                ModelCheckpoint('models/transformer_model.h5', save_best_only=True),
                ReduceLROnPlateau(patience=7, factor=0.5)
            ]
            
            # Train model
            history = self.model.fit(
                X_train, y_train,
                validation_data=(X_val, y_val),
                epochs=100,
                batch_size=32,
                callbacks=callbacks,
                verbose=1
            )
            
            self.is_trained = True
            logger.info(f"Transformer model trained with {len(X)} sequences")
            
            return True
            
        except Exception as e:
            logger.error(f"Error training Transformer model: {e}")
            return False
    
    def _prepare_data(self, data: List[Dict]) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare data for Transformer training"""
        df = pd.DataFrame(data)
        
        # Feature engineering
        feature_cols = [
            'cpu_usage', 'memory_usage', 'disk_read_bytes', 'disk_write_bytes',
            'network_in_bytes', 'network_out_bytes', 'hour', 'day_of_week'
        ]
        
        # Create time features
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        
        # Fill missing values
        for col in feature_cols:
            if col not in df.columns:
                df[col] = 0
        
        # Scale features
        feature_data = df[feature_cols].values.astype(np.float32)
        scaled_data = self.scaler.fit_transform(feature_data)
        
        # Create sequences
        X, y = [], []
        
        for i in range(self.sequence_length, len(scaled_data) - 3):
            # Input sequence
            X.append(scaled_data[i-self.sequence_length:i])
            
            # Multi-horizon targets (1, 3, 6 steps ahead for CPU and Memory)
            targets = []
            for horizon in [1, 3, 6]:
                if i + horizon < len(scaled_data):
                    targets.extend([
                        scaled_data[i + horizon, 0],  # CPU
                        scaled_data[i + horizon, 1]   # Memory
                    ])
                else:
                    targets.extend([scaled_data[-1, 0], scaled_data[-1, 1]])
            
            y.append(targets)
        
        return np.array(X), np.array(y)
    
    def predict(self, recent_data: List[Dict]) -> ModelPrediction:
        """Make prediction using Transformer model"""
        try:
            if not self.is_trained or self.model is None:
                return self._default_prediction()
            
            if len(recent_data) < self.sequence_length:
                return self._default_prediction()
            
            # Prepare input data
            df = pd.DataFrame(recent_data[-self.sequence_length:])
            df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            
            feature_cols = [
                'cpu_usage', 'memory_usage', 'disk_read_bytes', 'disk_write_bytes',
                'network_in_bytes', 'network_out_bytes', 'hour', 'day_of_week'
            ]
            
            for col in feature_cols:
                if col not in df.columns:
                    df[col] = 0
            
            # Scale and reshape
            feature_data = df[feature_cols].values.astype(np.float32)
            scaled_data = self.scaler.transform(feature_data)
            X = scaled_data.reshape(1, self.sequence_length, self.features)
            
            # Make prediction
            prediction = self.model.predict(X, verbose=0)[0]
            
            # Calculate confidence based on prediction consistency
            confidence = self._calculate_prediction_confidence(prediction)
            
            # Calculate uncertainty
            uncertainty = np.std(prediction) / np.mean(np.abs(prediction))
            
            return ModelPrediction(
                predicted_values=prediction,
                confidence=confidence,
                uncertainty=uncertainty,
                feature_importance={},  # Would need additional analysis
                model_name="Transformer",
                prediction_horizon=6
            )
            
        except Exception as e:
            logger.error(f"Error making Transformer prediction: {e}")
            return self._default_prediction()
    
    def _calculate_prediction_confidence(self, prediction: np.ndarray) -> float:
        """Calculate confidence based on prediction patterns"""
        try:
            # Check for reasonable values (0-100 for CPU/Memory)
            reasonable_mask = (prediction >= 0) & (prediction <= 1)  # Scaled values
            reasonableness = np.mean(reasonable_mask)
            
            # Check for consistency across horizons
            cpu_predictions = prediction[::2]  # Every other value is CPU
            memory_predictions = prediction[1::2]  # Every other value is Memory
            
            cpu_consistency = 1.0 - (np.std(cpu_predictions) / (np.mean(cpu_predictions) + 1e-6))
            memory_consistency = 1.0 - (np.std(memory_predictions) / (np.mean(memory_predictions) + 1e-6))
            
            consistency = (cpu_consistency + memory_consistency) / 2
            
            overall_confidence = (reasonableness * 0.4 + consistency * 0.6)
            return max(0.3, min(0.95, overall_confidence))
            
        except Exception as e:
            logger.error(f"Error calculating prediction confidence: {e}")
            return 0.7
    
    def _default_prediction(self) -> ModelPrediction:
        """Return default prediction when model is not available"""
        return ModelPrediction(
            predicted_values=np.array([0.5, 0.5, 0.5, 0.5, 0.5, 0.5]),
            confidence=0.5,
            uncertainty=0.3,
            feature_importance={},
            model_name="Transformer",
            prediction_horizon=6
        )


class ConvLSTMModel:
    """CNN-LSTM hybrid model for complex pattern recognition"""
    
    def __init__(self, sequence_length: int = 24, features: int = 8):
        self.sequence_length = sequence_length
        self.features = features
        self.model = None
        self.scaler = MinMaxScaler()
        self.is_trained = False
    
    def build_model(self) -> Model:
        """Build CNN-LSTM hybrid model"""
        model = Sequential([
            # CNN layers for pattern extraction
            Conv1D(filters=64, kernel_size=3, activation='relu', 
                   input_shape=(self.sequence_length, self.features)),
            BatchNormalization(),
            Conv1D(filters=64, kernel_size=3, activation='relu'),
            MaxPooling1D(pool_size=2),
            Dropout(0.2),
            
            # LSTM layers for temporal dependencies
            LSTM(100, return_sequences=True),
            Dropout(0.2),
            LSTM(50, return_sequences=False),
            Dropout(0.2),
            
            # Dense layers for final prediction
            Dense(50, activation='relu'),
            BatchNormalization(),
            Dropout(0.1),
            Dense(25, activation='relu'),
            Dense(4)  # Predict CPU and Memory for 2 time steps
        ])
        
        model.compile(
            optimizer=Adam(learning_rate=0.001),
            loss='mse',
            metrics=['mae']
        )
        
        return model
    
    def train(self, data: List[Dict]) -> bool:
        """Train the CNN-LSTM model"""
        try:
            if len(data) < self.sequence_length * 2:
                logger.warning("Insufficient data for CNN-LSTM training")
                return False
            
            # Prepare data similar to Transformer but simpler output
            X, y = self._prepare_data(data)
            
            if len(X) < 15:
                return False
            
            X_train, X_val, y_train, y_val = train_test_split(X, y, test_size=0.2, random_state=42)
            
            self.model = self.build_model()
            
            callbacks = [
                EarlyStopping(patience=10, restore_best_weights=True),
                ModelCheckpoint('models/convlstm_model.h5', save_best_only=True)
            ]
            
            history = self.model.fit(
                X_train, y_train,
                validation_data=(X_val, y_val),
                epochs=50,
                batch_size=16,
                callbacks=callbacks,
                verbose=1
            )
            
            self.is_trained = True
            logger.info(f"CNN-LSTM model trained with {len(X)} sequences")
            
            return True
            
        except Exception as e:
            logger.error(f"Error training CNN-LSTM model: {e}")
            return False
    
    def _prepare_data(self, data: List[Dict]) -> Tuple[np.ndarray, np.ndarray]:
        """Prepare data for CNN-LSTM training"""
        df = pd.DataFrame(data)
        
        feature_cols = [
            'cpu_usage', 'memory_usage', 'disk_read_bytes', 'disk_write_bytes',
            'network_in_bytes', 'network_out_bytes', 'hour', 'day_of_week'
        ]
        
        df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
        df['hour'] = df['timestamp'].dt.hour
        df['day_of_week'] = df['timestamp'].dt.dayofweek
        
        for col in feature_cols:
            if col not in df.columns:
                df[col] = 0
        
        feature_data = df[feature_cols].values.astype(np.float32)
        scaled_data = self.scaler.fit_transform(feature_data)
        
        X, y = [], []
        
        for i in range(self.sequence_length, len(scaled_data) - 2):
            X.append(scaled_data[i-self.sequence_length:i])
            # Predict next 2 steps for CPU and Memory
            y.append([
                scaled_data[i, 0], scaled_data[i, 1],  # Next step
                scaled_data[i+1, 0], scaled_data[i+1, 1]  # Step after next
            ])
        
        return np.array(X), np.array(y)
    
    def predict(self, recent_data: List[Dict]) -> ModelPrediction:
        """Make prediction using CNN-LSTM model"""
        try:
            if not self.is_trained or self.model is None:
                return self._default_prediction()
            
            if len(recent_data) < self.sequence_length:
                return self._default_prediction()
            
            # Prepare input
            df = pd.DataFrame(recent_data[-self.sequence_length:])
            df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            
            feature_cols = [
                'cpu_usage', 'memory_usage', 'disk_read_bytes', 'disk_write_bytes',
                'network_in_bytes', 'network_out_bytes', 'hour', 'day_of_week'
            ]
            
            for col in feature_cols:
                if col not in df.columns:
                    df[col] = 0
            
            feature_data = df[feature_cols].values.astype(np.float32)
            scaled_data = self.scaler.transform(feature_data)
            X = scaled_data.reshape(1, self.sequence_length, self.features)
            
            prediction = self.model.predict(X, verbose=0)[0]
            confidence = self._calculate_confidence(prediction)
            
            return ModelPrediction(
                predicted_values=prediction,
                confidence=confidence,
                uncertainty=0.2,
                feature_importance={},
                model_name="CNN-LSTM",
                prediction_horizon=2
            )
            
        except Exception as e:
            logger.error(f"Error making CNN-LSTM prediction: {e}")
            return self._default_prediction()
    
    def _calculate_confidence(self, prediction: np.ndarray) -> float:
        """Calculate prediction confidence"""
        # Simple confidence based on value reasonableness
        reasonable_values = np.sum((prediction >= 0) & (prediction <= 1))
        return min(0.95, max(0.4, reasonable_values / len(prediction)))
    
    def _default_prediction(self) -> ModelPrediction:
        """Default prediction"""
        return ModelPrediction(
            predicted_values=np.array([0.5, 0.5, 0.5, 0.5]),
            confidence=0.5,
            uncertainty=0.3,
            feature_importance={},
            model_name="CNN-LSTM",
            prediction_horizon=2
        )


class AutoEncoderAnomalyDetector:
    """Autoencoder for anomaly detection in system metrics"""
    
    def __init__(self, input_dim: int = 8, encoding_dim: int = 4):
        self.input_dim = input_dim
        self.encoding_dim = encoding_dim
        self.model = None
        self.scaler = StandardScaler()
        self.threshold = None
        self.is_trained = False
    
    def build_model(self) -> Model:
        """Build autoencoder model"""
        # Encoder
        input_layer = Input(shape=(self.input_dim,))
        encoded = Dense(16, activation='relu')(input_layer)
        encoded = BatchNormalization()(encoded)
        encoded = Dropout(0.2)(encoded)
        encoded = Dense(self.encoding_dim, activation='relu')(encoded)
        
        # Decoder
        decoded = Dense(16, activation='relu')(encoded)
        decoded = BatchNormalization()(decoded)
        decoded = Dropout(0.2)(decoded)
        decoded = Dense(self.input_dim, activation='sigmoid')(decoded)
        
        autoencoder = Model(input_layer, decoded)
        autoencoder.compile(optimizer=Adam(learning_rate=0.001), loss='mse')
        
        return autoencoder
    
    def train(self, data: List[Dict]) -> bool:
        """Train autoencoder on normal data"""
        try:
            if len(data) < 50:
                logger.warning("Insufficient data for autoencoder training")
                return False
            
            # Prepare normal data
            df = pd.DataFrame(data)
            
            feature_cols = [
                'cpu_usage', 'memory_usage', 'disk_read_bytes', 'disk_write_bytes',
                'network_in_bytes', 'network_out_bytes', 'hour', 'day_of_week'
            ]
            
            df['timestamp'] = pd.to_datetime(df['timestamp'], errors='coerce')
            df['hour'] = df['timestamp'].dt.hour
            df['day_of_week'] = df['timestamp'].dt.dayofweek
            
            for col in feature_cols:
                if col not in df.columns:
                    df[col] = 0
            
            # Filter normal data (remove outliers)
            for col in ['cpu_usage', 'memory_usage']:
                if col in df.columns:
                    Q1 = df[col].quantile(0.25)
                    Q3 = df[col].quantile(0.75)
                    IQR = Q3 - Q1
                    lower_bound = Q1 - 1.5 * IQR
                    upper_bound = Q3 + 1.5 * IQR
                    df = df[(df[col] >= lower_bound) & (df[col] <= upper_bound)]
            
            if len(df) < 30:
                return False
            
            # Scale data
            X = df[feature_cols].values.astype(np.float32)
            X_scaled = self.scaler.fit_transform(X)
            
            # Split data
            X_train, X_val = train_test_split(X_scaled, test_size=0.2, random_state=42)
            
            # Build and train model
            self.model = self.build_model()
            
            callbacks = [
                EarlyStopping(patience=15, restore_best_weights=True),
                ModelCheckpoint('models/autoencoder_model.h5', save_best_only=True)
            ]
            
            history = self.model.fit(
                X_train, X_train,  # Autoencoder tries to reconstruct input
                validation_data=(X_val, X_val),
                epochs=100,
                batch_size=32,
                callbacks=callbacks,
                verbose=1
            )
            
            # Calculate threshold for anomaly detection
            train_predictions = self.model.predict(X_train, verbose=0)
            mse = np.mean(np.power(X_train - train_predictions, 2), axis=1)
            self.threshold = np.percentile(mse, 95)  # 95th percentile as threshold
            
            self.is_trained = True
            logger.info(f"Autoencoder trained with {len(X_train)} samples, threshold: {self.threshold:.6f}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error training autoencoder: {e}")
            return False
    
    def detect_anomaly(self, current_metrics: Dict) -> Tuple[bool, float, Dict[str, Any]]:
        """Detect anomaly in current metrics"""
        try:
            if not self.is_trained or self.model is None:
                return False, 0.5, {"status": "model_not_trained"}
            
            # Prepare features
            feature_cols = [
                'cpu_usage', 'memory_usage', 'disk_read_bytes', 'disk_write_bytes',
                'network_in_bytes', 'network_out_bytes', 'hour', 'day_of_week'
            ]
            
            # Add time features
            now = datetime.now()
            features = []
            
            for col in feature_cols:
                if col == 'hour':
                    features.append(now.hour)
                elif col == 'day_of_week':
                    features.append(now.weekday())
                else:
                    features.append(current_metrics.get(col, 0))
            
            # Scale and predict
            X = np.array([features]).astype(np.float32)
            X_scaled = self.scaler.transform(X)
            
            reconstruction = self.model.predict(X_scaled, verbose=0)
            mse = np.mean(np.power(X_scaled - reconstruction, 2))
            
            # Determine if anomaly
            is_anomaly = mse > self.threshold
            anomaly_score = min(1.0, mse / self.threshold)
            
            # Detailed analysis
            reconstruction_error_by_feature = np.power(X_scaled[0] - reconstruction[0], 2)
            feature_errors = dict(zip(feature_cols, reconstruction_error_by_feature))
            
            analysis = {
                "reconstruction_error": float(mse),
                "threshold": float(self.threshold),
                "anomaly_score": float(anomaly_score),
                "feature_errors": {k: float(v) for k, v in feature_errors.items()},
                "most_anomalous_feature": max(feature_errors, key=feature_errors.get)
            }
            
            return is_anomaly, anomaly_score, analysis
            
        except Exception as e:
            logger.error(f"Error detecting anomaly: {e}")
            return False, 0.5, {"error": str(e)}


class NeuralNetworkEnsemble:
    """Ensemble of neural network models for robust predictions"""
    
    def __init__(self):
        self.transformer_model = TransformerTimeSeriesModel()
        self.convlstm_model = ConvLSTMModel()
        self.autoencoder = AutoEncoderAnomalyDetector()
        self.ensemble_weights = {'transformer': 0.4, 'convlstm': 0.3, 'lstm': 0.3}
        self.models_dir = "models"
        os.makedirs(self.models_dir, exist_ok=True)
        
        logger.info("Neural Network Ensemble initialized")
    
    def train_all_models(self, data: List[Dict]) -> Dict[str, bool]:
        """Train all models in the ensemble"""
        results = {}
        
        logger.info("Training Neural Network Ensemble...")
        
        # Train Transformer
        logger.info("Training Transformer model...")
        results['transformer'] = self.transformer_model.train(data)
        
        # Train CNN-LSTM
        logger.info("Training CNN-LSTM model...")
        results['convlstm'] = self.convlstm_model.train(data)
        
        # Train Autoencoder
        logger.info("Training Autoencoder...")
        results['autoencoder'] = self.autoencoder.train(data)
        
        success_count = sum(results.values())
        logger.info(f"Neural network training complete: {success_count}/3 models trained successfully")
        
        return results
    
    def predict_ensemble(self, recent_data: List[Dict]) -> Dict[str, Any]:
        """Make ensemble prediction combining all models"""
        try:
            predictions = {}
            
            # Get predictions from individual models
            if self.transformer_model.is_trained:
                predictions['transformer'] = self.transformer_model.predict(recent_data)
            
            if self.convlstm_model.is_trained:
                predictions['convlstm'] = self.convlstm_model.predict(recent_data)
            
            # Combine predictions
            if not predictions:
                return self._default_ensemble_prediction()
            
            # Weight predictions based on model confidence and ensemble weights
            weighted_predictions = []
            total_weight = 0
            confidence_scores = []
            
            for model_name, pred in predictions.items():
                weight = self.ensemble_weights.get(model_name, 0.3) * pred.confidence
                weighted_predictions.append(pred.predicted_values * weight)
                total_weight += weight
                confidence_scores.append(pred.confidence)
            
            if total_weight == 0:
                return self._default_ensemble_prediction()
            
            # Calculate ensemble prediction
            ensemble_prediction = np.sum(weighted_predictions, axis=0) / total_weight
            ensemble_confidence = np.mean(confidence_scores)
            
            # Anomaly detection
            anomaly_result = (False, 0.0, {})
            if self.autoencoder.is_trained and recent_data:
                anomaly_result = self.autoencoder.detect_anomaly(recent_data[-1])
            
            return {
                'ensemble_prediction': ensemble_prediction.tolist(),
                'confidence': float(ensemble_confidence),
                'individual_predictions': {
                    name: {
                        'values': pred.predicted_values.tolist(),
                        'confidence': pred.confidence,
                        'model_name': pred.model_name
                    }
                    for name, pred in predictions.items()
                },
                'anomaly_detection': {
                    'is_anomaly': anomaly_result[0],
                    'anomaly_score': anomaly_result[1],
                    'analysis': anomaly_result[2]
                },
                'model_performance': {
                    'models_trained': len(predictions),
                    'ensemble_weight_distribution': self.ensemble_weights,
                    'prediction_quality': 'high' if ensemble_confidence > 0.8 else 'medium' if ensemble_confidence > 0.6 else 'low'
                }
            }
            
        except Exception as e:
            logger.error(f"Error making ensemble prediction: {e}")
            return self._default_ensemble_prediction()
    
    def _default_ensemble_prediction(self) -> Dict[str, Any]:
        """Default prediction when models are not available"""
        return {
            'ensemble_prediction': [50.0, 50.0, 50.0, 50.0],  # Default CPU/Memory predictions
            'confidence': 0.5,
            'individual_predictions': {},
            'anomaly_detection': {
                'is_anomaly': False,
                'anomaly_score': 0.0,
                'analysis': {'status': 'models_not_trained'}
            },
            'model_performance': {
                'models_trained': 0,
                'ensemble_weight_distribution': self.ensemble_weights,
                'prediction_quality': 'low'
            }
        }
    
    def evaluate_models(self, test_data: List[Dict]) -> Dict[str, ModelPerformance]:
        """Evaluate all models on test data"""
        performance = {}
        
        try:
            if len(test_data) < 50:
                logger.warning("Insufficient test data for evaluation")
                return performance
            
            # Prepare test data
            df = pd.DataFrame(test_data)
            
            # For each trained model, calculate performance metrics
            for model_name in ['transformer', 'convlstm']:
                model = getattr(self, f"{model_name}_model")
                
                if model.is_trained:
                    # Make predictions on test data
                    predictions = []
                    actuals = []
                    
                    for i in range(model.sequence_length, len(test_data) - 1):
                        recent_data = test_data[i-model.sequence_length:i]
                        pred = model.predict(recent_data)
                        
                        if len(pred.predicted_values) >= 2:
                            predictions.append([pred.predicted_values[0], pred.predicted_values[1]])
                            actuals.append([
                                test_data[i]['cpu_usage'],
                                test_data[i]['memory_usage']
                            ])
                    
                    if predictions and actuals:
                        predictions = np.array(predictions)
                        actuals = np.array(actuals)
                        
                        # Calculate metrics
                        mae = mean_absolute_error(actuals, predictions)
                        rmse = np.sqrt(mean_squared_error(actuals, predictions))
                        r2 = r2_score(actuals, predictions)
                        
                        # MAPE calculation
                        mape = np.mean(np.abs((actuals - predictions) / (actuals + 1e-6))) * 100
                        
                        # Directional accuracy (did we predict the trend correctly?)
                        directional_accuracy = self._calculate_directional_accuracy(actuals, predictions)
                        
                        performance[model_name] = ModelPerformance(
                            mae=mae,
                            rmse=rmse,
                            r2_score=r2,
                            mape=mape,
                            directional_accuracy=directional_accuracy,
                            confidence_interval=(mae - rmse, mae + rmse)
                        )
            
        except Exception as e:
            logger.error(f"Error evaluating models: {e}")
        
        return performance
    
    def _calculate_directional_accuracy(self, actuals: np.ndarray, predictions: np.ndarray) -> float:
        """Calculate directional accuracy (trend prediction accuracy)"""
        try:
            correct_directions = 0
            total_comparisons = 0
            
            for i in range(1, len(actuals)):
                for j in range(actuals.shape[1]):  # For each feature (CPU, Memory)
                    actual_direction = 1 if actuals[i, j] > actuals[i-1, j] else -1 if actuals[i, j] < actuals[i-1, j] else 0
                    pred_direction = 1 if predictions[i, j] > predictions[i-1, j] else -1 if predictions[i, j] < predictions[i-1, j] else 0
                    
                    if actual_direction != 0:  # Only consider cases where there's actual movement
                        total_comparisons += 1
                        if actual_direction == pred_direction:
                            correct_directions += 1
            
            return correct_directions / total_comparisons if total_comparisons > 0 else 0.5
            
        except Exception as e:
            logger.error(f"Error calculating directional accuracy: {e}")
            return 0.5
    
    def get_model_status(self) -> Dict[str, Any]:
        """Get status of all models in the ensemble"""
        return {
            'transformer': {
                'trained': self.transformer_model.is_trained,
                'sequence_length': self.transformer_model.sequence_length,
                'features': self.transformer_model.features
            },
            'convlstm': {
                'trained': self.convlstm_model.is_trained,
                'sequence_length': self.convlstm_model.sequence_length,
                'features': self.convlstm_model.features
            },
            'autoencoder': {
                'trained': self.autoencoder.is_trained,
                'threshold': self.autoencoder.threshold,
                'input_dim': self.autoencoder.input_dim
            },
            'ensemble_weights': self.ensemble_weights,
            'models_available': sum([
                self.transformer_model.is_trained,
                self.convlstm_model.is_trained,
                self.autoencoder.is_trained
            ])
        }


# Global neural network ensemble instance
nn_ensemble: Optional[NeuralNetworkEnsemble] = None

def get_neural_network_ensemble() -> NeuralNetworkEnsemble:
    """Get global neural network ensemble instance"""
    global nn_ensemble
    if nn_ensemble is None:
        nn_ensemble = NeuralNetworkEnsemble()
    return nn_ensemble