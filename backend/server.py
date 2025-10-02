from fastapi import FastAPI, APIRouter, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
from motor.motor_asyncio import AsyncIOMotorClient
import os
import logging
import asyncio
import json
from pathlib import Path
from pydantic import BaseModel, Field
from typing import List, Dict, Optional
import uuid
from datetime import datetime, timezone, timedelta
import secrets
import string
from enum import Enum
from vault_client import get_vault_client, cleanup_vault_client

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# MongoDB connection
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Create the main app
app = FastAPI(title="Dynamic Credentials Manager", version="1.0.0")

# Create a router with the /api prefix
api_router = APIRouter(prefix="/api")

# WebSocket connection manager
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except:
                # Remove dead connections
                self.active_connections.remove(connection)

manager = ConnectionManager()

# Models
class CredentialStatus(str, Enum):
    ACTIVE = "active"
    EXPIRED = "expired"
    ROTATING = "rotating"

class ServiceType(str, Enum):
    DATABASE_A = "database_a"
    DATABASE_B = "database_b"
    API_SERVICE = "api_service"
    CACHE_SERVICE = "cache_service"

class Credential(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    service_name: str
    service_type: ServiceType
    username: str
    password: str
    status: CredentialStatus
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    expires_at: datetime
    ttl_seconds: int = 10
    vault_lease_id: Optional[str] = None
    source: str = "vault"  # "vault" or "fallback"

class CredentialLog(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    service_name: str
    service_type: ServiceType
    action: str  # "generated", "expired", "rotated"
    username: str
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    message: str

class ServiceStats(BaseModel):
    service_name: str
    service_type: ServiceType
    total_rotations: int = 0
    uptime_percentage: float = 100.0
    last_rotation: Optional[datetime] = None
    status: str = "healthy"

# Global state
current_credentials: Dict[str, Credential] = {}
service_stats: Dict[str, ServiceStats] = {}

# Helper functions
def generate_password(length: int = 16) -> str:
    """Generate a secure random password"""
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    return ''.join(secrets.choice(alphabet) for _ in range(length))

def generate_username(service_type: ServiceType) -> str:
    """Generate a username based on service type"""
    prefixes = {
        ServiceType.DATABASE_A: "db_a_user",
        ServiceType.DATABASE_B: "db_b_user", 
        ServiceType.API_SERVICE: "api_user",
        ServiceType.CACHE_SERVICE: "cache_user"
    }
    return f"{prefixes[service_type]}_{secrets.randbelow(9999):04d}"

async def create_credential(service_name: str, service_type: ServiceType) -> Credential:
    """Create a new credential using Vault or fallback"""
    
    # Try to get dynamic credentials from Vault for database services
    if service_type in [ServiceType.DATABASE_A, ServiceType.DATABASE_B]:
        try:
            vault = await get_vault_client()
            username, password, lease_id, ttl = await vault.get_dynamic_db_credentials()
            
            # Test the connection
            connection_test = await vault.test_mongodb_connection(username, password)
            
            credential = Credential(
                service_name=service_name,
                service_type=service_type,
                username=username,
                password=password,
                status=CredentialStatus.ACTIVE,
                expires_at=datetime.now(timezone.utc).replace(microsecond=0) + timedelta(seconds=ttl),
                ttl_seconds=ttl,
                vault_lease_id=lease_id,
                source="vault" if connection_test else "vault-unverified"
            )
            
            logger.info(f"🔐 Created Vault credential for {service_name}: {username} (Lease: {lease_id})")
            
        except Exception as e:
            logger.error(f"Failed to create Vault credential for {service_name}: {e}")
            # Fall back to generated credentials
            username = generate_username(service_type)
            password = generate_password()
            
            credential = Credential(
                service_name=service_name,
                service_type=service_type,
                username=username,
                password=password,
                status=CredentialStatus.ACTIVE,
                expires_at=datetime.now(timezone.utc).replace(microsecond=0) + timedelta(seconds=10),
                ttl_seconds=10,
                source="fallback"
            )
    else:
        # For non-database services, use generated credentials
        username = generate_username(service_type)
        password = generate_password()
        
        credential = Credential(
            service_name=service_name,
            service_type=service_type,
            username=username,
            password=password,
            status=CredentialStatus.ACTIVE,
            expires_at=datetime.now(timezone.utc).replace(microsecond=0) + timedelta(seconds=10),
            ttl_seconds=10,
            source="generated"
        )
    
    # Store in database
    await db.credentials.insert_one(credential.dict())
    
    # Log the action
    log_entry = CredentialLog(
        service_name=service_name,
        service_type=service_type,
        action="generated",
        username=username,
        message=f"New credential generated for {service_name}"
    )
    await db.credential_logs.insert_one(log_entry.dict())
    
    return credential

async def expire_credential(credential: Credential):
    """Mark a credential as expired and revoke from Vault if needed"""
    credential.status = CredentialStatus.EXPIRED
    
    # Revoke from Vault if it's a Vault credential
    if credential.vault_lease_id and credential.source == "vault":
        try:
            vault = await get_vault_client()
            await vault.revoke_credential(credential.vault_lease_id)
            logger.info(f"🗑️  Revoked Vault lease: {credential.vault_lease_id}")
        except Exception as e:
            logger.error(f"Failed to revoke Vault credential {credential.vault_lease_id}: {e}")
    
    # Update in database
    await db.credentials.update_one(
        {"id": credential.id},
        {"$set": {"status": CredentialStatus.EXPIRED}}
    )
    
    # Log the expiration
    source_info = f" (Source: {credential.source})"
    if credential.vault_lease_id:
        source_info += f" [Lease: {credential.vault_lease_id[:8]}...]"
    
    log_entry = CredentialLog(
        service_name=credential.service_name,
        service_type=credential.service_type,
        action="expired",
        username=credential.username,
        message=f"Credential expired for {credential.service_name}{source_info}"
    )
    await db.credential_logs.insert_one(log_entry.dict())

async def rotate_credentials():
    """Background task to rotate credentials every 10 seconds"""
    services = [
        ("Primary Database", ServiceType.DATABASE_A),
        ("Replica Database", ServiceType.DATABASE_B),
        ("Authentication API", ServiceType.API_SERVICE),
        ("Redis Cache", ServiceType.CACHE_SERVICE)
    ]
    
    # Initialize services
    for service_name, service_type in services:
        if service_name not in current_credentials:
            credential = await create_credential(service_name, service_type)
            current_credentials[service_name] = credential
            
            # Initialize stats
            service_stats[service_name] = ServiceStats(
                service_name=service_name,
                service_type=service_type
            )
    
    while True:
        try:
            await asyncio.sleep(10)  # Wait 10 seconds
            
            # Rotate each service's credentials
            for service_name, service_type in services:
                if service_name in current_credentials:
                    # Expire old credential
                    old_credential = current_credentials[service_name]
                    await expire_credential(old_credential)
                    
                    # Create new credential
                    new_credential = await create_credential(service_name, service_type)
                    current_credentials[service_name] = new_credential
                    
                    # Update stats
                    stats = service_stats[service_name]
                    stats.total_rotations += 1
                    stats.last_rotation = datetime.now(timezone.utc)
                    
                    # Log rotation
                    log_entry = CredentialLog(
                        service_name=service_name,
                        service_type=service_type,
                        action="rotated",
                        username=new_credential.username,
                        message=f"Credential rotated for {service_name} (#{stats.total_rotations})"
                    )
                    await db.credential_logs.insert_one(log_entry.dict())
            
            # Broadcast update to all connected clients
            await manager.broadcast({
                "type": "credentials_update",
                "credentials": {k: v.dict() for k, v in current_credentials.items()},
                "stats": {k: v.dict() for k, v in service_stats.items()},
                "timestamp": datetime.now(timezone.utc).isoformat()
            })
            
            logger.info(f"Rotated credentials for all services at {datetime.now(timezone.utc)}")
            
        except Exception as e:
            logger.error(f"Error in credential rotation: {e}")
            await asyncio.sleep(1)

# WebSocket endpoint
@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await manager.connect(websocket)
    try:
        # Wait a moment for credentials to be initialized
        await asyncio.sleep(1)
        
        # Send initial data
        initial_data = {
            "type": "initial_data",
            "credentials": {k: v.dict() for k, v in current_credentials.items()},
            "stats": {k: v.dict() for k, v in service_stats.items()}
        }
        logger.info(f"Sending initial WebSocket data with {len(current_credentials)} credentials")
        await websocket.send_text(json.dumps(initial_data))
        
        while True:
            # Keep connection alive
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        manager.disconnect(websocket)

# API Routes
@api_router.get("/")
async def root():
    return {"message": "Dynamic Credentials Manager API"}

@api_router.get("/credentials")
async def get_current_credentials():
    return {
        "credentials": {k: v.dict() for k, v in current_credentials.items()},
        "stats": {k: v.dict() for k, v in service_stats.items()}
    }

@api_router.get("/logs")
async def get_recent_logs(limit: int = 50):
    logs = await db.credential_logs.find().sort("timestamp", -1).limit(limit).to_list(limit)
    # Convert ObjectId to string for JSON serialization
    for log in logs:
        if "_id" in log:
            log["_id"] = str(log["_id"])
    return {"logs": logs}

@api_router.get("/stats")
async def get_service_stats():
    return {"stats": {k: v.dict() for k, v in service_stats.items()}}

@api_router.get("/vault/status")
async def get_vault_status():
    """Get Vault health and statistics"""
    try:
        vault = await get_vault_client()
        health = await vault.get_vault_health()
        stats = vault.get_credential_stats()
        
        return {
            "vault_health": health,
            "credential_stats": stats,
            "status": "connected" if not health.get("sealed") else "sealed"
        }
    except Exception as e:
        logger.error(f"Failed to get Vault status: {e}")
        return {
            "vault_health": {"error": str(e)},
            "credential_stats": {},
            "status": "disconnected"
        }

@api_router.post("/vault/test-credentials")
async def test_vault_credentials():
    """Test getting new credentials from Vault"""
    try:
        vault = await get_vault_client()
        username, password, lease_id, ttl = await vault.get_dynamic_db_credentials()
        
        # Test MongoDB connection
        connection_test = await vault.test_mongodb_connection(username, password)
        
        return {
            "success": True,
            "credentials": {
                "username": username,
                "password": password[:4] + "***",  # Masked for security
                "lease_id": lease_id,
                "ttl": ttl
            },
            "connection_test": connection_test,
            "message": "Successfully generated and tested Vault credentials"
        }
    except Exception as e:
        logger.error(f"Vault credential test failed: {e}")
        return {
            "success": False,
            "error": str(e),
            "message": "Failed to generate or test Vault credentials"
        }

# Include the router in the main app
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_credentials=True,
    allow_origins=os.environ.get('CORS_ORIGINS', '*').split(','),
    allow_methods=["*"],
    allow_headers=["*"],
)

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@app.on_event("startup")
async def startup_event():
    logger.info("Starting Dynamic Credentials Manager...")
    # Start the credential rotation task
    asyncio.create_task(rotate_credentials())

@app.on_event("shutdown")
async def shutdown_db_client():
    client.close()
    await cleanup_vault_client()
