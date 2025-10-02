# 🚀 Complete Infrastructure Deployment Guide

## Windows Docker Desktop Setup

### Prerequisites
1. **Windows 10/11 Pro** or **Windows Server 2019+**
2. **Docker Desktop for Windows** (with WSL2 backend)
3. **Terraform CLI** (v1.0+)
4. **Git** for Windows

---

## 📋 Step-by-Step Deployment

### Step 1: Install Prerequisites

#### Install Docker Desktop
```powershell
# Download and install Docker Desktop from:
# https://www.docker.com/products/docker-desktop/

# Enable WSL2 integration
# In Docker Desktop Settings > General > "Use WSL 2 based engine"
# In Docker Desktop Settings > Resources > WSL Integration > Enable for your WSL distro
```

#### Install Terraform
```powershell
# Using Chocolatey (recommended)
choco install terraform

# Or download from: https://developer.hashicorp.com/terraform/downloads
# Add to PATH environment variable
```

#### Verify Installations
```powershell
docker --version
terraform --version
```

### Step 2: Clone and Setup Project

```powershell
# Clone the repository
git clone <your-repo-url>
cd dynamic-credentials-manager

# Or copy all files to a new directory
mkdir C:\Projects\dynamic-credentials-manager
cd C:\Projects\dynamic-credentials-manager
```

### Step 3: Deploy Infrastructure with Terraform

```powershell
# Navigate to terraform directory
cd terraform

# Initialize Terraform
terraform init

# Plan deployment
terraform plan

# Deploy infrastructure
terraform apply -auto-approve
```

### Step 4: Start Services with Docker Compose

```powershell
# Return to project root
cd ..

# Build and start all services
docker-compose up -d --build

# Check service status
docker-compose ps
```

### Step 5: Configure Vault (Automated)

Vault configuration happens automatically via Ansible container:

```powershell
# Monitor Vault setup
docker logs vault-configurator -f

# Wait for "VAULT CONFIGURATION COMPLETE" message
```

### Step 6: Verify Deployment

```powershell
# Check all containers are running
docker ps --format "table {{.Names}}\t{{.Status}}\t{{.Ports}}"

# Test Vault
curl http://localhost:8200/v1/sys/health

# Test application
curl http://localhost:8001/api/

# Open applications in browser
start http://localhost:3000  # Frontend
start http://localhost:8200/ui  # Vault UI (Token: myroot)
```

---

## 🔧 Docker Desktop Management

### View Containers in Docker Desktop
1. Open **Docker Desktop**
2. Go to **Containers** tab
3. You'll see all services:
   - `credentials-vault` - HashiCorp Vault
   - `credentials-mongodb` - MongoDB Database
   - `credentials-backend` - FastAPI Backend
   - `credentials-frontend` - React Frontend
   - `vault-configurator` - Ansible Setup (completes and exits)

### Container Actions
- **Start/Stop**: Click play/stop buttons
- **View Logs**: Click container name > Logs tab
- **Terminal Access**: Click container name > Terminal tab
- **Port Mapping**: Visible in overview

### Volume Management
1. Go to **Volumes** tab in Docker Desktop
2. View persistent data:
   - `credentials-vault-data` - Vault data
   - `credentials-mongodb-data` - Database data

---

## 📊 Live Demo Commands

### Monitor Vault Dynamic Credentials
```powershell
# Watch live credential generation
while ($true) {
    $creds = curl -s -H "X-Vault-Token: myroot" http://localhost:8200/v1/database/creds/mongodb-role | ConvertFrom-Json
    Write-Host "$(Get-Date): Username: $($creds.data.username) | Lease: $($creds.lease_id)"
    Start-Sleep 15
}
```

### Monitor Application Logs
```powershell
# Backend logs (credential rotation)
docker logs credentials-backend -f

# Vault logs (dynamic secrets)
docker logs credentials-vault -f

# MongoDB logs (database access)
docker logs credentials-mongodb -f
```

### Test Database Access with Dynamic Credentials
```powershell
# Get fresh credentials from Vault
$vaultResponse = curl -s -H "X-Vault-Token: myroot" http://localhost:8200/v1/database/creds/mongodb-role | ConvertFrom-Json
$username = $vaultResponse.data.username
$password = $vaultResponse.data.password

Write-Host "Testing MongoDB connection with: $username"

# Test connection (requires mongo client)
mongosh "mongodb://$username:$password@localhost:27017/credentials_db" --eval "db.runCommand('ping')"
```

---

## 🎯 Application URLs

| Service | URL | Description |
|---------|-----|-------------|
| **Frontend** | http://localhost:3000 | React Dashboard |
| **Backend API** | http://localhost:8001 | FastAPI Endpoints |
| **Vault UI** | http://localhost:8200/ui | Vault Management (Token: `myroot`) |
| **MongoDB** | mongodb://localhost:27017 | Database Access |

---

## 🔍 Troubleshooting

### Common Issues

#### Port Conflicts
```powershell
# Check port usage
netstat -ano | findstr :8200
netstat -ano | findstr :27017
netstat -ano | findstr :3000
netstat -ano | findstr :8001

# Kill conflicting processes
taskkill /PID <PID> /F
```

#### Container Won't Start
```powershell
# Check container logs
docker logs <container-name>

# Rebuild specific service
docker-compose build <service-name>
docker-compose up -d <service-name>
```

#### Vault Sealed
```powershell
# Check Vault status
curl http://localhost:8200/v1/sys/seal-status

# Unseal Vault (dev mode should auto-unseal)
docker restart credentials-vault
```

#### MongoDB Connection Issues
```powershell
# Test MongoDB connection
mongosh mongodb://admin:password123@localhost:27017/credentials_db

# Check MongoDB logs
docker logs credentials-mongodb
```

### Reset Everything
```powershell
# Stop and remove all containers
docker-compose down -v

# Remove all images
docker system prune -af

# Restart from Step 4
docker-compose up -d --build
```

---

## 📈 Production Considerations

### Security Hardening
1. **Change default passwords** in `docker-compose.yml`
2. **Use proper Vault authentication** (not dev mode)
3. **Enable TLS** for all communications
4. **Network segmentation** with Docker networks
5. **Secret management** for production tokens

### Scaling
1. **Load balancer** for multiple backend instances
2. **MongoDB replica set** for high availability
3. **Vault clustering** for production workloads
4. **Container orchestration** with Kubernetes

### Monitoring
1. **Prometheus metrics** for monitoring
2. **Grafana dashboards** for visualization
3. **ELK stack** for centralized logging
4. **Health checks** and alerting

---

## 🛠️ Development Workflow

### Code Changes
```powershell
# Backend changes
docker-compose build backend
docker-compose up -d backend

# Frontend changes
docker-compose build frontend
docker-compose up -d frontend

# View updated logs
docker-compose logs -f backend frontend
```

### Database Operations
```powershell
# Access MongoDB shell
docker exec -it credentials-mongodb mongosh mongodb://admin:password123@localhost:27017/credentials_db

# Backup data
docker exec credentials-mongodb mongodump --uri="mongodb://admin:password123@localhost:27017/credentials_db" --out=/backup

# Restore data
docker exec credentials-mongodb mongorestore --uri="mongodb://admin:password123@localhost:27017/credentials_db" /backup
```

### Vault Operations
```powershell
# Access Vault CLI
docker exec -it credentials-vault vault status

# List secrets
docker exec -it credentials-vault vault kv list secret/

# Read application secrets
docker exec -it credentials-vault vault kv get secret/app/config
```

---

## 🎉 Success Verification

Your deployment is successful when:

✅ **All 4 containers running** in Docker Desktop
✅ **Frontend accessible** at http://localhost:3000
✅ **Vault UI accessible** at http://localhost:8200/ui
✅ **Dynamic credentials rotating** every 10 seconds
✅ **Database connections working** with Vault credentials
✅ **Real-time updates** visible in the dashboard
✅ **Activity logs showing** Vault lease operations

**🔐 You now have a complete dynamic secrets management system running on Windows!**
