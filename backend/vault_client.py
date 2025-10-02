"""
HashiCorp Vault integration for dynamic secrets management
"""

import os
import asyncio
import aiohttp
import logging
from datetime import datetime, timezone, timedelta
from typing import Dict, Optional, Tuple
import json

logger = logging.getLogger(__name__)

class VaultClient:
    def __init__(self, vault_url: str = None, vault_token: str = None):
        self.vault_url = vault_url or os.environ.get('VAULT_URL', 'http://localhost:8200')
        self.vault_token = vault_token or os.environ.get('VAULT_TOKEN', 'myroot')
        self.session = None
        self.current_db_creds = {}
        self.credential_leases = {}
        
    async def __aenter__(self):
        self.session = aiohttp.ClientSession()
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.close()
    
    async def get_vault_health(self) -> Dict:
        """Check Vault health status"""
        try:
            async with self.session.get(f"{self.vault_url}/v1/sys/health") as response:
                return await response.json()
        except Exception as e:
            logger.error(f"Failed to check Vault health: {e}")
            return {"sealed": True, "error": str(e)}
    
    async def get_dynamic_db_credentials(self) -> Tuple[str, str, str, int]:
        """
        Get dynamic database credentials from Vault
        Returns: (username, password, lease_id, ttl_seconds)
        """
        try:
            headers = {"X-Vault-Token": self.vault_token}
            url = f"{self.vault_url}/v1/database/creds/mongodb-role"
            
            async with self.session.get(url, headers=headers) as response:
                if response.status == 200:
                    data = await response.json()
                    creds = data.get('data', {})\n                    lease_id = data.get('lease_id')\n                    lease_duration = data.get('lease_duration', 10)\n                    \n                    username = creds.get('username')\n                    password = creds.get('password')\n                    \n                    if username and password:\n                        # Store lease info for renewal/revocation\n                        self.credential_leases[lease_id] = {\n                            'username': username,\n                            'created_at': datetime.now(timezone.utc),\n                            'ttl': lease_duration\n                        }\n                        \n                        logger.info(f\"🔑 Generated new Vault DB credentials: {username} (TTL: {lease_duration}s)\")\n                        return username, password, lease_id, lease_duration\n                    \n        except Exception as e:\n            logger.error(f\"Failed to get dynamic credentials from Vault: {e}")\n            \n        # Fallback to static credentials if Vault is unavailable\n        return self._generate_fallback_credentials()\n    \n    def _generate_fallback_credentials(self) -> Tuple[str, str, str, int]:\n        \"\"\"Generate fallback credentials when Vault is unavailable\"\"\"\n        import secrets\n        import string\n        \n        username = f\"fallback_user_{secrets.randbelow(9999):04d}\"\n        password = ''.join(secrets.choice(string.ascii_letters + string.digits + \"!@#$%^&*\") for _ in range(16))\n        lease_id = f\"fallback-{secrets.token_hex(8)}\"\n        \n        logger.warning(f\"⚠️  Using fallback credentials (Vault unavailable): {username}\")\n        return username, password, lease_id, 10\n    \n    async def revoke_credential(self, lease_id: str) -> bool:\n        \"\"\"Revoke a credential lease in Vault\"\"\"\n        try:\n            headers = {\"X-Vault-Token\": self.vault_token}\n            url = f\"{self.vault_url}/v1/sys/leases/revoke\"\n            data = {\"lease_id\": lease_id}\n            \n            async with self.session.put(url, headers=headers, json=data) as response:\n                if response.status == 204:\n                    logger.info(f\"🗑️  Revoked credential lease: {lease_id}\")\n                    if lease_id in self.credential_leases:\n                        del self.credential_leases[lease_id]\n                    return True\n                    \n        except Exception as e:\n            logger.error(f\"Failed to revoke credential {lease_id}: {e}\")\n            \n        return False\n    \n    async def get_application_secrets(self) -> Dict:\n        \"\"\"Get application configuration secrets from Vault KV store\"\"\"\n        try:\n            headers = {\"X-Vault-Token\": self.vault_token}\n            url = f\"{self.vault_url}/v1/secret/data/app/config\"\n            \n            async with self.session.get(url, headers=headers) as response:\n                if response.status == 200:\n                    data = await response.json()\n                    secrets = data.get('data', {}).get('data', {})\n                    logger.info(f\"📋 Retrieved {len(secrets)} application secrets from Vault\")\n                    return secrets\n                    \n        except Exception as e:\n            logger.error(f\"Failed to get application secrets: {e}\")\n            \n        return {}\n    \n    async def test_mongodb_connection(self, username: str, password: str) -> bool:\n        \"\"\"Test MongoDB connection with dynamic credentials\"\"\"\n        try:\n            from motor.motor_asyncio import AsyncIOMotorClient\n            \n            # Build connection URL with dynamic credentials\n            mongo_base_url = os.environ.get('MONGO_URL', 'mongodb://localhost:27017')\n            # Replace static credentials with dynamic ones\n            if '@' in mongo_base_url:\n                # Extract the part after @\n                host_part = mongo_base_url.split('@')[1]\n                dynamic_url = f\"mongodb://{username}:{password}@{host_part}\"\n            else:\n                dynamic_url = f\"mongodb://{username}:{password}@localhost:27017/credentials_db\"\n            \n            # Test connection\n            client = AsyncIOMotorClient(dynamic_url, serverSelectionTimeoutMS=5000)\n            await client.admin.command('ping')\n            client.close()\n            \n            logger.info(f\"✅ MongoDB connection test successful with dynamic credentials: {username}\")\n            return True\n            \n        except Exception as e:\n            logger.error(f\"❌ MongoDB connection test failed for {username}: {e}\")\n            return False\n    \n    def get_credential_stats(self) -> Dict:\n        \"\"\"Get statistics about current credential leases\"\"\"\n        now = datetime.now(timezone.utc)\n        active_leases = 0\n        expired_leases = 0\n        \n        for lease_id, lease_info in self.credential_leases.items():\n            created_at = lease_info['created_at']\n            ttl = lease_info['ttl']\n            expires_at = created_at + timedelta(seconds=ttl)\n            \n            if now < expires_at:\n                active_leases += 1\n            else:\n                expired_leases += 1\n        \n        return {\n            'total_leases': len(self.credential_leases),\n            'active_leases': active_leases,\n            'expired_leases': expired_leases,\n            'vault_url': self.vault_url,\n            'last_credential_time': max([l['created_at'] for l in self.credential_leases.values()], default=None)\n        }

# Global Vault client instance\nvault_client = None

async def get_vault_client() -> VaultClient:\n    \"\"\"Get or create the global Vault client instance\"\"\"\n    global vault_client\n    if vault_client is None:\n        vault_client = VaultClient()\n        await vault_client.__aenter__()\n    return vault_client

async def cleanup_vault_client():\n    \"\"\"Cleanup the global Vault client\"\"\"\n    global vault_client\n    if vault_client:\n        await vault_client.__aexit__(None, None, None)\n        vault_client = None