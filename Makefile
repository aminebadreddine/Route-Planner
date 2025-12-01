.PHONY: build up down test clean logs shell-backend shell-frontend shell-db

# Build all services
build:
	docker-compose build

# Start all services
up:
	docker-compose up -d

# Stop all services
down:
	docker-compose down

# Run tests
test:
	docker-compose exec backend python -m pytest tests/ -v
	docker-compose exec frontend npm test

# Clean up containers and volumes
clean:
	docker-compose down -v --remove-orphans
	docker system prune -f

# View logs
logs:
	docker-compose logs -f

# Shell access
shell-backend:
	docker-compose exec backend /bin/bash

shell-frontend:
	docker-compose exec frontend /bin/bash

shell-db:
	docker-compose exec db psql -U postgres -d smartroute

# Development helpers
dev-setup:
	cp env.example .env
	mkdir -p data
	@echo "Downloading Monaco OSRM data..."
	wget -O data/monaco-latest.osm.pbf https://download.geofabrik.de/europe/monaco-latest.osm.pbf
	@echo "Preparing OSRM data..."
	docker run --rm -v $(PWD)/data:/data osrm/osrm-backend osrm-extract -p /opt/car.lua /data/monaco-latest.osm.pbf
	docker run --rm -v $(PWD)/data:/data osrm/osrm-backend osrm-contract /data/monaco-latest.osrm

# Production deployment
deploy:
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
