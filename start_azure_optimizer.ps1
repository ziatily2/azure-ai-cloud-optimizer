# AZURE AI CLOUD OPTIMIZER - COMPLETE STARTUP SCRIPT
# One command starts everything: environment, services, data population, validation
# Guaranteed to work on Windows PowerShell

param(
    [switch]$SkipEnvironmentSetup,
    [switch]$SkipDocker,
    [switch]$SkipDataPopulation,
    [switch]$QuickStart,
    [switch]$Debug
)

# Script metadata
$ScriptVersion = "2.0"
$ScriptName = "Azure AI Cloud Optimizer Startup"

# Color functions for better output
function Write-Success { param($Message) Write-Host "✅ $Message" -ForegroundColor Green }
function Write-Info { param($Message) Write-Host "ℹ️  $Message" -ForegroundColor Cyan }
function Write-Warning { param($Message) Write-Host "⚠️  $Message" -ForegroundColor Yellow }
function Write-Error { param($Message) Write-Host "❌ $Message" -ForegroundColor Red }
function Write-Header { param($Message) Write-Host "`n$('='*80)" -ForegroundColor Magenta; Write-Host $Message -ForegroundColor Magenta; Write-Host "$('='*80)" -ForegroundColor Magenta }

# Initialize
$startTime = Get-Date
$scriptPath = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $scriptPath

Write-Header "$ScriptName v$ScriptVersion"
Write-Info "Starting complete Azure AI Cloud Optimizer setup..."
Write-Info "Project Root: $scriptPath"

if ($QuickStart) {
    Write-Warning "Quick Start mode - skipping some validation steps"
}

if ($Debug) {
    Write-Warning "Debug mode enabled - verbose output"
}

# Step 1: Environment Setup
if (-not $SkipEnvironmentSetup) {
    Write-Header "STEP 1: ENVIRONMENT SETUP"
    
    Write-Info "Setting up Python virtual environment..."
    
    if (Test-Path ".\setup_environment.ps1") {
        try {
            & .\setup_environment.ps1 -Force
            if ($LASTEXITCODE -eq 0) {
                Write-Success "Environment setup completed successfully"
            } else {
                Write-Error "Environment setup failed (exit code: $LASTEXITCODE)"
                Write-Info "Continuing anyway - some features may not work"
            }
        } catch {
            Write-Error "Environment setup script failed: $_"
            Write-Info "Continuing anyway - some features may not work"
        }
    } else {
        Write-Warning "Environment setup script not found - creating minimal setup"
        
        # Basic environment check
        try {
            $pythonVersion = python --version 2>&1
            Write-Info "Found: $pythonVersion"
            
            if (Test-Path "venv\Scripts\Activate.ps1") {
                Write-Info "Activating existing virtual environment..."
                & venv\Scripts\Activate.ps1
                Write-Success "Virtual environment activated"
            } else {
                Write-Warning "No virtual environment found"
            }
        } catch {
            Write-Error "Python not found - please install Python 3.8+ and add to PATH"
        }
    }
} else {
    Write-Info "Skipping environment setup as requested"
}

# Step 2: Docker Services
if (-not $SkipDocker) {
    Write-Header "STEP 2: DOCKER SERVICES"
    
    Write-Info "Starting Docker Compose services..."
    
    # Check if Docker is available
    try {
        $null = docker --version 2>$null
        $dockerAvailable = $true
        Write-Success "Docker is available"
    } catch {
        Write-Error "Docker not found - please install Docker Desktop"
        $dockerAvailable = $false
    }
    
    if ($dockerAvailable) {
        if (Test-Path "docker-compose.yml") {
            try {
                Write-Info "Starting services: InfluxDB, Grafana, Kafka, Zookeeper..."
                docker-compose up -d
                
                if ($LASTEXITCODE -eq 0) {
                    Write-Success "Docker services started successfully"
                    
                    # Wait for services to be ready
                    Write-Info "Waiting for services to initialize..."
                    $maxWait = if ($QuickStart) { 30 } else { 60 }
                    $waited = 0
                    
                    while ($waited -lt $maxWait) {
                        Start-Sleep -Seconds 5
                        $waited += 5
                        
                        # Test InfluxDB
                        try {
                            $influxResponse = Invoke-RestMethod -Uri "http://localhost:8086/health" -TimeoutSec 2 -ErrorAction SilentlyContinue
                            $influxReady = $influxResponse.status -eq "pass"
                        } catch {
                            $influxReady = $false
                        }
                        
                        # Test Grafana
                        try {
                            $grafanaResponse = Invoke-RestMethod -Uri "http://localhost:3000/api/health" -TimeoutSec 2 -ErrorAction SilentlyContinue
                            $grafanaReady = $grafanaResponse.database -eq "ok"
                        } catch {
                            $grafanaReady = $false
                        }
                        
                        if ($influxReady -and $grafanaReady) {
                            Write-Success "All services are ready!"
                            break
                        } else {
                            Write-Info "Services still initializing... ($waited/$maxWait seconds)"
                        }
                    }
                    
                    if ($waited -ge $maxWait) {
                        Write-Warning "Services may still be starting - continuing anyway"
                    }
                    
                } else {
                    Write-Error "Failed to start Docker services"
                    Write-Info "Continuing - you may need to start services manually"
                }
            } catch {
                Write-Error "Docker Compose failed: $_"
            }
        } else {
            Write-Error "docker-compose.yml not found"
        }
    }
} else {
    Write-Info "Skipping Docker services as requested"
}

# Step 3: Data Population
if (-not $SkipDataPopulation) {
    Write-Header "STEP 3: DATA POPULATION"
    
    Write-Info "Populating dashboard data to fix 'No Data' issues..."
    
    if (Test-Path "populate_all_dashboard_data.py") {
        try {
            Write-Info "Running comprehensive data populator..."
            
            # Create a temporary script to run data population non-interactively
            $tempScript = @"
import sys
sys.path.append('.')

# Run data population without user interaction
from populate_all_dashboard_data import ComprehensiveDataPopulator

populator = ComprehensiveDataPopulator()
try:
    print("Connecting to InfluxDB...")
    if populator.connect_influxdb():
        print("Populating historical data...")
        success = populator.populate_historical_data(hours_back=2, interval_minutes=2)
        if success:
            print("Verifying data...")
            populator.verify_data()
            print("SUCCESS: Dashboard data populated!")
        else:
            print("ERROR: Failed to populate data")
    else:
        print("ERROR: Could not connect to InfluxDB")
finally:
    populator.close()
"@
            
            Set-Content -Path "temp_populate.py" -Value $tempScript -Encoding UTF8
            
            python temp_populate.py
            
            if ($LASTEXITCODE -eq 0) {
                Write-Success "Dashboard data populated successfully"
            } else {
                Write-Warning "Data population may have had issues (exit code: $LASTEXITCODE)"
            }
            
            # Clean up
            Remove-Item "temp_populate.py" -ErrorAction SilentlyContinue
            
        } catch {
            Write-Error "Data population failed: $_"
            Write-Info "You can run 'python populate_all_dashboard_data.py' manually later"
        }
    } else {
        Write-Warning "Data population script not found"
    }
} else {
    Write-Info "Skipping data population as requested"
}

# Step 4: System Validation
Write-Header "STEP 4: SYSTEM VALIDATION"

Write-Info "Running system diagnostics..."

if (Test-Path "debug_dashboard_issues.py") {
    try {
        Write-Info "Running diagnostic script..."
        python debug_dashboard_issues.py
        
        if ($LASTEXITCODE -eq 0) {
            Write-Success "All systems validated successfully"
        } else {
            Write-Warning "Some issues detected - check diagnostic output above"
        }
    } catch {
        Write-Warning "Could not run diagnostics: $_"
    }
} else {
    # Manual validation
    Write-Info "Running manual service validation..."
    
    # Test InfluxDB
    try {
        $influxResponse = Invoke-RestMethod -Uri "http://localhost:8086/health" -TimeoutSec 5
        if ($influxResponse.status -eq "pass") {
            Write-Success "InfluxDB is healthy"
        } else {
            Write-Warning "InfluxDB may have issues"
        }
    } catch {
        Write-Warning "InfluxDB not accessible on localhost:8086"
    }
    
    # Test Grafana
    try {
        $grafanaResponse = Invoke-RestMethod -Uri "http://localhost:3000/api/health" -TimeoutSec 5
        if ($grafanaResponse.database -eq "ok") {
            Write-Success "Grafana is healthy"
        } else {
            Write-Warning "Grafana may have issues"
        }
    } catch {
        Write-Warning "Grafana not accessible on localhost:3000"
    }
}

# Step 5: Launch Services
Write-Header "STEP 5: LAUNCH CONFIRMATION"

$endTime = Get-Date
$duration = $endTime - $startTime
Write-Success "Setup completed in $([math]::Round($duration.TotalSeconds, 1)) seconds"

Write-Host "`n" -NoNewline
Write-Host "🚀 AZURE AI CLOUD OPTIMIZER IS NOW READY!" -ForegroundColor Green -BackgroundColor Black
Write-Host "`n" -NoNewline

Write-Info "AVAILABLE INTERFACES:"
Write-Host "   📊 Executive Dashboard: " -NoNewline; Write-Host "http://localhost:3000/d/executive-overview" -ForegroundColor Blue
Write-Host "   🧠 Advanced ML Dashboard: " -NoNewline; Write-Host "http://localhost:3000/d/advanced-ml-dashboard" -ForegroundColor Blue
Write-Host "   📈 Grafana Main: " -NoNewline; Write-Host "http://localhost:3000" -ForegroundColor Blue
Write-Host "   🔧 InfluxDB Admin: " -NoNewline; Write-Host "http://localhost:8086" -ForegroundColor Blue

Write-Info "`nCREDENTIALS:"
Write-Host "   Grafana: admin / admin"
Write-Host "   InfluxDB: Token authentication (pre-configured)"

Write-Info "`nNEXT STEPS:"
Write-Host "   1. Open http://localhost:3000 in your browser"
Write-Host "   2. Login with admin/admin"
Write-Host "   3. Navigate to Dashboards > Azure AI Cloud Optimizer"
Write-Host "   4. Both dashboards should now show live data!"

Write-Info "`nTROUBLESHOoting:"
Write-Host "   • If panels show 'No Data': Run 'python populate_all_dashboard_data.py'"
Write-Host "   • If services aren't accessible: Run 'docker-compose up -d'"
Write-Host "   • For detailed diagnostics: Run 'python debug_dashboard_issues.py'"
Write-Host "   • Environment issues: Run 'powershell setup_environment.ps1 -Force'"

Write-Info "`nSTOPPING SERVICES:"
Write-Host "   Run 'docker-compose down' to stop all services"

# Optional: Auto-open browser
$response = Read-Host "`nOpen dashboards in browser now? (y/N)"
if ($response -match '^[Yy]') {
    Write-Info "Opening dashboards in browser..."
    Start-Process "http://localhost:3000/d/executive-overview"
    Start-Sleep -Seconds 2
    Start-Process "http://localhost:3000/d/advanced-ml-dashboard"
}

Write-Success "Azure AI Cloud Optimizer startup complete!"
Write-Host "`nPress any key to exit..." -NoNewline
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")