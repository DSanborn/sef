terraform {
  required_version = ">= 1.6, < 2.0"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.36.0"
    }
  }
}

variable "kubeconfig" { type = string }
variable "context" { type = string }
variable "namespace" { type = string }
variable "image" {
  type = string
  validation {
    condition     = can(regex("@sha256:[a-f0-9]{64}$", var.image))
    error_message = "Supply an immutable SEF worker image."
  }
}
provider "kubernetes" {
  config_path    = var.kubeconfig
  config_context = var.context
}

resource "kubernetes_job_v1" "qualification" {
  metadata {
    name_prefix = "sef-verify-"
    namespace   = var.namespace
  }
  spec {
    backoff_limit           = 0
    active_deadline_seconds = 600
    template {
      metadata { labels = { app = "sef-qualification" } }
      spec {
        restart_policy                  = "Never"
        automount_service_account_token = false
        container {
          name    = "verify"
          image   = var.image
          command = ["python3", "-B", "-m", "unittest", "discover", "-s", "tests", "-v"]
          resources {
            limits   = { cpu = "2", memory = "768Mi" }
            requests = { cpu = "250m", memory = "128Mi" }
          }
          security_context {
            allow_privilege_escalation = false
            read_only_root_filesystem  = true
            run_as_non_root            = true
            capabilities { drop = ["ALL"] }
          }
          volume_mount {
            name       = "scratch"
            mount_path = "/tmp"
          }
        }
        volume {
          name = "scratch"
          empty_dir { size_limit = "128Mi" }
        }
      }
    }
  }
  wait_for_completion = true
}
