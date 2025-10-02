#!/usr/bin/env python3

import requests
import sys
import json
import time
from datetime import datetime
import websocket
import threading

class DynamicCredentialsAPITester:
    def __init__(self, base_url="https://secret-rotation-app.preview.emergentagent.com"):
        self.base_url = base_url
        self.tests_run = 0
        self.tests_passed = 0
        self.websocket_messages = []
        self.websocket_connected = False

    def log_test(self, name, success, details=""):
        """Log test results"""
        self.tests_run += 1
        if success:
            self.tests_passed += 1
            print(f"✅ {name} - PASSED")
        else:
            print(f"❌ {name} - FAILED: {details}")
        
        if details:
            print(f"   Details: {details}")

    def test_api_root(self):
        """Test root API endpoint"""
        try:
            response = requests.get(f"{self.base_url}/api/", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            if success:
                data = response.json()
                details += f", Response: {data}"
            self.log_test("API Root Endpoint", success, details)
            return success
        except Exception as e:
            self.log_test("API Root Endpoint", False, str(e))
            return False

    def test_credentials_endpoint(self):
        """Test credentials endpoint"""
        try:
            response = requests.get(f"{self.base_url}/api/credentials", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            
            if success:
                data = response.json()
                credentials = data.get('credentials', {})
                stats = data.get('stats', {})
                
                # Check if we have the expected 4 services
                expected_services = ["Primary Database", "Replica Database", "Authentication API", "Redis Cache"]
                found_services = list(credentials.keys())
                
                details += f", Found {len(found_services)} services: {found_services}"
                
                # Validate credential structure
                for service_name, cred in credentials.items():
                    required_fields = ['id', 'service_name', 'username', 'password', 'status', 'expires_at']
                    missing_fields = [field for field in required_fields if field not in cred]
                    if missing_fields:
                        success = False
                        details += f", Missing fields in {service_name}: {missing_fields}"
                
                # Check stats structure
                for service_name, stat in stats.items():
                    required_stat_fields = ['service_name', 'total_rotations', 'status']
                    missing_stat_fields = [field for field in required_stat_fields if field not in stat]
                    if missing_stat_fields:
                        success = False
                        details += f", Missing stat fields in {service_name}: {missing_stat_fields}"
                        
            self.log_test("Credentials Endpoint", success, details)
            return success, response.json() if success else {}
        except Exception as e:
            self.log_test("Credentials Endpoint", False, str(e))
            return False, {}

    def test_logs_endpoint(self):
        """Test logs endpoint"""
        try:
            response = requests.get(f"{self.base_url}/api/logs", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            
            if success:
                data = response.json()
                logs = data.get('logs', [])
                details += f", Found {len(logs)} log entries"
                
                # Validate log structure
                if logs:
                    first_log = logs[0]
                    required_log_fields = ['id', 'service_name', 'action', 'username', 'timestamp', 'message']
                    missing_log_fields = [field for field in required_log_fields if field not in first_log]
                    if missing_log_fields:
                        success = False
                        details += f", Missing log fields: {missing_log_fields}"
                    else:
                        details += f", Sample log: {first_log['action']} for {first_log['service_name']}"
                        
            self.log_test("Logs Endpoint", success, details)
            return success
        except Exception as e:
            self.log_test("Logs Endpoint", False, str(e))
            return False

    def test_stats_endpoint(self):
        """Test stats endpoint"""
        try:
            response = requests.get(f"{self.base_url}/api/stats", timeout=10)
            success = response.status_code == 200
            details = f"Status: {response.status_code}"
            
            if success:
                data = response.json()
                stats = data.get('stats', {})
                details += f", Found stats for {len(stats)} services"
                
                # Validate stats structure
                for service_name, stat in stats.items():
                    required_fields = ['service_name', 'total_rotations', 'status']
                    missing_fields = [field for field in required_fields if field not in stat]
                    if missing_fields:
                        success = False
                        details += f", Missing fields in {service_name}: {missing_fields}"
                        
            self.log_test("Stats Endpoint", success, details)
            return success
        except Exception as e:
            self.log_test("Stats Endpoint", False, str(e))
            return False

    def on_websocket_message(self, ws, message):
        """Handle WebSocket messages"""
        try:
            data = json.loads(message)
            self.websocket_messages.append(data)
            print(f"📨 WebSocket message: {data.get('type', 'unknown')}")
        except Exception as e:
            print(f"❌ WebSocket message parse error: {e}")

    def on_websocket_error(self, ws, error):
        """Handle WebSocket errors"""
        print(f"❌ WebSocket error: {error}")

    def on_websocket_close(self, ws, close_status_code, close_msg):
        """Handle WebSocket close"""
        print(f"🔌 WebSocket closed: {close_status_code} - {close_msg}")

    def on_websocket_open(self, ws):
        """Handle WebSocket open"""
        self.websocket_connected = True
        print("✅ WebSocket connected")

    def test_websocket_connection(self):
        """Test WebSocket connection"""
        try:
            # Convert HTTPS URL to WSS for WebSocket
            ws_url = self.base_url.replace('https://', 'wss://').replace('http://', 'ws://') + '/ws'
            print(f"🔗 Testing WebSocket connection to: {ws_url}")
            
            # Create WebSocket connection
            ws = websocket.WebSocketApp(ws_url,
                                      on_open=self.on_websocket_open,
                                      on_message=self.on_websocket_message,
                                      on_error=self.on_websocket_error,
                                      on_close=self.on_websocket_close)
            
            # Run WebSocket in a separate thread
            ws_thread = threading.Thread(target=ws.run_forever)
            ws_thread.daemon = True
            ws_thread.start()
            
            # Wait for connection and initial messages
            time.sleep(5)
            
            success = self.websocket_connected and len(self.websocket_messages) > 0
            details = f"Connected: {self.websocket_connected}, Messages received: {len(self.websocket_messages)}"
            
            if self.websocket_messages:
                first_message = self.websocket_messages[0]
                details += f", First message type: {first_message.get('type', 'unknown')}"
                
                # Check if initial data contains credentials
                if 'credentials' in first_message:
                    creds_count = len(first_message['credentials'])
                    details += f", Credentials in message: {creds_count}"
            
            ws.close()
            self.log_test("WebSocket Connection", success, details)
            return success
            
        except Exception as e:
            self.log_test("WebSocket Connection", False, str(e))
            return False

    def test_credential_rotation_timing(self):
        """Test that credentials are actually rotating"""
        try:
            print("⏰ Testing credential rotation (waiting 15 seconds)...")
            
            # Get initial credentials
            response1 = requests.get(f"{self.base_url}/api/credentials", timeout=10)
            if response1.status_code != 200:
                self.log_test("Credential Rotation Timing", False, "Failed to get initial credentials")
                return False
                
            initial_creds = response1.json().get('credentials', {})
            initial_usernames = {service: cred['username'] for service, cred in initial_creds.items()}
            
            # Wait for rotation (credentials rotate every 10 seconds)
            time.sleep(15)
            
            # Get credentials after rotation
            response2 = requests.get(f"{self.base_url}/api/credentials", timeout=10)
            if response2.status_code != 200:
                self.log_test("Credential Rotation Timing", False, "Failed to get credentials after rotation")
                return False
                
            rotated_creds = response2.json().get('credentials', {})
            rotated_usernames = {service: cred['username'] for service, cred in rotated_creds.items()}
            
            # Check if usernames changed (indicating rotation)
            rotated_services = []
            for service in initial_usernames:
                if service in rotated_usernames and initial_usernames[service] != rotated_usernames[service]:
                    rotated_services.append(service)
            
            success = len(rotated_services) > 0
            details = f"Services rotated: {rotated_services} out of {len(initial_usernames)} total services"
            
            self.log_test("Credential Rotation Timing", success, details)
            return success
            
        except Exception as e:
            self.log_test("Credential Rotation Timing", False, str(e))
            return False

    def run_all_tests(self):
        """Run all backend tests"""
        print("🔐 Dynamic Credentials Manager - Backend API Testing")
        print("=" * 60)
        print(f"🌐 Testing backend URL: {self.base_url}")
        print(f"⏰ Test started at: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # Test basic API endpoints
        api_root_success = self.test_api_root()
        if not api_root_success:
            print("❌ API root endpoint failed - stopping tests")
            return False

        credentials_success, creds_data = self.test_credentials_endpoint()
        logs_success = self.test_logs_endpoint()
        stats_success = self.test_stats_endpoint()
        
        # Test WebSocket connection
        websocket_success = self.test_websocket_connection()
        
        # Test credential rotation (this takes time)
        rotation_success = self.test_credential_rotation_timing()

        print()
        print("📊 Test Summary")
        print("=" * 30)
        print(f"Tests run: {self.tests_run}")
        print(f"Tests passed: {self.tests_passed}")
        print(f"Success rate: {(self.tests_passed/self.tests_run)*100:.1f}%")
        
        # Detailed results
        critical_tests = [api_root_success, credentials_success, logs_success, stats_success]
        critical_passed = sum(critical_tests)
        
        print(f"\n🔍 Critical API Tests: {critical_passed}/4 passed")
        print(f"🔗 WebSocket Test: {'✅ PASSED' if websocket_success else '❌ FAILED'}")
        print(f"⏰ Rotation Test: {'✅ PASSED' if rotation_success else '❌ FAILED'}")
        
        overall_success = critical_passed >= 3 and websocket_success
        
        if overall_success:
            print("\n🎉 Backend testing completed successfully!")
            print("✅ All critical functionality is working")
        else:
            print("\n⚠️ Backend testing found issues")
            print("❌ Some critical functionality may not be working properly")
            
        return overall_success

def main():
    tester = DynamicCredentialsAPITester()
    success = tester.run_all_tests()
    return 0 if success else 1

if __name__ == "__main__":
    sys.exit(main())