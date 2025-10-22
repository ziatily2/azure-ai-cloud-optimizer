#!/usr/bin/env python3
"""
UI Components Factory
Reusable UI components for building modern, responsive interfaces
"""

import logging
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Union
from dataclasses import dataclass, asdict
from enum import Enum
import uuid

from ..config.basic_config import get_config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ComponentType(Enum):
    """UI component types"""
    BUTTON = "button"
    CARD = "card"
    TABLE = "table"
    FORM = "form"
    MODAL = "modal"
    ALERT = "alert"
    PROGRESS_BAR = "progress_bar"
    TABS = "tabs"
    ACCORDION = "accordion"
    SIDEBAR = "sidebar"
    NAVBAR = "navbar"
    DROPDOWN = "dropdown"
    BREADCRUMB = "breadcrumb"
    PAGINATION = "pagination"
    TOOLTIP = "tooltip"
    BADGE = "badge"
    SPINNER = "spinner"
    TOGGLE = "toggle"
    SLIDER = "slider"
    DATE_PICKER = "date_picker"

class ComponentTheme(Enum):
    """Component themes"""
    PRIMARY = "primary"
    SECONDARY = "secondary"
    SUCCESS = "success"
    WARNING = "warning"
    DANGER = "danger"
    INFO = "info"
    LIGHT = "light"
    DARK = "dark"

class ComponentSize(Enum):
    """Component sizes"""
    SMALL = "sm"
    MEDIUM = "md"
    LARGE = "lg"
    EXTRA_LARGE = "xl"

@dataclass
class ComponentConfig:
    """Component configuration"""
    component_id: str
    component_type: ComponentType
    theme: ComponentTheme = ComponentTheme.PRIMARY
    size: ComponentSize = ComponentSize.MEDIUM
    disabled: bool = False
    visible: bool = True
    custom_classes: List[str] = None
    attributes: Dict[str, str] = None
    styles: Dict[str, str] = None

class UIComponentFactory:
    """Factory for creating reusable UI components"""
    
    def __init__(self):
        self.config = get_config()
        
        # Component storage
        self.components: Dict[str, Dict[str, Any]] = {}
        
        # Component templates
        self.templates = self._initialize_templates()
        
        logger.info("UI Component Factory initialized")
    
    def _initialize_templates(self) -> Dict[str, Dict[str, Any]]:
        """Initialize component templates"""
        return {
            "metric_card": {
                "type": ComponentType.CARD,
                "template": """
                <div class="metric-card {theme} {size}">
                    <div class="metric-card-header">
                        <h5 class="metric-title">{title}</h5>
                        {icon}
                    </div>
                    <div class="metric-card-body">
                        <div class="metric-value">{value}</div>
                        <div class="metric-change {change_class}">{change}</div>
                        <div class="metric-description">{description}</div>
                    </div>
                </div>
                """,
                "styles": """
                .metric-card {
                    background: white;
                    border-radius: 8px;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                    padding: 20px;
                    margin: 10px;
                    transition: transform 0.2s;
                }
                .metric-card:hover {
                    transform: translateY(-2px);
                }
                .metric-value {
                    font-size: 2.5rem;
                    font-weight: bold;
                    color: #0078D4;
                }
                .metric-change.positive {
                    color: #28a745;
                }
                .metric-change.negative {
                    color: #dc3545;
                }
                """
            },
            "data_table": {
                "type": ComponentType.TABLE,
                "template": """
                <div class="data-table-container">
                    <div class="table-header">
                        <h4>{title}</h4>
                        <div class="table-actions">
                            {actions}
                        </div>
                    </div>
                    <div class="table-filters">
                        {filters}
                    </div>
                    <table class="data-table {theme} {size}">
                        <thead>
                            {headers}
                        </thead>
                        <tbody>
                            {rows}
                        </tbody>
                    </table>
                    <div class="table-footer">
                        {pagination}
                    </div>
                </div>
                """,
                "styles": """
                .data-table {
                    width: 100%;
                    border-collapse: collapse;
                    background: white;
                    border-radius: 8px;
                    overflow: hidden;
                    box-shadow: 0 2px 4px rgba(0,0,0,0.1);
                }
                .data-table th, .data-table td {
                    padding: 12px;
                    text-align: left;
                    border-bottom: 1px solid #e0e0e0;
                }
                .data-table th {
                    background-color: #f5f5f5;
                    font-weight: 600;
                }
                .data-table tbody tr:hover {
                    background-color: #f8f9fa;
                }
                """
            },
            "alert_banner": {
                "type": ComponentType.ALERT,
                "template": """
                <div class="alert alert-{theme} {size}" role="alert">
                    <div class="alert-content">
                        {icon}
                        <div class="alert-text">
                            <div class="alert-title">{title}</div>
                            <div class="alert-message">{message}</div>
                        </div>
                    </div>
                    {close_button}
                </div>
                """,
                "styles": """
                .alert {
                    padding: 15px;
                    margin-bottom: 20px;
                    border: 1px solid transparent;
                    border-radius: 8px;
                    display: flex;
                    align-items: center;
                }
                .alert-primary {
                    background-color: #d1ecf1;
                    border-color: #bee5eb;
                    color: #0c5460;
                }
                .alert-success {
                    background-color: #d4edda;
                    border-color: #c3e6cb;
                    color: #155724;
                }
                .alert-warning {
                    background-color: #fff3cd;
                    border-color: #ffeaa7;
                    color: #856404;
                }
                .alert-danger {
                    background-color: #f8d7da;
                    border-color: #f5c6cb;
                    color: #721c24;
                }
                """
            },
            "progress_indicator": {
                "type": ComponentType.PROGRESS_BAR,
                "template": """
                <div class="progress-container">
                    <div class="progress-label">
                        <span>{label}</span>
                        <span class="progress-percentage">{percentage}%</span>
                    </div>
                    <div class="progress-bar-wrapper">
                        <div class="progress-bar progress-{theme}" 
                             style="width: {percentage}%;" 
                             role="progressbar">
                        </div>
                    </div>
                </div>
                """,
                "styles": """
                .progress-container {
                    margin: 10px 0;
                }
                .progress-label {
                    display: flex;
                    justify-content: space-between;
                    margin-bottom: 5px;
                    font-size: 14px;
                    font-weight: 500;
                }
                .progress-bar-wrapper {
                    background-color: #e9ecef;
                    border-radius: 4px;
                    height: 20px;
                    overflow: hidden;
                }
                .progress-bar {
                    height: 100%;
                    transition: width 0.6s ease;
                }
                .progress-primary { background-color: #0078D4; }
                .progress-success { background-color: #28a745; }
                .progress-warning { background-color: #ffc107; }
                .progress-danger { background-color: #dc3545; }
                """
            },
            "navigation_tabs": {
                "type": ComponentType.TABS,
                "template": """
                <div class="nav-tabs-container">
                    <ul class="nav nav-tabs {theme}">
                        {tab_headers}
                    </ul>
                    <div class="tab-content">
                        {tab_contents}
                    </div>
                </div>
                """,
                "styles": """
                .nav-tabs {
                    display: flex;
                    border-bottom: 2px solid #e9ecef;
                    list-style: none;
                    padding: 0;
                    margin: 0;
                }
                .nav-tabs li {
                    margin-right: 5px;
                }
                .nav-tabs a {
                    display: block;
                    padding: 12px 20px;
                    text-decoration: none;
                    color: #6c757d;
                    border: 1px solid transparent;
                    border-bottom: none;
                    border-radius: 8px 8px 0 0;
                    transition: all 0.3s;
                }
                .nav-tabs a:hover {
                    background-color: #f8f9fa;
                    color: #495057;
                }
                .nav-tabs a.active {
                    background-color: white;
                    color: #0078D4;
                    border-color: #e9ecef;
                    border-bottom: 2px solid white;
                    margin-bottom: -2px;
                }
                .tab-content {
                    padding: 20px;
                    background: white;
                    border-radius: 0 8px 8px 8px;
                }
                """
            }
        }
    
    def create_component(self, component_type: ComponentType, component_id: str = None,
                        config: Dict[str, Any] = None, data: Dict[str, Any] = None) -> str:
        """Create a UI component"""
        try:
            if not component_id:
                component_id = f"{component_type.value}_{uuid.uuid4().hex[:8]}"
            
            component_config = ComponentConfig(
                component_id=component_id,
                component_type=component_type,
                **(config or {})
            )
            
            # Generate component HTML
            html = self._generate_component_html(component_config, data or {})
            
            # Store component
            self.components[component_id] = {
                "config": asdict(component_config),
                "data": data or {},
                "html": html,
                "created_at": datetime.now().isoformat()
            }
            
            logger.info(f"Component {component_id} created successfully")
            return component_id
            
        except Exception as e:
            logger.error(f"Error creating component: {e}")
            return ""
    
    def _generate_component_html(self, config: ComponentConfig, data: Dict[str, Any]) -> str:
        """Generate HTML for component"""
        try:
            component_type = config.component_type
            
            if component_type == ComponentType.BUTTON:
                return self._create_button(config, data)
            elif component_type == ComponentType.CARD:
                return self._create_card(config, data)
            elif component_type == ComponentType.TABLE:
                return self._create_table(config, data)
            elif component_type == ComponentType.FORM:
                return self._create_form(config, data)
            elif component_type == ComponentType.MODAL:
                return self._create_modal(config, data)
            elif component_type == ComponentType.ALERT:
                return self._create_alert(config, data)
            elif component_type == ComponentType.PROGRESS_BAR:
                return self._create_progress_bar(config, data)
            elif component_type == ComponentType.TABS:
                return self._create_tabs(config, data)
            else:
                return f'<div class="component-placeholder">Component type {component_type.value} not implemented</div>'
                
        except Exception as e:
            logger.error(f"Error generating component HTML: {e}")
            return '<div class="component-error">Error generating component</div>'
    
    def _create_button(self, config: ComponentConfig, data: Dict[str, Any]) -> str:
        """Create button component"""
        text = data.get("text", "Button")
        action = data.get("action", "")
        icon = data.get("icon", "")
        
        icon_html = f'<i class="{icon}"></i> ' if icon else ""
        
        return f"""
        <button id="{config.component_id}" 
                class="btn btn-{config.theme.value} btn-{config.size.value}" 
                onclick="{action}"
                {"disabled" if config.disabled else ""}>
            {icon_html}{text}
        </button>
        """
    
    def _create_card(self, config: ComponentConfig, data: Dict[str, Any]) -> str:
        """Create card component"""
        title = data.get("title", "")
        content = data.get("content", "")
        header = data.get("header", "")
        footer = data.get("footer", "")
        
        header_html = f'<div class="card-header">{header}</div>' if header else ""
        footer_html = f'<div class="card-footer">{footer}</div>' if footer else ""
        
        return f"""
        <div id="{config.component_id}" class="card card-{config.theme.value}">
            {header_html}
            <div class="card-body">
                <h5 class="card-title">{title}</h5>
                <div class="card-content">{content}</div>
            </div>
            {footer_html}
        </div>
        """
    
    def _create_table(self, config: ComponentConfig, data: Dict[str, Any]) -> str:
        """Create table component"""
        headers = data.get("headers", [])
        rows = data.get("rows", [])
        title = data.get("title", "")
        
        header_html = ""
        if headers:
            header_cells = "".join([f"<th>{header}</th>" for header in headers])
            header_html = f"<tr>{header_cells}</tr>"
        
        rows_html = ""
        for row in rows:
            cells = "".join([f"<td>{cell}</td>" for cell in row])
            rows_html += f"<tr>{cells}</tr>"
        
        title_html = f'<h4 class="table-title">{title}</h4>' if title else ""
        
        return f"""
        <div id="{config.component_id}" class="table-container">
            {title_html}
            <table class="table table-{config.theme.value}">
                <thead>{header_html}</thead>
                <tbody>{rows_html}</tbody>
            </table>
        </div>
        """
    
    def _create_form(self, config: ComponentConfig, data: Dict[str, Any]) -> str:
        """Create form component"""
        fields = data.get("fields", [])
        title = data.get("title", "")
        submit_text = data.get("submit_text", "Submit")
        
        fields_html = ""
        for field in fields:
            field_type = field.get("type", "text")
            field_name = field.get("name", "")
            field_label = field.get("label", "")
            field_placeholder = field.get("placeholder", "")
            field_required = "required" if field.get("required", False) else ""
            
            fields_html += f"""
            <div class="form-group">
                <label for="{field_name}">{field_label}</label>
                <input type="{field_type}" 
                       id="{field_name}" 
                       name="{field_name}" 
                       class="form-control" 
                       placeholder="{field_placeholder}"
                       {field_required}>
            </div>
            """
        
        title_html = f'<h4 class="form-title">{title}</h4>' if title else ""
        
        return f"""
        <div id="{config.component_id}" class="form-container">
            {title_html}
            <form>
                {fields_html}
                <button type="submit" class="btn btn-{config.theme.value}">{submit_text}</button>
            </form>
        </div>
        """
    
    def _create_modal(self, config: ComponentConfig, data: Dict[str, Any]) -> str:
        """Create modal component"""
        title = data.get("title", "Modal")
        content = data.get("content", "")
        size = data.get("size", "medium")
        
        return f"""
        <div id="{config.component_id}" class="modal fade" tabindex="-1">
            <div class="modal-dialog modal-{size}">
                <div class="modal-content">
                    <div class="modal-header">
                        <h5 class="modal-title">{title}</h5>
                        <button type="button" class="btn-close" data-bs-dismiss="modal"></button>
                    </div>
                    <div class="modal-body">
                        {content}
                    </div>
                    <div class="modal-footer">
                        <button type="button" class="btn btn-secondary" data-bs-dismiss="modal">Close</button>
                        <button type="button" class="btn btn-{config.theme.value}">Save changes</button>
                    </div>
                </div>
            </div>
        </div>
        """
    
    def _create_alert(self, config: ComponentConfig, data: Dict[str, Any]) -> str:
        """Create alert component"""
        message = data.get("message", "Alert message")
        title = data.get("title", "")
        dismissible = data.get("dismissible", True)
        icon = data.get("icon", "")
        
        title_html = f'<h5 class="alert-title">{title}</h5>' if title else ""
        icon_html = f'<i class="{icon}"></i> ' if icon else ""
        close_html = '<button type="button" class="btn-close" data-bs-dismiss="alert"></button>' if dismissible else ""
        
        return f"""
        <div id="{config.component_id}" class="alert alert-{config.theme.value} {"alert-dismissible" if dismissible else ""}" role="alert">
            {icon_html}
            <div class="alert-content">
                {title_html}
                <div class="alert-message">{message}</div>
            </div>
            {close_html}
        </div>
        """
    
    def _create_progress_bar(self, config: ComponentConfig, data: Dict[str, Any]) -> str:
        """Create progress bar component"""
        percentage = data.get("percentage", 0)
        label = data.get("label", "Progress")
        show_percentage = data.get("show_percentage", True)
        
        percentage_html = f'<span class="progress-percentage">{percentage}%</span>' if show_percentage else ""
        
        return f"""
        <div id="{config.component_id}" class="progress-container">
            <div class="progress-label">
                <span>{label}</span>
                {percentage_html}
            </div>
            <div class="progress">
                <div class="progress-bar bg-{config.theme.value}" 
                     role="progressbar" 
                     style="width: {percentage}%"
                     aria-valuenow="{percentage}" 
                     aria-valuemin="0" 
                     aria-valuemax="100">
                </div>
            </div>
        </div>
        """
    
    def _create_tabs(self, config: ComponentConfig, data: Dict[str, Any]) -> str:
        """Create tabs component"""
        tabs = data.get("tabs", [])
        
        nav_items = ""
        tab_contents = ""
        
        for i, tab in enumerate(tabs):
            tab_id = f"{config.component_id}_tab_{i}"
            active_class = "active" if i == 0 else ""
            
            nav_items += f"""
            <li class="nav-item">
                <a class="nav-link {active_class}" 
                   data-bs-toggle="tab" 
                   href="#{tab_id}">{tab.get('title', f'Tab {i+1}')}</a>
            </li>
            """
            
            tab_contents += f"""
            <div class="tab-pane fade {"show active" if i == 0 else ""}" id="{tab_id}">
                {tab.get('content', '')}
            </div>
            """
        
        return f"""
        <div id="{config.component_id}" class="tabs-container">
            <ul class="nav nav-tabs">
                {nav_items}
            </ul>
            <div class="tab-content">
                {tab_contents}
            </div>
        </div>
        """
    
    def update_component(self, component_id: str, data: Dict[str, Any]) -> bool:
        """Update existing component with new data"""
        try:
            if component_id not in self.components:
                logger.error(f"Component {component_id} not found")
                return False
            
            component = self.components[component_id]
            component["data"].update(data)
            
            # Regenerate HTML
            config = ComponentConfig(**component["config"])
            component["html"] = self._generate_component_html(config, component["data"])
            component["updated_at"] = datetime.now().isoformat()
            
            logger.info(f"Component {component_id} updated successfully")
            return True
            
        except Exception as e:
            logger.error(f"Error updating component {component_id}: {e}")
            return False
    
    def get_component_html(self, component_id: str) -> str:
        """Get HTML for component"""
        try:
            if component_id in self.components:
                return self.components[component_id]["html"]
            else:
                return f'<div class="component-error">Component {component_id} not found</div>'
                
        except Exception as e:
            logger.error(f"Error getting component HTML: {e}")
            return '<div class="component-error">Error retrieving component</div>'
    
    def get_component_styles(self) -> str:
        """Get CSS styles for all components"""
        return """
        <style>
        /* Base Component Styles */
        .btn {
            display: inline-block;
            padding: 0.375rem 0.75rem;
            margin-bottom: 0;
            font-size: 1rem;
            font-weight: 400;
            line-height: 1.5;
            text-align: center;
            white-space: nowrap;
            vertical-align: middle;
            cursor: pointer;
            border: 1px solid transparent;
            border-radius: 0.375rem;
            text-decoration: none;
            transition: all 0.15s ease-in-out;
        }
        
        .btn-primary { background-color: #0078D4; border-color: #0078D4; color: white; }
        .btn-secondary { background-color: #6c757d; border-color: #6c757d; color: white; }
        .btn-success { background-color: #28a745; border-color: #28a745; color: white; }
        .btn-warning { background-color: #ffc107; border-color: #ffc107; color: #212529; }
        .btn-danger { background-color: #dc3545; border-color: #dc3545; color: white; }
        .btn-info { background-color: #17a2b8; border-color: #17a2b8; color: white; }
        
        .btn:hover { opacity: 0.8; }
        .btn:disabled { opacity: 0.65; cursor: not-allowed; }
        
        .btn-sm { padding: 0.25rem 0.5rem; font-size: 0.875rem; }
        .btn-lg { padding: 0.5rem 1rem; font-size: 1.25rem; }
        
        .card {
            background: white;
            border: 1px solid rgba(0,0,0,0.125);
            border-radius: 0.375rem;
            box-shadow: 0 0.125rem 0.25rem rgba(0,0,0,0.075);
            margin-bottom: 1rem;
        }
        
        .card-header, .card-footer {
            padding: 0.75rem 1rem;
            background-color: rgba(0,0,0,0.03);
            border-bottom: 1px solid rgba(0,0,0,0.125);
        }
        
        .card-body {
            padding: 1rem;
        }
        
        .card-title {
            margin-bottom: 0.75rem;
            font-size: 1.25rem;
            font-weight: 500;
        }
        
        .table {
            width: 100%;
            margin-bottom: 1rem;
            color: #212529;
            border-collapse: collapse;
        }
        
        .table th, .table td {
            padding: 0.75rem;
            vertical-align: top;
            border-top: 1px solid #dee2e6;
        }
        
        .table thead th {
            vertical-align: bottom;
            border-bottom: 2px solid #dee2e6;
            background-color: #f8f9fa;
        }
        
        .form-group {
            margin-bottom: 1rem;
        }
        
        .form-control {
            display: block;
            width: 100%;
            padding: 0.375rem 0.75rem;
            font-size: 1rem;
            line-height: 1.5;
            color: #495057;
            background-color: #fff;
            border: 1px solid #ced4da;
            border-radius: 0.375rem;
            transition: border-color 0.15s ease-in-out, box-shadow 0.15s ease-in-out;
        }
        
        .form-control:focus {
            border-color: #80bdff;
            outline: 0;
            box-shadow: 0 0 0 0.2rem rgba(0, 123, 255, 0.25);
        }
        
        label {
            display: inline-block;
            margin-bottom: 0.5rem;
            font-weight: 500;
        }
        
        .alert {
            padding: 0.75rem 1rem;
            margin-bottom: 1rem;
            border: 1px solid transparent;
            border-radius: 0.375rem;
            position: relative;
        }
        
        .alert-primary { color: #084298; background-color: #cff4fc; border-color: #b6effb; }
        .alert-secondary { color: #41464b; background-color: #e2e3e5; border-color: #d3d6d8; }
        .alert-success { color: #0f5132; background-color: #d1e7dd; border-color: #badbcc; }
        .alert-warning { color: #664d03; background-color: #fff3cd; border-color: #ffecb5; }
        .alert-danger { color: #842029; background-color: #f8d7da; border-color: #f5c2c7; }
        .alert-info { color: #055160; background-color: #cff4fc; border-color: #b6effb; }
        
        .progress {
            display: flex;
            height: 1rem;
            overflow: hidden;
            background-color: #e9ecef;
            border-radius: 0.375rem;
        }
        
        .progress-bar {
            display: flex;
            flex-direction: column;
            justify-content: center;
            color: #fff;
            text-align: center;
            white-space: nowrap;
            background-color: #0078D4;
            transition: width 0.6s ease;
        }
        
        .nav-tabs {
            display: flex;
            flex-wrap: wrap;
            padding-left: 0;
            margin-bottom: 0;
            list-style: none;
            border-bottom: 1px solid #dee2e6;
        }
        
        .nav-tabs .nav-link {
            display: block;
            padding: 0.5rem 1rem;
            text-decoration: none;
            color: #495057;
            border: 1px solid transparent;
            border-top-left-radius: 0.375rem;
            border-top-right-radius: 0.375rem;
        }
        
        .nav-tabs .nav-link:hover {
            border-color: #e9ecef #e9ecef #dee2e6;
        }
        
        .nav-tabs .nav-link.active {
            color: #495057;
            background-color: #fff;
            border-color: #dee2e6 #dee2e6 #fff;
        }
        
        .tab-content {
            padding: 1rem;
        }
        
        .tab-pane {
            display: none;
        }
        
        .tab-pane.show.active {
            display: block;
        }
        </style>
        """
    
    def get_component_statistics(self) -> Dict[str, Any]:
        """Get component factory statistics"""
        try:
            component_types = {}
            for component in self.components.values():
                comp_type = component["config"]["component_type"]
                component_types[comp_type] = component_types.get(comp_type, 0) + 1
            
            return {
                "component_factory_status": {
                    "total_components": len(self.components),
                    "component_types_distribution": component_types,
                    "available_templates": len(self.templates),
                    "supported_types": [ct.value for ct in ComponentType],
                    "supported_themes": [th.value for th in ComponentTheme],
                    "supported_sizes": [sz.value for sz in ComponentSize]
                },
                "recent_activity": {
                    "components_created_today": len([
                        comp for comp in self.components.values()
                        if datetime.fromisoformat(comp["created_at"]).date() == datetime.now().date()
                    ])
                }
            }
            
        except Exception as e:
            logger.error(f"Error getting component statistics: {e}")
            return {"error": str(e)}


# Global UI factory instance
ui_factory: Optional[UIComponentFactory] = None

def get_ui_factory() -> UIComponentFactory:
    """Get global UI component factory instance"""
    global ui_factory
    if ui_factory is None:
        ui_factory = UIComponentFactory()
    return ui_factory