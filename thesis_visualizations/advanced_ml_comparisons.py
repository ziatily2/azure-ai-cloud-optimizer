#!/usr/bin/env python3
"""
Advanced ML Model Comparison Visualizations for Thesis Defense
Generates sophisticated plots comparing LSTM, Random Forest, ARIMA and Ensemble models
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import seaborn as sns
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import plotly.express as px
from typing import Dict, List, Optional
import warnings
warnings.filterwarnings('ignore')

class ThesisVisualizationEngine:
    """Advanced visualization engine for thesis defense"""
    
    def __init__(self):
        self.colors = {
            'lstm': '#FF6B6B',
            'random_forest': '#4ECDC4', 
            'arima': '#45B7D1',
            'ensemble': '#96CEB4',
            'actual': '#2C3E50',
            'success': '#27AE60',
            'warning': '#F39C12',
            'error': '#E74C3C'
        }
        
        # Academic style settings
        plt.style.use('seaborn-v0_8-whitegrid')
        sns.set_palette("husl")
        
    def generate_model_accuracy_timeline(self, historical_data: pd.DataFrame) -> go.Figure:
        """
        Creates an interactive timeline showing model accuracy evolution
        Perfect for demonstrating continuous learning improvements
        """
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=['CPU Prediction Accuracy', 'Memory Prediction Accuracy', 
                           'Confidence Evolution', 'Ensemble Improvement'],
            specs=[[{"secondary_y": True}, {"secondary_y": True}],
                   [{"secondary_y": False}, {"secondary_y": False}]]
        )
        
        # Model accuracy over time
        models = ['LSTM', 'Random Forest', 'ARIMA', 'Ensemble']
        
        for i, model in enumerate(models):
            # CPU accuracy
            fig.add_trace(
                go.Scatter(
                    x=historical_data.index,
                    y=historical_data[f'{model.lower()}_cpu_accuracy'],
                    name=f'{model} CPU',
                    line=dict(width=3, dash='solid' if model == 'Ensemble' else 'dash'),
                    marker=dict(size=6)
                ),
                row=1, col=1
            )
            
            # Memory accuracy  
            fig.add_trace(
                go.Scatter(
                    x=historical_data.index,
                    y=historical_data[f'{model.lower()}_memory_accuracy'],
                    name=f'{model} Memory',
                    line=dict(width=3, dash='solid' if model == 'Ensemble' else 'dash'),
                    marker=dict(size=6),
                    showlegend=False
                ),
                row=1, col=2
            )
        
        # Confidence evolution
        fig.add_trace(
            go.Scatter(
                x=historical_data.index,
                y=historical_data['ensemble_confidence'],
                name='Prediction Confidence',
                fill='tonexty',
                line=dict(color=self.colors['ensemble'], width=3),
                showlegend=False
            ),
            row=2, col=1
        )
        
        # Ensemble improvement over baseline
        baseline_accuracy = historical_data['lstm_cpu_accuracy'].iloc[0]
        improvement = ((historical_data['ensemble_cpu_accuracy'] - baseline_accuracy) / baseline_accuracy * 100)
        
        fig.add_trace(
            go.Bar(
                x=historical_data.index[-30:],  # Last 30 days
                y=improvement[-30:],
                name='% Improvement vs Baseline',
                marker_color=self.colors['success'],
                showlegend=False
            ),
            row=2, col=2
        )
        
        # Academic formatting
        fig.update_layout(
            title="ML Model Performance Evolution - Thesis Results",
            template="plotly_white",
            font=dict(family="Times New Roman", size=12),
            height=800,
            showlegend=True,
            legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1)
        )
        
        # Add accuracy targets
        for row in [1]:
            for col in [1, 2]:
                fig.add_hline(y=0.95, line_dash="dot", line_color="red", 
                             annotation_text="Target Accuracy (95%)", row=row, col=col)
        
        return fig
    
    def create_cost_benefit_analysis(self, scaling_history: pd.DataFrame) -> go.Figure:
        """
        Sophisticated cost-benefit analysis showing intelligent scaling ROI
        """
        fig = make_subplots(
            rows=2, cols=2,
            subplot_titles=['Cost Savings Over Time', 'Scaling Decision Distribution',
                           'ROI by Action Type', 'Cumulative Impact'],
            specs=[[{"secondary_y": True}, {"type": "pie"}],
                   [{"type": "bar"}, {"secondary_y": True}]]
        )
        
        # Cost savings timeline
        fig.add_trace(
            go.Scatter(
                x=scaling_history.index,
                y=scaling_history['hourly_cost_savings'].cumsum(),
                name='Cumulative Savings',
                line=dict(color=self.colors['success'], width=3),
                fill='tozeroy'
            ),
            row=1, col=1
        )
        
        # Decision distribution
        decision_counts = scaling_history['decision_type'].value_counts()
        fig.add_trace(
            go.Pie(
                labels=decision_counts.index,
                values=decision_counts.values,
                marker_colors=[self.colors['success'], self.colors['warning'], self.colors['lstm']],
                showlegend=False
            ),
            row=1, col=2
        )
        
        # ROI by action type
        roi_by_action = scaling_history.groupby('decision_type')['roi_percentage'].mean()
        fig.add_trace(
            go.Bar(
                x=roi_by_action.index,
                y=roi_by_action.values,
                marker_color=[self.colors['success'], self.colors['warning'], self.colors['error']],
                text=[f'{v:.1f}%' for v in roi_by_action.values],
                textposition='outside',
                showlegend=False
            ),
            row=2, col=1
        )
        
        # Cumulative impact metrics
        fig.add_trace(
            go.Scatter(
                x=scaling_history.index,
                y=scaling_history['monthly_cost_impact'].cumsum(),
                name='Monthly Impact',
                line=dict(color=self.colors['arima'], width=2)
            ),
            row=2, col=2
        )
        
        fig.update_layout(
            title="Intelligent Scaling Cost-Benefit Analysis",
            template="plotly_white", 
            font=dict(family="Times New Roman", size=12),
            height=800
        )
        
        return fig
    
    def generate_workload_pattern_heatmap(self, metrics_data: pd.DataFrame) -> go.Figure:
        """
        Advanced heatmap showing resource usage patterns by hour/day
        Reveals intelligent scaling opportunities
        """
        # Create hourly/daily usage matrix
        metrics_data['hour'] = metrics_data.index.hour
        metrics_data['day_of_week'] = metrics_data.index.day_name()
        
        # CPU usage heatmap
        cpu_pivot = metrics_data.pivot_table(
            values='cpu_usage', 
            index='day_of_week',
            columns='hour',
            aggfunc='mean'
        )
        
        # Memory usage heatmap  
        memory_pivot = metrics_data.pivot_table(
            values='memory_usage',
            index='day_of_week', 
            columns='hour',
            aggfunc='mean'
        )
        
        fig = make_subplots(
            rows=2, cols=1,
            subplot_titles=['CPU Usage Patterns', 'Memory Usage Patterns'],
            vertical_spacing=0.1
        )
        
        # CPU heatmap
        fig.add_trace(
            go.Heatmap(
                z=cpu_pivot.values,
                x=cpu_pivot.columns,
                y=cpu_pivot.index,
                colorscale='Viridis',
                showscale=True,
                colorbar=dict(title="CPU %", x=1.02, len=0.4, y=0.75)
            ),
            row=1, col=1
        )
        
        # Memory heatmap
        fig.add_trace(
            go.Heatmap(
                z=memory_pivot.values,
                x=memory_pivot.columns,
                y=memory_pivot.index,
                colorscale='Plasma',
                showscale=True,
                colorbar=dict(title="Memory %", x=1.02, len=0.4, y=0.25)
            ),
            row=2, col=1
        )
        
        fig.update_layout(
            title="Workload Pattern Analysis - Thesis Data",
            template="plotly_white",
            font=dict(family="Times New Roman", size=12),
            height=700
        )
        
        # Add annotations for high-usage periods
        fig.update_xaxes(title_text="Hour of Day")
        fig.update_yaxes(title_text="Day of Week")
        
        return fig
    
    def create_anti_oscillation_timeline(self, decision_history: pd.DataFrame) -> go.Figure:
        """
        Demonstrates anti-oscillation algorithm effectiveness
        Key differentiator for thesis contribution
        """
        fig = make_subplots(
            rows=3, cols=1,
            subplot_titles=['Scaling Decisions Timeline', 'Resource Utilization', 'Consecutive Decision Counter'],
            shared_xaxes=True,
            vertical_spacing=0.08
        )
        
        # Decision timeline with color coding
        decision_colors = {
            'SCALE_UP': self.colors['error'],
            'SCALE_DOWN': self.colors['lstm'], 
            'MAINTAIN': self.colors['success']
        }
        
        for decision in decision_history['decision'].unique():
            mask = decision_history['decision'] == decision
            fig.add_trace(
                go.Scatter(
                    x=decision_history[mask].index,
                    y=[1 if decision == 'SCALE_UP' else -1 if decision == 'SCALE_DOWN' else 0] * mask.sum(),
                    mode='markers',
                    marker=dict(
                        color=decision_colors[decision],
                        size=10,
                        symbol='diamond' if decision != 'MAINTAIN' else 'circle'
                    ),
                    name=decision,
                    yaxis='y1'
                ),
                row=1, col=1
            )
        
        # Resource utilization
        fig.add_trace(
            go.Scatter(
                x=decision_history.index,
                y=decision_history['cpu_usage'],
                name='CPU Usage',
                line=dict(color=self.colors['lstm'], width=2)
            ),
            row=2, col=1
        )
        
        # Add threshold lines
        fig.add_hline(y=75, line_dash="dash", line_color="red", 
                     annotation_text="Scale Up Threshold", row=2, col=1)
        fig.add_hline(y=25, line_dash="dash", line_color="blue",
                     annotation_text="Scale Down Threshold", row=2, col=1)
        
        # Consecutive decision counter
        fig.add_trace(
            go.Bar(
                x=decision_history.index,
                y=decision_history['consecutive_count'],
                marker_color=self.colors['arima'],
                name='Consecutive Readings',
                showlegend=False
            ),
            row=3, col=1
        )
        
        fig.add_hline(y=3, line_dash="dot", line_color="orange",
                     annotation_text="Action Threshold (3)", row=3, col=1)
        
        fig.update_layout(
            title="Anti-Oscillation Algorithm Performance",
            template="plotly_white",
            font=dict(family="Times New Roman", size=12),
            height=900,
            showlegend=True
        )
        
        return fig

    def export_thesis_figures(self, output_dir: str = "./thesis_figures"):
        """
        Exports all figures in publication-ready formats
        """
        import os
        os.makedirs(output_dir, exist_ok=True)
        
        # Generate sample data for demonstration
        dates = pd.date_range(start='2024-01-01', periods=90, freq='D')
        
        # Sample accuracy data
        accuracy_data = pd.DataFrame({
            'lstm_cpu_accuracy': 0.85 + 0.1 * np.random.random(90) + np.linspace(0, 0.08, 90),
            'random_forest_cpu_accuracy': 0.82 + 0.08 * np.random.random(90) + np.linspace(0, 0.06, 90),
            'arima_cpu_accuracy': 0.80 + 0.12 * np.random.random(90),
            'ensemble_cpu_accuracy': 0.88 + 0.08 * np.random.random(90) + np.linspace(0, 0.055, 90),
            'lstm_memory_accuracy': 0.83 + 0.1 * np.random.random(90) + np.linspace(0, 0.07, 90),
            'random_forest_memory_accuracy': 0.81 + 0.08 * np.random.random(90) + np.linspace(0, 0.05, 90),
            'arima_memory_accuracy': 0.78 + 0.12 * np.random.random(90),
            'ensemble_memory_accuracy': 0.86 + 0.08 * np.random.random(90) + np.linspace(0, 0.06, 90),
            'ensemble_confidence': 0.75 + 0.2 * np.random.random(90)
        }, index=dates)
        
        # Export model comparison
        fig1 = self.generate_model_accuracy_timeline(accuracy_data)
        fig1.write_html(f"{output_dir}/model_accuracy_evolution.html")
        fig1.write_image(f"{output_dir}/model_accuracy_evolution.png", width=1200, height=800, scale=2)
        
        print(f"Thesis visualization figures exported to {output_dir}/")
        print("Files generated:")
        print("- model_accuracy_evolution.html (interactive)")
        print("- model_accuracy_evolution.png (publication quality)")

if __name__ == "__main__":
    viz_engine = ThesisVisualizationEngine()
    viz_engine.export_thesis_figures()