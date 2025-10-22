# Azure AI Cloud Optimizer - Environment Setup Script
# Robust virtual environment setup for Windows PowerShell

param(
    [switch]$Force,
    [switch]$SkipValidation
)

Write-Host "Azure AI Cloud Optimizer - Environment Setup" -ForegroundColor Cyan
Write-Host "==========================================" -ForegroundColor Cyan

# Check if running as Administrator
$isAdmin = ([Security.Principal.WindowsPrincipal] [Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole] "Administrator")
if (-not $isAdmin) {
    Write-Host "Warning: Not running as Administrator. Some operations may fail." -ForegroundColor Yellow
}

# Set script location and project root
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath
$projectRoot = Get-Location

Write-Host "Project Root: $projectRoot" -ForegroundColor Green

# Function to check if command exists
function Test-CommandExists {
    param($Command)
    try {
        Get-Command $Command -ErrorAction Stop
        return $true
    } catch {
        return $false
    }
}

# Check Python installation
Write-Host "`nChecking Python installation..." -ForegroundColor Yellow
if (-not (Test-CommandExists "python")) {
    Write-Host "ERROR: Python not found in PATH. Please install Python 3.8+ and add to PATH." -ForegroundColor Red
    exit 1
}

$pythonVersion = python --version 2>&1
Write-Host "Found: $pythonVersion" -ForegroundColor Green

# Check Python version (minimum 3.8)
$versionMatch = $pythonVersion -match "Python (\d+)\.(\d+)"
if (-not $versionMatch -or [int]$matches[1] -lt 3 -or ([int]$matches[1] -eq 3 -and [int]$matches[2] -lt 8)) {
    Write-Host "ERROR: Python 3.8+ required. Found: $pythonVersion" -ForegroundColor Red
    exit 1
}

# Remove existing virtual environment if Force flag is used
$venvPath = Join-Path $projectRoot "venv"
if ($Force -and (Test-Path $venvPath)) {
    Write-Host "`nRemoving existing virtual environment..." -ForegroundColor Yellow
    Remove-Item -Path $venvPath -Recurse -Force
}

# Create virtual environment if it doesn't exist
if (-not (Test-Path $venvPath)) {
    Write-Host "`nCreating virtual environment..." -ForegroundColor Yellow
    try {
        python -m venv venv
        if (-not (Test-Path $venvPath)) {
            throw "Virtual environment creation failed"
        }
        Write-Host "Virtual environment created successfully!" -ForegroundColor Green
    } catch {
        Write-Host "ERROR: Failed to create virtual environment: $_" -ForegroundColor Red
        exit 1
    }
} else {
    Write-Host "`nVirtual environment already exists." -ForegroundColor Green
}

# Activate virtual environment
Write-Host "`nActivating virtual environment..." -ForegroundColor Yellow
$activateScript = Join-Path $venvPath "Scripts\Activate.ps1"

if (-not (Test-Path $activateScript)) {
    Write-Host "ERROR: Activation script not found at $activateScript" -ForegroundColor Red
    exit 1
}

try {
    & $activateScript
    Write-Host "Virtual environment activated!" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Failed to activate virtual environment: $_" -ForegroundColor Red
    Write-Host "Try running: Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser" -ForegroundColor Yellow
    exit 1
}

# Upgrade pip
Write-Host "`nUpgrading pip..." -ForegroundColor Yellow
python -m pip install --upgrade pip

# Install requirements
Write-Host "`nInstalling requirements..." -ForegroundColor Yellow
$requirementsFile = Join-Path $projectRoot "requirements.txt"

if (-not (Test-Path $requirementsFile)) {
    Write-Host "ERROR: requirements.txt not found at $requirementsFile" -ForegroundColor Red
    exit 1
}

try {
    pip install -r requirements.txt
    Write-Host "Requirements installed successfully!" -ForegroundColor Green
} catch {
    Write-Host "ERROR: Failed to install requirements: $_" -ForegroundColor Red
    Write-Host "You may need to install Microsoft Visual C++ Build Tools or update your Python version." -ForegroundColor Yellow
    exit 1
}

# Dependency validation (unless skipped)
if (-not $SkipValidation) {
    Write-Host "`nValidating installed packages..." -ForegroundColor Yellow
    
    $requiredPackages = @(
        "numpy", "pandas", "scikit-learn", "tensorflow", 
        "influxdb-client", "flask", "requests", "kafka-python"
    )
    
    $failedPackages = @()
    foreach ($package in $requiredPackages) {
        try {
            $null = python -c "import $($package.Replace('-', '_')); print('✓ $package')" 2>$null
            if ($LASTEXITCODE -ne 0) {
                throw "Import failed"
            }
        } catch {
            $failedPackages += $package
            Write-Host "✗ $package - FAILED" -ForegroundColor Red
        }
    }
    
    if ($failedPackages.Count -eq 0) {
        Write-Host "All packages validated successfully!" -ForegroundColor Green
    } else {
        Write-Host "WARNING: Some packages failed validation: $($failedPackages -join ', ')" -ForegroundColor Yellow
    }
}

# Create environment validation script
Write-Host "`nCreating validation script..." -ForegroundColor Yellow
$validationScript = @'
import sys
import importlib
import subprocess

def validate_environment():
    """Validate that all required packages are installed and working."""
    print("=== Azure AI Cloud Optimizer - Environment Validation ===")
    
    required_packages = [
        ('numpy', '1.24.3'),
        ('pandas', '2.1.4'),
        ('scikit-learn', '1.3.2'),
        ('tensorflow', '2.13.0'),
        ('influxdb_client', '1.38.0'),
        ('flask', '2.3.3'),
        ('requests', '2.31.0'),
        ('kafka', '2.0.2')  # kafka-python imports as 'kafka'
    ]
    
    failed_imports = []
    
    for package_name, expected_version in required_packages:
        try:
            module = importlib.import_module(package_name)
            version = getattr(module, '__version__', 'Unknown')
            print(f"✓ {package_name}: {version}")
        except ImportError as e:
            print(f"✗ {package_name}: FAILED - {e}")
            failed_imports.append(package_name)
    
    # Test critical functionality
    print("\n=== Testing Critical Components ===")
    
    # Test numpy operations
    try:
        import numpy as np
        arr = np.array([1, 2, 3])
        print(f"✓ NumPy operations: {np.mean(arr)}")
    except Exception as e:
        print(f"✗ NumPy operations: FAILED - {e}")
        failed_imports.append("numpy_ops")
    
    # Test pandas operations
    try:
        import pandas as pd
        df = pd.DataFrame({'A': [1, 2, 3], 'B': [4, 5, 6]})
        print(f"✓ Pandas operations: {len(df)} rows")
    except Exception as e:
        print(f"✗ Pandas operations: FAILED - {e}")
        failed_imports.append("pandas_ops")
    
    # Test tensorflow
    try:
        import tensorflow as tf
        print(f"✓ TensorFlow: {tf.__version__} (GPU: {len(tf.config.list_physical_devices('GPU'))} devices)")
    except Exception as e:
        print(f"✗ TensorFlow: FAILED - {e}")
        failed_imports.append("tensorflow_ops")
    
    print(f"\n=== Summary ===")
    if failed_imports:
        print(f"FAILED COMPONENTS: {', '.join(failed_imports)}")
        return False
    else:
        print("All components validated successfully!")
        return True

if __name__ == "__main__":
    success = validate_environment()
    sys.exit(0 if success else 1)
'@

$validationPath = Join-Path $projectRoot "validate_environment.py"
Set-Content -Path $validationPath -Value $validationScript -Encoding UTF8

Write-Host "`nEnvironment setup completed!" -ForegroundColor Green
Write-Host "Next steps:" -ForegroundColor Cyan
Write-Host "1. Run 'python validate_environment.py' to test your setup" -ForegroundColor White
Write-Host "2. Use 'venv\Scripts\Activate.ps1' to activate the environment in new sessions" -ForegroundColor White
Write-Host "3. Run 'docker-compose up -d' to start the services" -ForegroundColor White

Write-Host "`nEnvironment is ready for Azure AI Cloud Optimizer!" -ForegroundColor Green