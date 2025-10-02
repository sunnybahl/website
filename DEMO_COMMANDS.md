# 🔥 Dynamic Credentials Manager - Live Demo Commands

## 🚀 Quick Demo Start

```bash
# Start the complete demo
./run-demo.sh

# Or manually:
cd backend && python server.py &
cd frontend && REACT_APP_BACKEND_URL=http://localhost:8001 yarn start
```

## 📊 Real-time Monitoring Commands

### 1. Watch Live Credential Rotation
```bash
# Monitor credentials every 2 seconds - SEE THEM CHANGE LIVE!
while true; do 
  clear
  echo "🔄 LIVE CREDENTIAL ROTATION - $(date)"
  echo "========================================="
  curl -s http://localhost:8001/api/credentials | jq -r '
    .credentials | to_entries[] | 
    "🔑 \(.key): \(.value.username) | Expires: \(.value.expires_at) | Rotations: \(.value.ttl_seconds)"
  '
  echo
  echo "⏰ Credentials rotate every 10 seconds..."
  sleep 3
done
```

### 2. Live Activity Log Stream
```bash
# Watch credential generation/expiration in real-time
watch -n 1 '
echo "📝 LIVE CREDENTIAL ACTIVITY";
echo "============================";
curl -s http://localhost:8001/api/logs | jq -r "
  .logs[:8][] | 
  \"\(.timestamp | strftime(\\\"%H:%M:%S\\\")) | \(.action | ascii_upcase) | \(.service_name) | \(.username)\"
"'
```

### 3. Statistics Dashboard
```bash
# Live rotation statistics
watch -n 2 '
echo "📈 ROTATION STATISTICS";
echo "======================";
curl -s http://localhost:8001/api/stats | jq -r "
  .stats | to_entries[] | 
  \"\(.key): \(.value.total_rotations) rotations | Health: \(.value.status)\"
"'
```

### 4. WebSocket Connection Test
```bash
# Test WebSocket real-time updates
python3 -c "
import asyncio, websockets, json

async def monitor_websocket():
    uri = 'ws://localhost:8001/ws'
    print('🔗 Connecting to WebSocket...')
    
    async with websockets.connect(uri) as websocket:
        print('✅ Connected! Listening for real-time updates...')
        print('=' * 50)
        
        async for message in websocket:
            data = json.loads(message)
            print(f'📨 Update Type: {data.get(\"type\")}')
            
            if 'credentials' in data:
                creds = data['credentials']
                print(f'🔑 Active Services: {len(creds)}')
                for name, cred in creds.items():
                    print(f'   {name}: {cred[\"username\"]} (expires: {cred[\"expires_at\"]})')
            print('-' * 30)

asyncio.run(monitor_websocket())
"
```

## 🔧 Backend Log Monitoring

### Backend Activity Logs
```bash
# Follow backend logs in real-time
tail -f /var/log/supervisor/backend.out.log

# Filter for rotation events only
tail -f /var/log/supervisor/backend.out.log | grep "Rotated credentials"
```

### Error Monitoring
```bash
# Watch for any backend errors
tail -f /var/log/supervisor/backend.err.log
```

## 💾 Database Inspection

### MongoDB Live Queries
```bash
# Connect to MongoDB and run live queries
mongosh

# Switch to the app database
use test_database

# Watch credential changes in real-time
while(true) {
  print("🗄️  Latest Credential Logs:");
  print("===========================");
  db.credential_logs
    .find()
    .sort({timestamp: -1})
    .limit(5)
    .forEach(log => {
      print(`${log.timestamp} | ${log.action.toUpperCase()} | ${log.service_name} | ${log.username}`);
    });
  print("");
  sleep(3000);
}
```

### Current Active Credentials
```bash
# Query current credentials
mongosh --eval "
  use test_database;
  db.credentials.find({status: 'active'}).forEach(
    cred => print(cred.service_name + ': ' + cred.username + ' | ' + cred.expires_at)
  );
"
```

## 🌐 Frontend Testing

### API Health Checks
```bash
# Test all API endpoints
echo "🏥 API Health Check"
echo "==================="

echo "✓ Root endpoint:"
curl -s http://localhost:8001/api/ | jq

echo "✓ Credentials endpoint:"
curl -s http://localhost:8001/api/credentials | jq '.credentials | keys'

echo "✓ Logs endpoint:"
curl -s http://localhost:8001/api/logs | jq '.logs | length'

echo "✓ Stats endpoint:"
curl -s http://localhost:8001/api/stats | jq '.stats | keys'
```

### Load Testing
```bash
# Simulate multiple concurrent users
echo "🔄 Load Testing Credential API..."
for i in {1..10}; do
  curl -s http://localhost:8001/api/credentials > /dev/null &
done
wait
echo "✅ Load test completed"
```

## 🎯 High Availability Demo

### Service Failure Simulation
```bash
# Watch what happens when credentials expire
echo "⚡ Credential Expiration Simulation"
echo "===================================="
echo "Watch the UI as credentials expire and regenerate every 10 seconds..."

# Monitor expiration times
while true; do
  echo "$(date): Checking expiration times..."
  curl -s http://localhost:8001/api/credentials | jq -r '
    .credentials | to_entries[] | 
    "Service: \(.key) | Expires: \(.value.expires_at) | Username: \(.value.username)"
  '
  echo "---"
  sleep 5
done
```

## 🔍 Debugging Commands

### Network Debugging
```bash
# Check if ports are open
netstat -tlnp | grep -E ':8001|:3000'

# Test WebSocket connectivity
curl -i -N \
  -H "Connection: Upgrade" \
  -H "Upgrade: websocket" \
  -H "Sec-WebSocket-Key: x3JJHMbDL1EzLkh9GBhXDw==" \
  -H "Sec-WebSocket-Version: 13" \
  http://localhost:8001/ws
```

### Process Monitoring
```bash
# Check running processes
ps aux | grep -E 'python|node|yarn'

# Monitor resource usage
top -p $(pgrep -f 'server.py|yarn')
```

## 🎬 Demo Presentation Flow

### Step 1: Show Architecture
```bash
cat README.md | grep -A 20 "Architecture"
```

### Step 2: Start Services & Show Real-time Rotation
```bash
./run-demo.sh &
# Wait 30 seconds, then open browser to http://localhost:3000
```

### Step 3: Live Command Demo
```bash
# Run the real-time monitoring command while showing the UI
while true; do 
  clear
  echo "🔄 LIVE DEMO - Credentials rotating every 10 seconds!"
  curl -s http://localhost:8001/api/credentials | jq -r '
    .credentials | to_entries[] | 
    "🔑 \(.key): \(.value.username)"
  '
  sleep 10
done
```

### Step 4: Show Logs & Database
```bash
# Show live activity logs
curl -s http://localhost:8001/api/logs | jq '.logs[:10][] | {action, service, time: .timestamp}'
```

## 📱 Mobile Demo (Optional)
```bash
# Make accessible on mobile devices in same network
# Find your IP address
ip addr show | grep 'inet ' | grep -v '127.0.0.1'

# Update frontend environment
export REACT_APP_BACKEND_URL=http://YOUR_IP_ADDRESS:8001
yarn start
```

---

## 🏁 Demo Cleanup
```bash
# Stop all services
pkill -f 'server.py'
pkill -f 'yarn start'

# Or use Ctrl+C in the run-demo.sh terminal
```

**🎯 Pro Tip**: Run multiple terminal windows with different monitoring commands to create an impressive live demo showing real-time credential rotation from multiple angles!