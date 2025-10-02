output "infrastructure_summary" {
  value = {
    status = "Infrastructure deployed successfully"
    services = {
      vault = {
        url = "http://localhost:8200"
        ui  = "http://localhost:8200/ui"
        token = var.vault_token
        status = "HashiCorp Vault for dynamic secrets"
      }
      mongodb = {
        url = "mongodb://localhost:27017"
        database = var.database_name
        username = var.mongodb_root_username
        status = "MongoDB for credential storage"
      }
      application = {
        frontend = "http://localhost:3000"
        backend = "http://localhost:8001"
        status = "Dynamic Credentials Manager UI"
      }
    }
    configuration = {
      rotation_interval = "${var.rotation_interval} seconds"
      vault_ttl = "${var.vault_ttl} seconds"
      environment = var.environment
    }
  }
  description = "Complete infrastructure deployment summary"
}

output "quick_start_commands" {
  value = {
    vault_status = "curl -s http://localhost:8200/v1/sys/health | jq"
    get_dynamic_creds = "curl -s -H 'X-Vault-Token: ${var.vault_token}' http://localhost:8200/v1/database/creds/mongodb-role | jq"
    mongodb_connection_test = "mongosh mongodb://${var.mongodb_root_username}:${var.mongodb_root_password}@localhost:27017/${var.database_name}"
    application_health = "curl -s http://localhost:8001/api/ | jq"
    vault_ui_login = "Open http://localhost:8200/ui and use token: ${var.vault_token}"
  }
  description = "Quick commands to test the infrastructure"
  sensitive = true
}

output "monitoring_commands" {
  value = {
    docker_status = "docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}'"
    vault_logs = "docker logs credentials-vault -f"
    mongodb_logs = "docker logs credentials-mongodb -f"
    backend_logs = "docker logs credentials-backend -f"
    vault_secrets = "docker exec credentials-vault vault kv list secret/"
    live_rotation = "watch -n 2 'curl -s -H \"X-Vault-Token: ${var.vault_token}\" http://localhost:8200/v1/database/creds/mongodb-role | jq .data'"
  }
  description = "Commands for monitoring the infrastructure"
  sensitive = true
}
