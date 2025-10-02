# 🔐 Dynamic Credentials Manager

A real-time credential rotation demonstration system built with FastAPI, React, and MongoDB. This application showcases dynamic credential management with automatic rotation, live monitoring, and high availability simulation.

![Demo Screenshot](https://via.placeholder.com/800x400/4f46e5/ffffff?text=Dynamic+Credentials+Manager)

## 🌟 Features

### Core Functionality
- **⏱️ Real-time Credential Rotation**: Automatic rotation every 10 seconds
- **📊 Live Dashboard**: Beautiful UI showing current credentials and status
- **🔄 WebSocket Updates**: Real-time updates without page refresh
- **📝 Activity Logging**: Complete audit trail of all credential changes
- **🎯 High Availability**: Simulates multiple service credentials

### Technical Features
- **🚀 FastAPI Backend**: High-performance async API with WebSocket support
- **⚛️ React Frontend**: Modern UI with real-time updates
- **🗄️ MongoDB Integration**: Persistent logging and credential storage
- **🔒 Secure Generation**: Cryptographically secure password generation
- **📈 Statistics Tracking**: Rotation counts and service health monitoring

## 🏗️ Architecture

```
┌─────────────────┐    WebSocket     ┌─────────────────┐
│  React Frontend │◄────────────────►│  FastAPI Backend│
│                 │                  │                 │
│ • Live Dashboard│    REST API      │ • Credential    │
│ • Real-time UI  │◄────────────────►│   Rotation      │
│ • WebSocket     │                  │ • WebSocket     │
└─────────────────┘                  │ • Logging       │
                                     └─────────┬───────┘
                                               │
                                               ▼
                                     ┌─────────────────┐
                                     │   MongoDB       │
                                     │                 │
                                     │ • Credentials   │
                                     │ • Logs          │
                                     │ • Statistics    │
                                     └─────────────────┘
```

## 🚀 Quick Start

### Prerequisites
- Python 3.8+ with pip
- Node.js 14+ with yarn/npm
- MongoDB 4.0+

### Installation

1. **Clone and Setup**
   ```bash
   git clone <repository-url>
   cd dynamic-credentials-manager
   chmod +x install.sh
   ./install.sh
   ```

2. **Start MongoDB**
   ```bash
   sudo systemctl start mongod
   # OR for manual start:
   mongod --dbpath /data/db
   ```

3. **Run the Demo**
   ```bash
   chmod +x run-demo.sh
   ./run-demo.sh
   ```

4. **Open Your Browser**
   Visit: http://localhost:3000

### Manual Setup (Alternative)

**Backend Setup:**
```bash
cd backend
pip install -r requirements.txt
python server.py
```

**Frontend Setup:**
```bash
cd frontend
yarn install
REACT_APP_BACKEND_URL=http://localhost:8001 yarn start
```

## 🎯 Demo Experience

Once running, you'll see:

### 1. **Live Credential Cards**
- 4 simulated services (Primary DB, Replica DB, API Service, Redis Cache)
- Real-time countdown timers (10-second TTL)
- Active credential display with toggle visibility
- Service health indicators

### 2. **Real-time Activity Logs**
- Live feed of credential generation, rotation, and expiration
- Color-coded action badges
- Timestamp tracking
- Service-specific filtering

### 3. **WebSocket Connection Status**
- Live connection indicator
- Real-time data synchronization
- Automatic reconnection handling

## 📊 Monitoring & Logs

### Live Monitoring Commands

**Backend Logs:**
```bash
# Real-time backend activity
tail -f /var/log/supervisor/backend.out.log

# Error logs
tail -f /var/log/supervisor/backend.err.log
```

**Database Monitoring:**
```bash
# MongoDB credential logs
mongosh
use test_database
db.credential_logs.find().sort({timestamp: -1}).limit(10)

# Current active credentials
db.credentials.find({status: "active"})
```

**API Health Check:**
```bash
# Check current credentials
curl http://localhost:8001/api/credentials | jq

# Recent activity logs
curl http://localhost:8001/api/logs | jq
```

### Live Demo Commands

**Show Real-time Credential Changes:**
```bash
# Monitor credentials every 2 seconds
while true; do 
  echo "=== $(date) ==="
  curl -s http://localhost:8001/api/credentials | jq '.credentials | to_entries[] | {service: .key, username: .value.username, expires_at: .value.expires_at}'
  echo
  sleep 2
done
```

**Monitor Rotation Activity:**
```bash
# Watch live log activity
watch -n 1 'curl -s http://localhost:8001/api/logs | jq ".logs[:5][] | {action: .action, service: .service_name, time: .timestamp}"'
```

## 🏭 Production Considerations

### Scaling Recommendations
- **Load Balancer**: Use nginx/HAProxy for multiple backend instances
- **Database Clustering**: MongoDB replica sets for HA
- **Caching**: Redis for credential caching
- **Security**: TLS encryption, API authentication

### Configuration Files

**Backend Environment** (`.env`):
```env
MONGO_URL=mongodb://localhost:27017
DB_NAME=credentials_manager
CORS_ORIGINS=http://localhost:3000
ROTATION_INTERVAL=10  # seconds
PASSWORD_LENGTH=16
```

**Frontend Environment** (`.env`):
```env
REACT_APP_BACKEND_URL=http://localhost:8001
REACT_APP_WS_URL=ws://localhost:8001/ws
```

## 🧪 Testing

### Backend Testing
```bash
cd backend
python -m pytest tests/

# Test WebSocket connection
python -c "
import asyncio, websockets, json

async def test():
    async with websockets.connect('ws://localhost:8001/ws') as ws:
        data = await ws.recv()
        print('Received:', json.loads(data))

asyncio.run(test())
"
```

### Frontend Testing
```bash
cd frontend
yarn test

# E2E testing with Playwright
npx playwright test
```

## 🔧 Troubleshooting

### Common Issues

**MongoDB Connection Issues:**
```bash
# Check MongoDB status
sudo systemctl status mongod

# Start MongoDB
sudo systemctl start mongod

# Check logs
sudo tail -f /var/log/mongodb/mongod.log
```

**WebSocket Connection Fails:**
```bash
# Check if backend is running
curl http://localhost:8001/api/

# Check WebSocket endpoint
curl -i -N -H "Connection: Upgrade" -H "Upgrade: websocket" http://localhost:8001/ws
```

**Frontend Build Issues:**
```bash
# Clear cache and reinstall
rm -rf node_modules package-lock.json
yarn install

# Check environment variables
echo $REACT_APP_BACKEND_URL
```

## 📚 API Documentation

### REST Endpoints

- `GET /api/credentials` - Current active credentials
- `GET /api/logs` - Recent activity logs
- `GET /api/stats` - Service statistics
- `WebSocket /ws` - Real-time updates

### WebSocket Events

```javascript
// Connection established
{"type": "initial_data", "credentials": {...}, "stats": {...}}

// Credential rotation update
{"type": "credentials_update", "credentials": {...}, "stats": {...}}
```

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/amazing-feature`
3. Commit changes: `git commit -m 'Add amazing feature'`
4. Push to branch: `git push origin feature/amazing-feature`
5. Open Pull Request

## 📝 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🙏 Acknowledgments

- FastAPI for the excellent async framework
- React team for the amazing frontend library
- MongoDB for reliable document storage
- shadcn/ui for beautiful React components

---

**🔐 Dynamic Credentials Manager** - Demonstrating secure, real-time credential rotation with modern web technologies.
