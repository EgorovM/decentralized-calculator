.PHONY: help build up down logs test clean

help: ## Show this help
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "\033[36m%-20s\033[0m %s\n", $$1, $$2}'

build: ## Build all Docker images
	docker-compose build

up: ## Start all services
	docker-compose up -d

down: ## Stop all services
	docker-compose down

restart: down up ## Restart all services

logs: ## Show logs from all services
	docker-compose logs -f

logs-orchestrator: ## Show orchestrator logs
	docker-compose logs -f orchestrator

logs-nodes: ## Show all nodes logs
	docker-compose logs -f node1 node2 node3

status: ## Show services status
	docker-compose ps

test: ## Run tests
	python client.py test

interactive: ## Run interactive client
	python client.py interactive

nodes: ## Show nodes status
	python client.py nodes

clean: ## Remove all containers and volumes
	docker-compose down -v

scale: ## Scale nodes (usage: make scale NODES=5)
	docker-compose up -d --scale node1=$(NODES)

install-client: ## Install client dependencies
	pip install aiohttp

