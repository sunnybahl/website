variable "vault_version" {
  description = "HashiCorp Vault version"
  type        = string
  default     = "1.15.2"
}

variable "mongodb_version" {
  description = "MongoDB version"
  type        = string
  default     = "7.0"
}

variable "vault_token" {
  description = "Vault root token for development"
  type        = string
  default     = "myroot"
  sensitive   = true
}

variable "mongodb_root_username" {
  description = "MongoDB root username"
  type        = string
  default     = "admin"
}

variable "mongodb_root_password" {
  description = "MongoDB root password"
  type        = string
  default     = "password123"
  sensitive   = true
}

variable "database_name" {
  description = "Application database name"
  type        = string
  default     = "credentials_db"
}

variable "rotation_interval" {
  description = "Credential rotation interval in seconds"
  type        = number
  default     = 10
}

variable "vault_ttl" {
  description = "Vault credential TTL in seconds"
  type        = number
  default     = 10
}

variable "environment" {
  description = "Environment name"
  type        = string
  default     = "development"
}
