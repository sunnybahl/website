import React, { useState, useEffect, useCallback } from 'react';
import './App.css';
import { Card, CardContent, CardHeader, CardTitle } from './components/ui/card';
import { Badge } from './components/ui/badge';
import { Button } from './components/ui/button';
import { Separator } from './components/ui/separator';
import { ScrollArea } from './components/ui/scroll-area';
import { Progress } from './components/ui/progress';
import { Alert, AlertDescription } from './components/ui/alert';
import { Shield, Database, Key, Clock, Activity, Eye, EyeOff } from 'lucide-react';

const BACKEND_URL = process.env.REACT_APP_BACKEND_URL;

function App() {
  const [credentials, setCredentials] = useState({});
  const [stats, setStats] = useState({});
  const [logs, setLogs] = useState([]);
  const [connectionStatus, setConnectionStatus] = useState('disconnected');
  const [showPasswords, setShowPasswords] = useState({});
  const [countdown, setCountdown] = useState({});
  const [vaultStatus, setVaultStatus] = useState({ status: 'unknown', health: {} });

  // WebSocket connection
  const connectWebSocket = useCallback(() => {
    const wsUrl = BACKEND_URL.replace('https://', 'wss://').replace('http://', 'ws://') + '/ws';
    const ws = new WebSocket(wsUrl);

    ws.onopen = () => {
      console.log('WebSocket connected');
      setConnectionStatus('connected');
    };

    ws.onmessage = (event) => {
      console.log('WebSocket message received:', event.data);
      const data = JSON.parse(event.data);
      
      if (data.type === 'initial_data' || data.type === 'credentials_update') {
        console.log('Credentials data:', data.credentials);
        console.log('Stats data:', data.stats);
        setCredentials(data.credentials || {});
        setStats(data.stats || {});
        
        // Initialize countdown for each service
        const newCountdown = {};
        Object.entries(data.credentials || {}).forEach(([service, cred]) => {
          const expiresAt = new Date(cred.expires_at);
          const now = new Date();
          const remaining = Math.max(0, Math.floor((expiresAt - now) / 1000));
          newCountdown[service] = remaining;
        });
        setCountdown(newCountdown);
      }
    };

    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setConnectionStatus('disconnected');
      // Reconnect after 3 seconds
      setTimeout(connectWebSocket, 3000);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
      setConnectionStatus('error');
    };

    return ws;
  }, []);

  // Fetch credentials via API as fallback
  const fetchCredentials = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/credentials`);
      const data = await response.json();
      console.log('Fetched credentials via API:', data.credentials);
      setCredentials(data.credentials || {});
      setStats(data.stats || {});
      
      // Initialize countdown for each service
      const newCountdown = {};
      Object.entries(data.credentials || {}).forEach(([service, cred]) => {
        const expiresAt = new Date(cred.expires_at);
        const now = new Date();
        const remaining = Math.max(0, Math.floor((expiresAt - now) / 1000));
        newCountdown[service] = remaining;
      });
      setCountdown(newCountdown);
    } catch (error) {
      console.error('Error fetching credentials:', error);
    }
  };

  // Fetch Vault status
  const fetchVaultStatus = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/vault/status`);
      const data = await response.json();
      setVaultStatus(data);
    } catch (error) {
      console.error('Error fetching Vault status:', error);
      setVaultStatus({ status: 'error', health: { error: error.message } });
    }
  };

  // Fetch logs
  const fetchLogs = async () => {
    try {
      const response = await fetch(`${BACKEND_URL}/api/logs`);
      const data = await response.json();
      setLogs(data.logs || []);
    } catch (error) {
      console.error('Error fetching logs:', error);
    }
  };

  // Toggle password visibility
  const togglePasswordVisibility = (service) => {
    setShowPasswords(prev => ({
      ...prev,
      [service]: !prev[service]
    }));
  };

  // Countdown timer
  useEffect(() => {
    const timer = setInterval(() => {
      setCountdown(prev => {
        const newCountdown = { ...prev };
        Object.keys(newCountdown).forEach(service => {
          if (newCountdown[service] > 0) {
            newCountdown[service] -= 1;
          }
        });
        return newCountdown;
      });
    }, 1000);

    return () => clearInterval(timer);
  }, []);

  useEffect(() => {
    const ws = connectWebSocket();
    fetchLogs();
    fetchCredentials(); // Initial fetch
    fetchVaultStatus(); // Initial Vault status
    
    // Fetch data every 5 seconds as fallback
    const logsInterval = setInterval(fetchLogs, 5000);
    const credentialsInterval = setInterval(fetchCredentials, 5000);
    const vaultInterval = setInterval(fetchVaultStatus, 10000);

    return () => {
      ws.close();
      clearInterval(logsInterval);
      clearInterval(credentialsInterval);
      clearInterval(vaultInterval);
    };
  }, [connectWebSocket]);

  const getServiceIcon = (serviceType) => {
    switch (serviceType) {
      case 'database_a':
      case 'database_b':
        return <Database className="w-5 h-5" />;
      case 'api_service':
        return <Shield className="w-5 h-5" />;
      case 'cache_service':
        return <Activity className="w-5 h-5" />;
      default:
        return <Key className="w-5 h-5" />;
    }
  };

  const getStatusColor = (status) => {
    switch (status) {
      case 'active':
        return 'bg-emerald-500';
      case 'expired':
        return 'bg-red-500';
      case 'rotating':
        return 'bg-amber-500';
      default:
        return 'bg-gray-500';
    }
  };

  const formatTime = (timestamp) => {
    return new Date(timestamp).toLocaleTimeString();
  };

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-slate-100 p-6">
      <div className="max-w-7xl mx-auto space-y-6">
        {/* Header */}
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-4xl font-bold text-slate-800 mb-2">Dynamic Credentials Manager</h1>
            <p className="text-slate-600">Real-time credential rotation with 10-second TTL</p>
          </div>
          <div className="flex items-center gap-2">
            <div className="flex items-center gap-3">
              <Badge 
                variant={connectionStatus === 'connected' ? 'default' : 'destructive'}
                className="px-3 py-1"
              >
                <div className={`w-2 h-2 rounded-full mr-2 ${
                  connectionStatus === 'connected' ? 'bg-emerald-400' : 'bg-red-400'
                }`} />
                WebSocket: {connectionStatus === 'connected' ? 'Connected' : 'Disconnected'}
              </Badge>
              
              <Badge 
                variant={vaultStatus.status === 'connected' ? 'default' : 
                        vaultStatus.status === 'sealed' ? 'secondary' : 'destructive'}
                className="px-3 py-1"
              >
                <Shield className="w-3 h-3 mr-2" />
                Vault: {vaultStatus.status === 'connected' ? 'Active' : 
                       vaultStatus.status === 'sealed' ? 'Sealed' : 'Disconnected'}
              </Badge>
            </div>
          </div>
        </div>

        {/* Demo Notice */}
        <Alert className="bg-amber-50 border-amber-200">
          <AlertDescription className="text-amber-800">
            🔍 <strong>LIVE DEMO:</strong> Actual passwords are displayed in real-time. Watch them change every 10 seconds during credential rotation!
          </AlertDescription>
        </Alert>

        {/* Connection Alert */}
        {connectionStatus !== 'connected' && (
          <Alert>
            <AlertDescription>
              WebSocket connection is {connectionStatus}. Real-time updates may not work properly.
            </AlertDescription>
          </Alert>
        )}

        {/* Debug Info */}
        {Object.keys(credentials).length === 0 && (
          <div className="text-center text-gray-500 mb-4">
            Loading credentials... (WebSocket: {connectionStatus})
          </div>
        )}
        
        {/* Credentials Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
          {Object.entries(credentials).map(([serviceName, cred]) => {
            const timeLeft = countdown[serviceName] || 0;
            const progress = (timeLeft / 10) * 100;
            
            return (
              <Card key={serviceName} className="relative overflow-hidden">
                <CardHeader className="pb-3">
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      {getServiceIcon(cred.service_type)}
                      <div className="flex flex-col">
                        <CardTitle className="text-lg">{serviceName}</CardTitle>
                        {cred.source && (
                          <span className="text-xs text-slate-500 flex items-center gap-1">
                            {cred.source === 'vault' ? (
                              <>
                                <Shield className="w-3 h-3 text-emerald-600" />
                                Vault Dynamic
                              </>
                            ) : cred.source === 'generated' ? (
                              <>
                                <Key className="w-3 h-3 text-blue-600" />
                                Generated
                              </>
                            ) : (
                              <>
                                <Activity className="w-3 h-3 text-amber-600" />
                                {cred.source}
                              </>
                            )}
                          </span>
                        )}
                      </div>
                    </div>
                    <Badge 
                      className={`${getStatusColor(cred.status)} text-white border-0`}
                      data-testid={`${serviceName}-status-badge`}
                    >
                      {cred.status}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent className="space-y-4">
                  {/* Countdown */}
                  <div className="space-y-2">
                    <div className="flex items-center justify-between text-sm">
                      <span className="flex items-center gap-1">
                        <Clock className="w-4 h-4" />
                        Expires in:
                      </span>
                      <span className="font-mono font-bold" data-testid={`${serviceName}-countdown`}>
                        {timeLeft}s
                      </span>
                    </div>
                    <Progress value={progress} className="h-2" />
                  </div>

                  <Separator />

                  {/* Credentials */}
                  <div className="space-y-3">
                    <div>
                      <label className="text-xs text-slate-500 uppercase tracking-wide">Username</label>
                      <p className="font-mono text-sm bg-slate-100 p-2 rounded border" data-testid={`${serviceName}-username`}>
                        {cred.username}
                      </p>
                    </div>
                    <div>
                      <div className="flex items-center justify-between mb-1">
                        <label className="text-xs text-slate-500 uppercase tracking-wide">Password (Live)</label>
                        <Button
                          variant="ghost"
                          size="sm"
                          onClick={() => togglePasswordVisibility(serviceName)}
                          className="h-6 w-6 p-0"
                          data-testid={`${serviceName}-password-toggle`}
                        >
                          {showPasswords[serviceName] ? 
                            <Eye className="w-3 h-3" /> : 
                            <EyeOff className="w-3 h-3" />
                          }
                        </Button>
                      </div>
                      <p className="font-mono text-sm bg-slate-100 p-2 rounded border break-all" data-testid={`${serviceName}-password`}>
                        {showPasswords[serviceName] ? '••••••••••••••••' : cred.password}
                      </p>
                    </div>
                  </div>

                  {/* Stats */}
                  {stats[serviceName] && (
                    <div className="pt-2 border-t">
                      <p className="text-xs text-slate-500">
                        Rotations: <span className="font-semibold" data-testid={`${serviceName}-rotation-count`}>
                          {stats[serviceName].total_rotations}
                        </span>
                      </p>
                    </div>
                  )}
                </CardContent>
              </Card>
            );
          })}
        </div>

        {/* Logs Panel */}
        <Card>
          <CardHeader>
            <CardTitle>Credential Activity Logs</CardTitle>
          </CardHeader>
          <CardContent>
            <ScrollArea className="h-80">
              <div className="space-y-2">
                {logs.map((log, index) => (
                  <div 
                    key={log.id || index} 
                    className="flex items-center gap-3 p-3 bg-slate-50 rounded-lg"
                    data-testid={`log-entry-${index}`}
                  >
                    <Badge 
                      variant="outline"
                      className={`
                        ${log.action === 'generated' ? 'border-emerald-500 text-emerald-700' : ''}
                        ${log.action === 'expired' ? 'border-red-500 text-red-700' : ''}
                        ${log.action === 'rotated' ? 'border-blue-500 text-blue-700' : ''}
                      `}
                    >
                      {log.action}
                    </Badge>
                    <div className="flex-1">
                      <p className="text-sm">{log.message}</p>
                      <p className="text-xs text-slate-500">
                        {log.service_name} • {formatTime(log.timestamp)}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </ScrollArea>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default App;
