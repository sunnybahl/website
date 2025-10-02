# PowerShell script to deploy the complete infrastructure on Windows

# Check prerequisites
Write-Host "🔍 Checking prerequisites..." -ForegroundColor Cyan

# Check Docker
try {
    $dockerVersion = docker --version
    Write-Host "✅ Docker: $dockerVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker not found. Please install Docker Desktop for Windows" -ForegroundColor Red
    exit 1
}

# Check Terraform
try {
    $terraformVersion = terraform --version
    Write-Host "✅ Terraform: $terraformVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Terraform not found. Please install Terraform CLI" -ForegroundColor Red
    exit 1
}

# Check if Docker is running
try {
    docker info | Out-Null
    Write-Host "✅ Docker daemon is running" -ForegroundColor Green
} catch {
    Write-Host "❌ Docker daemon not running. Please start Docker Desktop" -ForegroundColor Red
    exit 1
}

Write-Host "`n🚀 Starting infrastructure deployment..." -ForegroundColor Yellow

# Step 1: Deploy with Terraform
Write-Host "`n📋 Step 1: Deploying infrastructure with Terraform" -ForegroundColor Cyan
cd terraform

Write-Host "Initializing Terraform..." -ForegroundColor Gray
terraform init

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Terraform initialized successfully" -ForegroundColor Green
} else {
    Write-Host "❌ Terraform initialization failed" -ForegroundColor Red
    exit 1
}

Write-Host "Planning infrastructure deployment..." -ForegroundColor Gray
terraform plan -out=tfplan

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Terraform plan created successfully" -ForegroundColor Green
} else {
    Write-Host "❌ Terraform planning failed" -ForegroundColor Red
    exit 1
}

Write-Host "Applying infrastructure changes..." -ForegroundColor Gray
terraform apply tfplan

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ Infrastructure deployed successfully" -ForegroundColor Green
} else {
    Write-Host "❌ Terraform apply failed" -ForegroundColor Red
    exit 1
}

cd ..

# Step 2: Start services with Docker Compose
Write-Host "`n🐳 Step 2: Starting services with Docker Compose" -ForegroundColor Cyan

Write-Host "Building and starting all services..." -ForegroundColor Gray
docker-compose up -d --build

if ($LASTEXITCODE -eq 0) {
    Write-Host "✅ All services started successfully" -ForegroundColor Green
} else {
    Write-Host "❌ Failed to start services" -ForegroundColor Red
    exit 1
}

# Step 3: Wait for services to be ready
Write-Host "`n⏳ Step 3: Waiting for services to be ready..." -ForegroundColor Cyan

# Wait for Vault
Write-Host "Waiting for Vault to start..." -ForegroundColor Gray
do {
    Start-Sleep 5
    try {
        $vaultHealth = Invoke-RestMethod -Uri "http://localhost:8200/v1/sys/health" -Method Get -ErrorAction SilentlyContinue
        if ($vaultHealth) {
            Write-Host "✅ Vault is ready" -ForegroundColor Green
            break
        }
    } catch {
        Write-Host "⏳ Vault starting..." -ForegroundColor Gray
    }
} while ($true)

# Wait for Backend
Write-Host "Waiting for Backend API..." -ForegroundColor Gray
do {
    Start-Sleep 3
    try {
        $backendHealth = Invoke-RestMethod -Uri "http://localhost:8001/api/" -Method Get -ErrorAction SilentlyContinue
        if ($backendHealth) {
            Write-Host "✅ Backend API is ready" -ForegroundColor Green
            break
        }
    } catch {
        Write-Host "⏳ Backend starting..." -ForegroundColor Gray
    }
} while ($true)

# Wait for Frontend
Write-Host "Waiting for Frontend..." -ForegroundColor Gray
do {
    Start-Sleep 3
    try {
        $frontendTest = Invoke-WebRequest -Uri "http://localhost:3000" -Method Head -ErrorAction SilentlyContinue
        if ($frontendTest.StatusCode -eq 200) {
            Write-Host "✅ Frontend is ready" -ForegroundColor Green
            break
        }
    } catch {
        Write-Host "⏳ Frontend starting..." -ForegroundColor Gray
    }
} while ($true)

# Step 4: Verify Vault configuration
Write-Host "`n🔐 Step 4: Verifying Vault configuration..." -ForegroundColor Cyan

# Wait for Ansible configuration to complete
Write-Host "Waiting for Vault configuration (Ansible)..." -ForegroundColor Gray
do {
    Start-Sleep 5
    $configLogs = docker logs vault-configurator 2>&1
    if ($configLogs -match "VAULT CONFIGURATION COMPLETE") {
        Write-Host "✅ Vault configured successfully" -ForegroundColor Green
        break
    } elseif ($configLogs -match "ERROR") {
        Write-Host "⚠️  Configuration errors detected, but continuing..." -ForegroundColor Yellow
        break
    }
    Write-Host "⏳ Configuring Vault..." -ForegroundColor Gray
} while ($true)

# Step 5: Display status
Write-Host "`n📊 Deployment Status" -ForegroundColor Yellow
Write-Host "==================" -ForegroundColor Yellow

# Check container status
$containers = docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"
Write-Host "`n🐳 Container Status:" -ForegroundColor Cyan
Write-Host $containers

# Test endpoints
Write-Host "`n🌐 Service Health Checks:" -ForegroundColor Cyan

# Test Vault
try {
    $vaultStatus = Invoke-RestMethod -Uri "http://localhost:8200/v1/sys/health" -Method Get
    Write-Host "✅ Vault: Healthy" -ForegroundColor Green
} catch {
    Write-Host "❌ Vault: Not responding" -ForegroundColor Red
}

# Test Backend
try {
    $backendStatus = Invoke-RestMethod -Uri "http://localhost:8001/api/" -Method Get
    Write-Host "✅ Backend: $($backendStatus.message)" -ForegroundColor Green
} catch {
    Write-Host "❌ Backend: Not responding" -ForegroundColor Red
}

# Test Frontend
try {
    $frontendStatus = Invoke-WebRequest -Uri "http://localhost:3000" -Method Head
    Write-Host "✅ Frontend: Ready (Status: $($frontendStatus.StatusCode))" -ForegroundColor Green
} catch {
    Write-Host "❌ Frontend: Not responding" -ForegroundColor Red
}

# Test MongoDB
try {
    # This is a simple check - you might want to use mongo client for deeper testing
    $mongoTest = docker exec credentials-mongodb mongosh --eval "db.adminCommand('ping')" 2>&1
    if ($mongoTest -match "ok.*1") {
        Write-Host "✅ MongoDB: Connected" -ForegroundColor Green
    } else {
        Write-Host "⚠️  MongoDB: Connection issues" -ForegroundColor Yellow
    }
} catch {
    Write-Host "❌ MongoDB: Not accessible" -ForegroundColor Red
}

# Display URLs
Write-Host "`n🔗 Application URLs:" -ForegroundColor Cyan
Write-Host "Frontend Dashboard: http://localhost:3000" -ForegroundColor White
Write-Host "Backend API: http://localhost:8001" -ForegroundColor White
Write-Host "Vault UI: http://localhost:8200/ui (Token: myroot)" -ForegroundColor White
Write-Host "MongoDB: mongodb://admin:password123@localhost:27017" -ForegroundColor White

# Display quick test commands
Write-Host "`n🧪 Quick Test Commands:" -ForegroundColor Cyan
Write-Host "# Test Vault dynamic credentials:" -ForegroundColor Gray
Write-Host "curl -H 'X-Vault-Token: myroot' http://localhost:8200/v1/database/creds/mongodb-role" -ForegroundColor White
Write-Host "`n# Test Backend API:" -ForegroundColor Gray
Write-Host "curl http://localhost:8001/api/credentials" -ForegroundColor White
Write-Host "`n# Monitor credential rotation:" -ForegroundColor Gray
Write-Host "docker logs credentials-backend -f" -ForegroundColor White

Write-Host "`n🎉 Infrastructure deployment completed successfully!" -ForegroundColor Green
Write-Host "🌐 Open http://localhost:3000 to see the Dynamic Credentials Manager" -ForegroundColor Green
Write-Host "🔐 Open http://localhost:8200/ui to access Vault (use token: myroot)" -ForegroundColor Green

Write-Host "`n📋 Next Steps:" -ForegroundColor Yellow
Write-Host "1. Open the frontend at http://localhost:3000" -ForegroundColor White
Write-Host "2. Watch credentials rotate every 10 seconds" -ForegroundColor White
Write-Host "3. Check Vault UI to see dynamic secrets in action" -ForegroundColor White
Write-Host "4. Monitor logs: docker-compose logs -f" -ForegroundColor White

# Keep PowerShell window open
Write-Host "`nPress any key to exit..." -ForegroundColor Gray
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")
