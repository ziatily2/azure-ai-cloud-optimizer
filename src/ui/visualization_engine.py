#!/usr/bin/env python3
"""
Advanced Visualization Engine
Comprehensive data visualization and charting capabilities for the Azure Cloud Optimizer
"""

import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
import asyncio
import numpy as np
import pandas as pd

from ..config.basic_config import get_config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ChartType(Enum):
    """Chart types supported by the visualization engine"""
    LINE = "line"
    BAR = "bar"
    PIE = "pie"
    DOUGHNUT = "doughnut"
    SCATTER = "scatter"
    AREA = "area"
    HEATMAP = "heatmap"
    GAUGE = "gauge"
    RADAR = "radar"
    BUBBLE = "bubble"
    TREEMAP = "treemap"
    HISTOGRAM = "histogram"
    BOX_PLOT = "boxplot"
    CANDLESTICK = "candlestick"
    FUNNEL = "funnel"

class ColorTheme(Enum):
    """Color themes for visualizations"""
    AZURE = "azure"
    DARK = "dark"
    LIGHT = "light"
    CORPORATE = "corporate"
    RAINBOW = "rainbow"
    MONOCHROME = "monochrome"

@dataclass
class ChartConfiguration:
    """Chart configuration settings"""
    chart_type: ChartType
    title: str
    subtitle: Optional[str] = None
    width: int = 800
    height: int = 400
    color_theme: ColorTheme = ColorTheme.AZURE
    show_legend: bool = True
    show_grid: bool = True
    show_tooltips: bool = True
    animation_enabled: bool = True
    responsive: bool = True
    export_enabled: bool = True
    zoom_enabled: bool = False
    pan_enabled: bool = False
    custom_colors: Optional[List[str]] = None
    x_axis_label: Optional[str] = None
    y_axis_label: Optional[str] = None
    data_labels: bool = False
    stacked: bool = False

@dataclass
class ChartData:
    """Chart data structure"""
    labels: List[str]
    datasets: List[Dict[str, Any]]
    metadata: Optional[Dict[str, Any]] = None

@dataclass
class Visualization:
    """Complete visualization object"""
    chart_id: str
    config: ChartConfiguration
    data: ChartData
    created_at: datetime
    updated_at: datetime
    filters: Dict[str, Any]
    drill_down_config: Optional[Dict[str, Any]] = None

class VisualizationEngine:
    """Advanced visualization engine for creating interactive charts and dashboards"""
    
    def __init__(self):
        self.config = get_config()
        
        # Chart storage
        self.visualizations: Dict[str, Visualization] = {}
        
        # Color palettes
        self.color_palettes = {
            ColorTheme.AZURE: [
                "#0078D4", "#106EBE", "#005A9E", "#004578", "#003966",
                "#40E0D0", "#00CED1", "#20B2AA", "#008B8B", "#2F4F4F"
            ],
            ColorTheme.DARK: [
                "#2E2E2E", "#404040", "#525252", "#666666", "#808080",
                "#999999", "#B3B3B3", "#CCCCCC", "#E6E6E6", "#FFFFFF"
            ],
            ColorTheme.LIGHT: [
                "#E3F2FD", "#BBDEFB", "#90CAF9", "#64B5F6", "#42A5F5",
                "#2196F3", "#1E88E5", "#1976D2", "#1565C0", "#0D47A1"
            ],
            ColorTheme.CORPORATE: [
                "#1F4E79", "#2E75B6", "#4A90C2", "#7FB069", "#8FBC8F",
                "#F4A460", "#DDA0DD", "#98FB98", "#F0E68C", "#FFB6C1"
            ],
            ColorTheme.RAINBOW: [
                "#FF6B6B", "#4ECDC4", "#45B7D1", "#96CEB4", "#FFEAA7",
                "#DDA0DD", "#98D8C8", "#F7DC6F", "#BB8FCE", "#85C1E9"
            ],
            ColorTheme.MONOCHROME: [
                "#000000", "#1A1A1A", "#333333", "#4D4D4D", "#666666",
                "#808080", "#999999", "#B3B3B3", "#CCCCCC", "#E6E6E6"
            ]
        }
        
        # Chart templates
        self.chart_templates = self._initialize_chart_templates()
        
        logger.info("Visualization Engine initialized")
    
    def _initialize_chart_templates(self) -> Dict[str, Dict[str, Any]]:
        """Initialize pre-built chart templates"""
        return {
            "cost_trend": {
                "type": ChartType.LINE,
                "title": "Cost Trend Analysis",
                "x_axis": "time",
                "y_axis": "cost",
                "color_theme": ColorTheme.AZURE
            },
            "resource_distribution": {
                "type": ChartType.PIE,
                "title": "Resource Distribution",
                "color_theme": ColorTheme.CORPORATE
            },
            "performance_metrics": {
                "type": ChartType.RADAR,
                "title": "Performance Metrics",
                "color_theme": ColorTheme.AZURE
            },
            "vm_utilization": {
                "type": ChartType.BAR,
                "title": "VM Utilization",
                "x_axis": "VM Instance",
                "y_axis": "Utilization %",
                "color_theme": ColorTheme.LIGHT
            },
            "cost_optimization_savings": {
                "type": ChartType.AREA,
                "title": "Cost Optimization Savings",
                "x_axis": "Date",
                "y_axis": "Savings ($)",
                "color_theme": ColorTheme.AZURE
            }
        }
    
    def create_chart(self, chart_id: str, chart_type: ChartType, title: str,
                    data: Dict[str, Any], config: Optional[Dict[str, Any]] = None) -> Optional[str]:
        """Create a new chart visualization"""
        try:
            # Create chart configuration
            chart_config = ChartConfiguration(
                chart_type=chart_type,
                title=title,
                **(config or {})
            )
            
            # Process data
            chart_data = self._process_chart_data(data, chart_type)
            
            # Create visualization
            visualization = Visualization(
                chart_id=chart_id,
                config=chart_config,
                data=chart_data,
                created_at=datetime.now(),
                updated_at=datetime.now(),
                filters={}
            )
            
            self.visualizations[chart_id] = visualization
            
            logger.info(f"Chart {chart_id} created successfully")
            return chart_id
            
        except Exception as e:
            logger.error(f"Error creating chart {chart_id}: {e}")
            return None
    
    def _process_chart_data(self, raw_data: Dict[str, Any], chart_type: ChartType) -> ChartData:
        """Process raw data into chart-ready format"""
        try:
            labels = raw_data.get("labels", [])
            datasets = []
            
            if chart_type in [ChartType.LINE, ChartType.BAR, ChartType.AREA]:
                # Single or multiple series data
                if "data" in raw_data:
                    datasets.append({
                        "label": raw_data.get("label", "Data"),
                        "data": raw_data["data"],
                        "backgroundColor": self._get_colors(1)[0],
                        "borderColor": self._get_colors(1)[0],
                        "fill": chart_type == ChartType.AREA
                    })
                elif "datasets" in raw_data:
                    colors = self._get_colors(len(raw_data["datasets"]))
                    for i, dataset in enumerate(raw_data["datasets"]):
                        datasets.append({
                            "label": dataset.get("label", f"Series {i+1}"),
                            "data": dataset["data"],
                            "backgroundColor": colors[i],
                            "borderColor": colors[i],
                            "fill": chart_type == ChartType.AREA
                        })
            
            elif chart_type in [ChartType.PIE, ChartType.DOUGHNUT]:
                # Pie chart data
                data_values = raw_data.get("data", [])
                colors = self._get_colors(len(data_values))
                datasets.append({
                    "data": data_values,
                    "backgroundColor": colors,
                    "borderColor": "#ffffff",
                    "borderWidth": 2
                })
            
            elif chart_type == ChartType.SCATTER:
                # Scatter plot data
                datasets.append({
                    "label": raw_data.get("label", "Scatter Data"),
                    "data": raw_data.get("data", []),
                    "backgroundColor": self._get_colors(1)[0],
                    "borderColor": self._get_colors(1)[0]
                })
            
            elif chart_type == ChartType.HEATMAP:
                # Heatmap data
                datasets.append({
                    "label": raw_data.get("label", "Heatmap"),
                    "data": raw_data.get("data", []),
                    "backgroundColor": self._generate_heatmap_colors(raw_data.get("data", []))
                })
            
            return ChartData(
                labels=labels,
                datasets=datasets,
                metadata=raw_data.get("metadata")
            )
            
        except Exception as e:
            logger.error(f"Error processing chart data: {e}")
            return ChartData(labels=[], datasets=[])
    
    def _get_colors(self, count: int, theme: ColorTheme = ColorTheme.AZURE) -> List[str]:
        """Get color palette for charts"""
        palette = self.color_palettes[theme]
        if count <= len(palette):
            return palette[:count]
        else:
            # Repeat palette if more colors needed
            return (palette * ((count // len(palette)) + 1))[:count]
    
    def _generate_heatmap_colors(self, data: List[List[float]]) -> List[List[str]]:
        """Generate colors for heatmap based on data values"""
        try:
            flat_data = [val for row in data for val in row if isinstance(val, (int, float))]
            if not flat_data:
                return []
            
            min_val = min(flat_data)
            max_val = max(flat_data)
            
            colors = []
            for row in data:
                color_row = []
                for val in row:
                    if isinstance(val, (int, float)):
                        # Normalize value to 0-1 range
                        normalized = (val - min_val) / (max_val - min_val) if max_val != min_val else 0
                        # Convert to heatmap color
                        intensity = int(255 * normalized)
                        color = f"rgba(0, 123, 212, {0.1 + 0.9 * normalized})"
                        color_row.append(color)
                    else:
                        color_row.append("rgba(0, 0, 0, 0)")
                colors.append(color_row)
            
            return colors
            
        except Exception as e:
            logger.error(f"Error generating heatmap colors: {e}")
            return []
    
    def update_chart_data(self, chart_id: str, new_data: Dict[str, Any]) -> bool:
        """Update existing chart with new data"""
        try:
            if chart_id not in self.visualizations:
                logger.error(f"Chart {chart_id} not found")
                return False
            
            visualization = self.visualizations[chart_id]
            
            # Process new data
            chart_data = self._process_chart_data(new_data, visualization.config.chart_type)
            
            # Update visualization
            visualization.data = chart_data
            visualization.updated_at = datetime.now()
            
            logger.info(f"Chart {chart_id} data updated successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error updating chart {chart_id}: {e}")
            return False
    
    def apply_filter(self, chart_id: str, filters: Dict[str, Any]) -> bool:
        """Apply filters to chart data"""
        try:
            if chart_id not in self.visualizations:
                logger.error(f"Chart {chart_id} not found")
                return False
            
            visualization = self.visualizations[chart_id]
            visualization.filters.update(filters)
            visualization.updated_at = datetime.now()
            
            # Apply filters to data (simplified implementation)
            self._apply_data_filters(visualization)
            
            logger.info(f"Filters applied to chart {chart_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error applying filters to chart {chart_id}: {e}")
            return False
    
    def _apply_data_filters(self, visualization: Visualization):
        """Apply filters to visualization data"""
        try:
            filters = visualization.filters
            if not filters:
                return
            
            # Example filter implementations
            if "date_range" in filters:
                date_start = filters["date_range"].get("start")
                date_end = filters["date_range"].get("end")
                # Filter data by date range (simplified)
                logger.info(f"Applied date filter: {date_start} to {date_end}")
            
            if "value_range" in filters:
                min_val = filters["value_range"].get("min")
                max_val = filters["value_range"].get("max")
                # Filter data by value range (simplified)
                logger.info(f"Applied value filter: {min_val} to {max_val}")
            
        except Exception as e:
            logger.error(f"Error applying data filters: {e}")
    
    def create_dashboard(self, dashboard_id: str, chart_ids: List[str], 
                        layout: Dict[str, Any] = None) -> Dict[str, Any]:
        """Create a dashboard with multiple visualizations"""
        try:
            dashboard = {
                "dashboard_id": dashboard_id,
                "charts": [],
                "layout": layout or {"type": "grid", "columns": 2},
                "created_at": datetime.now().isoformat(),
                "filters": {}
            }
            
            for chart_id in chart_ids:
                if chart_id in self.visualizations:
                    visualization = self.visualizations[chart_id]
                    dashboard["charts"].append({
                        "chart_id": chart_id,
                        "config": asdict(visualization.config),
                        "data": asdict(visualization.data)
                    })
            
            logger.info(f"Dashboard {dashboard_id} created with {len(dashboard['charts'])} charts")
            return dashboard
            
        except Exception as e:
            logger.error(f"Error creating dashboard {dashboard_id}: {e}")
            return {}
    
    def export_chart(self, chart_id: str, format: str = "json") -> Optional[str]:
        """Export chart data in various formats"""
        try:
            if chart_id not in self.visualizations:
                logger.error(f"Chart {chart_id} not found")
                return None
            
            visualization = self.visualizations[chart_id]
            
            if format.lower() == "json":
                export_data = {
                    "chart_id": chart_id,
                    "config": asdict(visualization.config),
                    "data": asdict(visualization.data),
                    "metadata": {
                        "created_at": visualization.created_at.isoformat(),
                        "updated_at": visualization.updated_at.isoformat(),
                        "exported_at": datetime.now().isoformat()
                    }
                }
                return json.dumps(export_data, indent=2, default=str)
            
            elif format.lower() == "csv":
                # Convert chart data to CSV format
                csv_data = self._convert_to_csv(visualization.data)
                return csv_data
            
            else:
                logger.error(f"Unsupported export format: {format}")
                return None
            
        except Exception as e:
            logger.error(f"Error exporting chart {chart_id}: {e}")
            return None
    
    def _convert_to_csv(self, chart_data: ChartData) -> str:
        """Convert chart data to CSV format"""
        try:
            import io
            import csv
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write header
            if chart_data.datasets:
                header = ["Label"] + [dataset.get("label", f"Series {i+1}") 
                                    for i, dataset in enumerate(chart_data.datasets)]
                writer.writerow(header)
                
                # Write data rows
                for i, label in enumerate(chart_data.labels):
                    row = [label]
                    for dataset in chart_data.datasets:
                        data = dataset.get("data", [])
                        row.append(data[i] if i < len(data) else "")
                    writer.writerow(row)
            
            return output.getvalue()
            
        except Exception as e:
            logger.error(f"Error converting to CSV: {e}")
            return ""
    
    def generate_chart_config_js(self, chart_id: str) -> str:
        """Generate Chart.js configuration for frontend"""
        try:
            if chart_id not in self.visualizations:
                return "{}"
            
            visualization = self.visualizations[chart_id]
            config = visualization.config
            data = visualization.data
            
            chart_config = {
                "type": config.chart_type.value,
                "data": {
                    "labels": data.labels,
                    "datasets": data.datasets
                },
                "options": {
                    "responsive": config.responsive,
                    "plugins": {
                        "title": {
                            "display": True,
                            "text": config.title
                        },
                        "legend": {
                            "display": config.show_legend
                        },
                        "tooltip": {
                            "enabled": config.show_tooltips
                        }
                    },
                    "scales": self._get_scales_config(config),
                    "animation": {
                        "duration": 1000 if config.animation_enabled else 0
                    }
                }
            }
            
            if config.subtitle:
                chart_config["options"]["plugins"]["subtitle"] = {
                    "display": True,
                    "text": config.subtitle
                }
            
            return json.dumps(chart_config, indent=2)
            
        except Exception as e:
            logger.error(f"Error generating Chart.js config for {chart_id}: {e}")
            return "{}"
    
    def _get_scales_config(self, config: ChartConfiguration) -> Dict[str, Any]:
        """Get scales configuration for Chart.js"""
        if config.chart_type in [ChartType.PIE, ChartType.DOUGHNUT, ChartType.RADAR]:
            return {}
        
        scales = {}
        
        if config.chart_type in [ChartType.LINE, ChartType.BAR, ChartType.AREA, ChartType.SCATTER]:
            scales["x"] = {
                "display": True,
                "grid": {
                    "display": config.show_grid
                }
            }
            scales["y"] = {
                "display": True,
                "grid": {
                    "display": config.show_grid
                }
            }
            
            if config.x_axis_label:
                scales["x"]["title"] = {
                    "display": True,
                    "text": config.x_axis_label
                }
            
            if config.y_axis_label:
                scales["y"]["title"] = {
                    "display": True,
                    "text": config.y_axis_label
                }
        
        return scales
    
    def get_chart_html(self, chart_id: str) -> str:
        """Generate complete HTML for chart display"""
        try:
            if chart_id not in self.visualizations:
                return "<div>Chart not found</div>"
            
            visualization = self.visualizations[chart_id]
            config_js = self.generate_chart_config_js(chart_id)
            
            html = f"""
            <div class="chart-container" style="width: {visualization.config.width}px; height: {visualization.config.height}px;">
                <canvas id="{chart_id}"></canvas>
            </div>
            <script>
                const ctx_{chart_id} = document.getElementById('{chart_id}').getContext('2d');
                const chart_{chart_id} = new Chart(ctx_{chart_id}, {config_js});
            </script>
            """
            
            return html
            
        except Exception as e:
            logger.error(f"Error generating HTML for chart {chart_id}: {e}")
            return "<div>Error generating chart</div>"
    
    def get_visualization_statistics(self) -> Dict[str, Any]:
        """Get visualization engine statistics"""
        try:
            chart_types = {}
            for viz in self.visualizations.values():
                chart_type = viz.config.chart_type.value
                chart_types[chart_type] = chart_types.get(chart_type, 0) + 1
            
            return {
                "visualization_engine_status": {
                    "total_visualizations": len(self.visualizations),
                    "chart_types_distribution": chart_types,
                    "available_themes": [theme.value for theme in ColorTheme],
                    "supported_chart_types": [chart_type.value for chart_type in ChartType],
                    "templates_available": len(self.chart_templates)
                },
                "recent_activity": {
                    "charts_created_today": len([
                        viz for viz in self.visualizations.values()
                        if viz.created_at.date() == datetime.now().date()
                    ]),
                    "charts_updated_today": len([
                        viz for viz in self.visualizations.values()
                        if viz.updated_at.date() == datetime.now().date()
                    ])
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting visualization statistics: {e}")
            return {"error": str(e)}


# Global visualization engine instance
visualization_engine: Optional[VisualizationEngine] = None

def get_visualization_engine() -> VisualizationEngine:
    """Get global visualization engine instance"""
    global visualization_engine
    if visualization_engine is None:
        visualization_engine = VisualizationEngine()
    return visualization_engine