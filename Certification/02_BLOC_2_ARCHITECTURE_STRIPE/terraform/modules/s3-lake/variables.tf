variable "project" {
  type        = string
  description = "Project name prefix"
}

variable "environment" {
  type        = string
  description = "Environment"
}

variable "transition_ia_days" {
  type        = number
  description = "Days after creation to transition objects to Standard-IA"
  default     = 30
}

variable "transition_glacier_days" {
  type        = number
  description = "Days after creation to transition objects to Glacier Deep Archive"
  default     = 90
}

variable "expiration_days" {
  type        = number
  description = "Days after creation to expire objects (null = never)"
  default     = null
}
