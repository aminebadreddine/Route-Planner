# SmartRoute Planner

A full-stack route optimization platform that provides multi-stop route optimization with ETA accuracy improvements using OSRM (Open Source Routing Machine) and Redis caching.

## Features

### Backend (Flask)
- **REST API** with route optimization endpoint
- **OSRM Integration** for accurate route computation
- **Redis Caching** for improved performance
- **PostgreSQL Database** for data persistence
- **Health Monitoring** and metrics collection
- **Performance Target**: < 250ms median latency at ~2000 req/min

### Frontend (React)
- **Route Planner Interface** with coordinate input
- **Interactive Map Visualization** using Leaflet
- **Export Functionality** (CSV and GeoJSON)
- **Real-time Metrics Dashboard**
- **Responsive Design** with TailwindCSS
- **Modern UI/UX** with React Query for data fetching

### Infrastructure
- **Docker Compose** for easy deployment
- **PostgreSQL** for data storage
- **Redis** for caching
- **OSRM** for route optimization engine
- **Automated Testing** and load testing

## Prerequisites

- Docker and Docker Compose
- Make (optional, for convenience commands)
- 4GB+ RAM recommended
- Internet connection for downloading OSRM data

## Quick Start

### 1. Clone and Setup
```bash
git clone <repository-url>
cd SmartRoute-Planner
```

### 2. Environment Configuration (Optional)
```bash
# For local development without Docker, copy environment template
cp env.example .env

# Note: When using Docker, environment variables are set in docker-compose.yml
```

### 3. Download OSRM Data and Build
```bash
# Download Monaco OSRM data and prepare (this may take a few minutes)
make dev-setup

# Build all services
make build
```

### 4. Start Services
```bash
# Start all services
make up

# Or use docker-compose directly
docker-compose up -d
```

### 5. Access the Application
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **Health Check**: http://localhost:8000/api/health

## Project Structure

```
smartroute-planner/
├── backend/
│   ├── app.py                 # Flask application entry point
│   ├── models.py              # Database models
│   ├── cache.py               # Redis cache manager
│   ├── routes/
│   │   ├── route_optimizer.py # OSRM integration
│   │   └── __init__.py
│   ├── tests/
│   │   ├── test_app.py        # Unit tests
│   │   └── __init__.py
│   ├── load_test.py           # Load testing script
│   ├── requirements.txt       # Python dependencies
│   ├── env.example            # Backend environment template
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/        # React components
│   │   ├── pages/            # Page components
│   │   ├── services/         # API services
│   │   ├── App.jsx           # Main app component
│   │   ├── main.jsx          # Entry point
│   │   └── index.css         # Global styles
│   ├── package.json          # Node dependencies
│   ├── vite.config.js        # Vite configuration
│   ├── tailwind.config.js    # TailwindCSS configuration
│   └── Dockerfile
├── docker-compose.yml        # Service orchestration
├── Makefile                  # Convenience commands
├── env.example              # Environment template
├── LICENSE                  # MIT License
└── README.md                # This file
```

## API Documentation

### Endpoints

#### `POST /api/route`
Optimize route for multiple stops.

**Request Body:**
```json
{
  "stops": [
    {"lat": 43.7384, "lon": 7.4246},
    {"lat": 43.7404, "lon": 7.4276},
    {"lat": 43.7272, "lon": 7.4189}
  ]
}
```

**Response:**
```json
{
  "stops": [
    {
      "lat": 43.7384,
      "lon": 7.4246,
      "eta": "2024-01-01T10:00:00Z",
      "distance_from_previous": 0
    }
  ],
  "total_distance": 2500.5,
  "total_duration": 420.3,
  "optimization_method": "2-opt",
  "num_stops": 3
}
```

#### `GET /api/health`
Check system health status.

**Response:**
```json
{
  "status": "healthy",
  "services": {
    "database": "healthy",
    "redis": "healthy",
    "osrm": "healthy"
  },
  "timestamp": "2024-01-01T10:00:00Z"
}
```

#### `GET /api/metrics`
Get application performance metrics.

**Response:**
```json
{
  "total_requests": 1250,
  "cache_hit_rate": 0.75,
  "avg_latency_ms": 180.5,
  "p95_latency_ms": 320.0,
  "osrm_success_rate": 0.98
}
```

#### `GET /api/routes`
Get recent routes with pagination.

**Query Parameters:**
- `page`: Page number (default: 1)
- `per_page`: Items per page (default: 20)

## Testing

### Unit Tests
```bash
# Run backend tests
make test

# Or directly
docker-compose exec backend python -m pytest tests/ -v
```

### Load Testing
```bash
# Run load test (2000 requests/minute simulation)
docker-compose exec backend python load_test.py --duration 2 --rps 33

# Custom load test
docker-compose exec backend python load_test.py --duration 5 --rps 50
```

## Monitoring

### Metrics Dashboard
Access the built-in metrics dashboard at http://localhost:5173/metrics to view:
- Request volume and success rates
- Cache hit rates
- Response time percentiles
- OSRM service health
- Recent route activity

### Health Checks
All services include health checks:
- **Backend**: `/api/health` endpoint
- **Database**: Connection status
- **Redis**: Ping response
- **OSRM**: Route computation test

## Docker Commands

### Using Makefile (Recommended)
```bash
make build          # Build all services
make up             # Start all services
make down           # Stop all services
make logs           # View logs
make test           # Run tests
make clean          # Clean up containers and volumes
make shell-backend  # Access backend container
make shell-frontend # Access frontend container
make shell-db       # Access database
```

### Using Docker Compose Directly
```bash
docker-compose up -d                    # Start services
docker-compose down                     # Stop services
docker-compose logs -f                  # Follow logs
docker-compose exec backend /bin/bash   # Access backend
docker-compose exec frontend /bin/bash  # Access frontend
docker-compose exec db psql -U postgres -d smartroute  # Access database
```

## Configuration

### Environment Variables

#### Backend (for local development without Docker)
```bash
DATABASE_URL=postgresql://postgres:postgres@localhost:5432/smartroute
REDIS_URL=redis://localhost:6379/0
OSRM_URL=http://localhost:5000
```

#### Frontend (for local development without Docker)
```bash
VITE_API_URL=http://localhost:8000
```

**Note**: When using Docker Compose (recommended), environment variables are automatically set in `docker-compose.yml`. A `.env` file is optional.

### OSRM Configuration
The application uses Monaco OSRM data by default. To use different regions:

1. Download OSM data for your region
2. Update `docker-compose.yml` OSRM volume mapping
3. Modify the `make dev-setup` target in `Makefile`

## Production Deployment

### Docker Compose Production
```bash
# Create production override
cat > docker-compose.prod.yml << EOF
version: '3.8'
services:
  backend:
    environment:
      - FLASK_ENV=production
    restart: unless-stopped
  
  frontend:
    restart: unless-stopped
    
  db:
    restart: unless-stopped
    
  redis:
    restart: unless-stopped
EOF

# Deploy
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

### Scaling
For production scaling, consider:
- Multiple backend replicas with load balancer
- Redis cluster for high availability
- PostgreSQL read replicas
- CDN for frontend assets

## Troubleshooting

### Common Issues

#### OSRM Service Not Starting
```bash
# Check OSRM logs
docker-compose logs osrm

# Ensure data directory exists
mkdir -p data
make dev-setup
```

#### Database Connection Issues
```bash
# Check database status
docker-compose exec db pg_isready -U postgres

# Reset database
docker-compose down -v
docker-compose up -d db
```

#### Frontend Build Issues
```bash
# Rebuild frontend
docker-compose build frontend --no-cache
docker-compose up -d frontend
```

#### High Memory Usage
- Reduce OSRM data size (use smaller region)
- Limit Redis memory usage
- Scale down concurrent workers

### Logs
```bash
# View all logs
make logs

# View specific service logs
docker-compose logs -f backend
docker-compose logs -f frontend
docker-compose logs -f osrm
```

## Performance Optimization

### Backend Optimizations
- Redis caching for frequent routes
- Database connection pooling
- Async request handling with gevent

### Frontend Optimizations
- React Query for efficient data fetching
- Component memoization
- Lazy loading of map components
- Optimized bundle size with Vite

### Infrastructure Optimizations
- OSRM MLD algorithm for fast routing
- Redis persistence for cache durability
- PostgreSQL indexing for query performance
- Docker layer caching for faster builds

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Acknowledgments

- [OSRM](https://project-osrm.org/) for the routing engine
- [OpenStreetMap](https://www.openstreetmap.org/) for map data
- [React](https://reactjs.org/) and [Vite](https://vitejs.dev/) for the frontend
- [Flask](https://flask.palletsprojects.com/) for the backend
- [Docker](https://www.docker.com/) for containerization
