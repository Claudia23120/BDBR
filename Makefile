COMPOSE      = docker compose
COMPOSE_DEV  = $(COMPOSE) -f docker-compose.yml -f docker-compose.dev.yml

.PHONY: dev build start stop test

## Development mode with hot reload (mounted volumes, uvicorn --reload, nuxt dev)
dev:
	@test -f .env || cp .env.example .env
	$(COMPOSE_DEV) up --build

## Build production images
build:
	$(COMPOSE) build

## Start in production mode (detached)
start:
	$(COMPOSE) up -d

## Stop everything
stop:
	$(COMPOSE_DEV) down --remove-orphans

## Run backend and frontend tests inside containers
test:
	$(COMPOSE_DEV) run --rm backend pytest
	$(COMPOSE_DEV) run --rm frontend npm run test
