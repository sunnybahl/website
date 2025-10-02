terraform {
  required_version = ">= 1.0"
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

# Configure Docker provider
provider "docker" {
  host = "unix:///var/run/docker.sock"
}

# Create custom network
resource "docker_network" "credentials_network" {
  name = "credentials-network"
}

# Create volumes
resource "docker_volume" "vault_data" {
  name = "credentials-vault-data"
}

resource "docker_volume" "mongodb_data" {
  name = "credentials-mongodb-data"
}

# Pull required images
resource "docker_image" "vault" {
  name = "vault:1.15.2"
  keep_locally = false
}

resource "docker_image" "mongodb" {
  name = "mongo:7.0"
  keep_locally = false
}

resource "docker_image" "node" {
  name = "node:18-alpine"
  keep_locally = false
}

resource "docker_image" "python" {
  name = "python:3.11-slim"
  keep_locally = false
}

# HashiCorp Vault container
resource "docker_container" "vault" {
  name  = "credentials-vault"
  image = docker_image.vault.image_id

  ports {
    internal = 8200
    external = 8200
  }

  env = [
    "VAULT_DEV_ROOT_TOKEN_ID=myroot",
    "VAULT_DEV_LISTEN_ADDRESS=0.0.0.0:8200",
    "VAULT_API_ADDR=http://127.0.0.1:8200",
    "VAULT_ADDRESS=http://127.0.0.1:8200"
  ]

  capabilities {
    add = ["IPC_LOCK"]
  }

  volumes {
    volume_name    = docker_volume.vault_data.name
    container_path = "/vault/data"
  }

  command = ["vault", "server", "-dev", "-dev-root-token-id=myroot"]

  networks_advanced {
    name = docker_network.credentials_network.name
  }

  healthcheck {
    test     = ["CMD", "vault", "status"]
    interval = "30s"
    timeout  = "10s"
    retries  = 3
  }

  restart = "unless-stopped"
}

# MongoDB container
resource "docker_container" "mongodb" {
  name  = "credentials-mongodb"
  image = docker_image.mongodb.image_id

  ports {
    internal = 27017
    external = 27017
  }

  env = [
    "MONGO_INITDB_ROOT_USERNAME=admin",
    "MONGO_INITDB_ROOT_PASSWORD=password123",
    "MONGO_INITDB_DATABASE=credentials_db"
  ]

  volumes {
    volume_name    = docker_volume.mongodb_data.name
    container_path = "/data/db"
  }

  networks_advanced {
    name = docker_network.credentials_network.name
  }

  healthcheck {
    test     = ["CMD", "mongosh", "--eval", "db.adminCommand('ping')"]
    interval = "30s"
    timeout  = "10s"
    retries  = 3
  }

  restart = "unless-stopped"
}

# Output important information
output "vault_url" {
  value = "http://localhost:8200"
  description = "Vault UI URL"
}

output "vault_token" {
  value = "myroot"
  description = "Vault root token"
  sensitive = true
}

output "mongodb_url" {
  value = "mongodb://admin:password123@localhost:27017/credentials_db"
  description = "MongoDB connection URL"
  sensitive = true
}

output "application_urls" {
  value = {
    frontend = "http://localhost:3000"
    backend  = "http://localhost:8001"
    vault    = "http://localhost:8200"
    mongodb  = "mongodb://localhost:27017"
  }
  description = "All application URLs"
}
