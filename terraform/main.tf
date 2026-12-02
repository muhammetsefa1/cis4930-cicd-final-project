terraform {
  required_version = ">= 1.14.0, < 2.0.0"
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.6.2"
    }
  }
}

provider "docker" {}

variable "image_name" {
  type    = string
  default = "cis4930-pipeline:local"
}

variable "host_port" {
  type    = number
  default = 8080
  validation {
    condition     = var.host_port >= 1024 && var.host_port <= 65535 && floor(var.host_port) == var.host_port
    error_message = "host_port must be an integer from 1024 to 65535."
  }
}

resource "docker_image" "application" {
  name         = var.image_name
  keep_locally = true
}

resource "docker_network" "application" {
  name = "cis4930-pipeline-network"
}

resource "docker_volume" "data" {
  name = "cis4930-pipeline-data"
}

resource "docker_container" "backend" {
  name    = "cis4930-pipeline-backend"
  image   = docker_image.application.image_id
  restart = "unless-stopped"
  env     = ["APP_ROLE=backend", "DATA_FILE=/data/counter.json"]
  networks_advanced {
    name    = docker_network.application.name
    aliases = ["backend"]
  }
  volumes {
    volume_name    = docker_volume.data.name
    container_path = "/data"
  }
  wait         = true
  wait_timeout = 120
}

resource "docker_container" "frontend" {
  name    = "cis4930-pipeline-frontend"
  image   = docker_image.application.image_id
  restart = "unless-stopped"
  env     = ["APP_ROLE=frontend", "BACKEND_URL=http://backend:8000"]
  networks_advanced {
    name = docker_network.application.name
  }
  ports {
    internal = 8000
    external = var.host_port
    ip       = "127.0.0.1"
  }
  depends_on   = [docker_container.backend]
  wait         = true
  wait_timeout = 120
}

output "application_url" {
  value = "http://127.0.0.1:${var.host_port}"
}

output "frontend_container" {
  value = docker_container.frontend.name
}

output "backend_container" {
  value = docker_container.backend.name
}

output "network" {
  value = docker_network.application.name
}

output "data_volume" {
  value = docker_volume.data.name
}
