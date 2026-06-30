variable "project_id" {
  description = "Google Cloud project ID"
  type        = string
  default     = "project-5bb9f6e9-bc3c-41b7-9aa"
}

variable "region" {
  description = "GCP region"
  type        = string
  default     = "asia-southeast1"
}

variable "zone" {
  description = "GCP zone for GPU VM"
  type        = string
  default     = "asia-southeast1-b"
}

variable "bucket_name" {
  description = "GCS bucket for raw data"
  type        = string
  default     = "supplypulse-raw-data"
}

variable "bq_dataset" {
  description = "BigQuery dataset"
  type        = string
  default     = "supplypulse"
}

variable "gemini_api_key" {
  description = "Gemini API Key"
  type        = string
  sensitive   = true
  default     = ""
}
