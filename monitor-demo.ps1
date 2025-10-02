# PowerShell script for live monitoring of the Dynamic Credentials Manager

Write-Host "🔍 Dynamic Credentials Manager - Live Monitoring" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan

# Function to test if a URL is accessible
function Test-Endpoint {
    param($Url, $Name)
    try {
        $response = Invoke-WebRequest -Uri $Url -Method Head -TimeoutSec 5 -ErrorAction SilentlyContinue
        return "✅ $Name"
    } catch {
        return "❌ $Name"
    }
}

# Function to get Vault credentials
function Get-VaultCredentials {
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8200/v1/database/creds/mongodb-role" -Headers @{"X-Vault-Token"="myroot"} -ErrorAction SilentlyContinue
        return $response
    } catch {
        return $null
    }
}

# Function to get application status
function Get-AppStatus {
    try {
        $response = Invoke-RestMethod -Uri "http://localhost:8001/api/credentials" -ErrorAction SilentlyContinue
        return $response
    } catch {
        return $null
    }
}

# Main monitoring loop
Write-Host "`nStarting live monitoring... Press Ctrl+C to stop`n" -ForegroundColor Yellow

while ($true) {
    Clear-Host
    
    Write-Host "🔍 Dynamic Credentials Manager - Live Monitoring" -ForegroundColor Cyan
    Write-Host "================================================" -ForegroundColor Cyan
    Write-Host "$(Get-Date -Format 'yyyy-MM-dd HH:mm:ss')" -ForegroundColor Gray
    Write-Host ""
    
    # Service Health Status
    Write-Host "🏥 Service Health Status:" -ForegroundColor Yellow
    Write-Host "$(Test-Endpoint 'http://localhost:3000' 'Frontend')"
    Write-Host "$(Test-Endpoint 'http://localhost:8001/api/' 'Backend API')"
    Write-Host "$(Test-Endpoint 'http://localhost:8200/v1/sys/health' 'Vault')"
    
    # Container Status
    Write-Host "`n🐳 Container Status:" -ForegroundColor Yellow
    try {
        $containers = docker ps --format "table {{.Names}}\t{{.Status}}" --filter "name=credentials-" 2>$null
        if ($containers) {
            Write-Host $containers -ForegroundColor White
        } else {
            Write-Host "❌ No containers found" -ForegroundColor Red
        }
    } catch {
        Write-Host "❌ Docker not accessible" -ForegroundColor Red
    }
    
    # Vault Dynamic Credentials
    Write-Host "`n🔐 Vault Dynamic Credentials:" -ForegroundColor Yellow
    $vaultCreds = Get-VaultCredentials
    if ($vaultCreds -and $vaultCreds.data) {
        Write-Host "✅ Username: $($vaultCreds.data.username)" -ForegroundColor Green
        Write-Host "✅ Password: $($vaultCreds.data.password.Substring(0,4))***" -ForegroundColor Green
        Write-Host "✅ Lease ID: $($vaultCreds.lease_id)" -ForegroundColor Green
        Write-Host "✅ TTL: $($vaultCreds.lease_duration) seconds" -ForegroundColor Green
        
        # Test MongoDB connection with dynamic credentials
        Write-Host "`n🗄️  Testing MongoDB Connection:" -ForegroundColor Yellow
        try {
            $mongoTest = docker exec credentials-mongodb mongosh "mongodb://$($vaultCreds.data.username):$($vaultCreds.data.password)@localhost:27017/credentials_db" --eval "db.runCommand('ping')" 2>&1
            if ($mongoTest -match "ok.*1") {
                Write-Host "✅ MongoDB connection successful with dynamic credentials" -ForegroundColor Green
            } else {
                Write-Host "❌ MongoDB connection failed" -ForegroundColor Red
            }
        } catch {
            Write-Host "❌ Could not test MongoDB connection" -ForegroundColor Red
        }
    } else {
        Write-Host "❌ Could not retrieve Vault credentials" -ForegroundColor Red
    }
    
    # Application Credentials Status
    Write-Host "`n📊 Application Credentials:" -ForegroundColor Yellow
    $appStatus = Get-AppStatus
    if ($appStatus -and $appStatus.credentials) {
        $credCount = $appStatus.credentials.Count
        Write-Host "✅ Active Services: $credCount" -ForegroundColor Green
        
        foreach ($service in $appStatus.credentials.GetEnumerator()) {
            $cred = $service.Value
            $source = if ($cred.source) { "($($cred.source))" } else { "" }
            Write-Host "   🔑 $($service.Key): $($cred.username) $source" -ForegroundColor White
        }
    } else {
        Write-Host "❌ Could not retrieve application status" -ForegroundColor Red
    }
    
    # Recent Logs Preview
    Write-Host "`n📝 Recent Backend Activity:" -ForegroundColor Yellow
    try {
        $recentLogs = docker logs credentials-backend --tail 3 2>&1
        if ($recentLogs) {
            $recentLogs | ForEach-Object {
                if ($_ -match "Rotated credentials|Generated new") {
                    Write-Host "   $_" -ForegroundColor Green
                } elseif ($_ -match "ERROR|Failed") {
                    Write-Host "   $_" -ForegroundColor Red
                } else {
                    Write-Host "   $_" -ForegroundColor Gray
                }
            }
        } else {
            Write-Host "   No recent activity" -ForegroundColor Gray
        }
    } catch {
        Write-Host "   ❌ Could not retrieve logs" -ForegroundColor Red
    }
    
    # Quick Actions
    Write-Host "`n⚡ Quick Actions:" -ForegroundColor Yellow
    Write-Host "   🌐 Frontend: http://localhost:3000" -ForegroundColor Cyan
    Write-Host "   🔐 Vault UI: http://localhost:8200/ui (Token: myroot)" -ForegroundColor Cyan
    Write-Host "   📋 Full Logs: docker-compose logs -f" -ForegroundColor Cyan
    Write-Host "   🔄 Restart: docker-compose restart" -ForegroundColor Cyan
    
    Write-Host "`n⏰ Next update in 10 seconds... (Ctrl+C to stop)" -ForegroundColor Gray
    
    # Wait 10 seconds or until Ctrl+C
    try {
        Start-Sleep -Seconds 10
    } catch {
        Write-Host "`n🛑 Monitoring stopped by user" -ForegroundColor Yellow
        break
    }
}

Write-Host "`nMonitoring session ended." -ForegroundColor Green
