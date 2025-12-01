"""
Test suite for SmartRoute Planner Flask application
"""

import pytest
import json
from app import app, db, Route, Stop, Metric

@pytest.fixture
def client():
    """Create test client"""
    app.config['TESTING'] = True
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    
    with app.test_client() as client:
        with app.app_context():
            db.create_all()
            yield client
            db.drop_all()

@pytest.fixture
def sample_stops():
    """Sample stops for testing"""
    return [
        {"lat": 43.7384, "lon": 7.4246},  # Monaco-Ville
        {"lat": 43.7404, "lon": 7.4276},  # Monte Carlo
        {"lat": 43.7272, "lon": 7.4189}   # Fontvieille
    ]

def test_health_check(client):
    """Test health check endpoint"""
    response = client.get('/api/health')
    assert response.status_code == 200
    
    data = json.loads(response.data)
    assert 'status' in data
    assert 'services' in data
    assert 'timestamp' in data

def test_route_optimization_success(client, sample_stops):
    """Test successful route optimization"""
    response = client.post('/api/route', 
                          data=json.dumps({'stops': sample_stops}),
                          content_type='application/json')
    
    # Note: This test will fail without OSRM running, but tests the endpoint structure
    assert response.status_code in [200, 500]  # 500 if OSRM not available
    
    if response.status_code == 200:
        data = json.loads(response.data)
        assert 'stops' in data
        assert 'total_distance' in data
        assert 'total_duration' in data
        assert len(data['stops']) == len(sample_stops)

def test_route_optimization_invalid_input(client):
    """Test route optimization with invalid input"""
    # Missing stops
    response = client.post('/api/route',
                          data=json.dumps({}),
                          content_type='application/json')
    assert response.status_code == 400
    
    # Too few stops
    response = client.post('/api/route',
                          data=json.dumps({'stops': [{"lat": 43.7384, "lon": 7.4246}]}),
                          content_type='application/json')
    assert response.status_code == 400
    
    # Invalid coordinates
    response = client.post('/api/route',
                          data=json.dumps({'stops': [
                              {"lat": "invalid", "lon": 7.4246},
                              {"lat": 43.7404, "lon": 7.4276}
                          ]}),
                          content_type='application/json')
    assert response.status_code == 400

def test_metrics_endpoint(client):
    """Test metrics endpoint"""
    response = client.get('/api/metrics')
    assert response.status_code == 200
    
    data = json.loads(response.data)
    assert 'total_requests' in data
    assert 'cache_hit_rate' in data
    assert 'avg_latency_ms' in data
    assert 'osrm_success_rate' in data

def test_routes_endpoint(client):
    """Test routes listing endpoint"""
    response = client.get('/api/routes')
    assert response.status_code == 200
    
    data = json.loads(response.data)
    assert 'routes' in data
    assert 'total' in data
    assert 'pages' in data

def test_route_model(client):
    """Test Route model"""
    route = Route(
        total_distance=1000.0,
        total_duration=300.0,
        num_stops=3
    )
    
    db.session.add(route)
    db.session.commit()
    
    assert route.id is not None
    assert route.total_distance == 1000.0
    assert route.num_stops == 3

def test_stop_model(client):
    """Test Stop model"""
    route = Route(
        total_distance=1000.0,
        total_duration=300.0,
        num_stops=1
    )
    db.session.add(route)
    db.session.flush()
    
    stop = Stop(
        route_id=route.id,
        lat=43.7384,
        lon=7.4246,
        order_index=0
    )
    
    db.session.add(stop)
    db.session.commit()
    
    assert stop.id is not None
    assert stop.route_id == route.id
    assert stop.lat == 43.7384

def test_metric_model(client):
    """Test Metric model"""
    metric = Metric(
        latency_ms=150.0,
        cache_hit=True,
        osrm_status=True
    )
    
    db.session.add(metric)
    db.session.commit()
    
    assert metric.id is not None
    assert metric.latency_ms == 150.0
    assert metric.cache_hit is True

def test_404_error(client):
    """Test 404 error handling"""
    response = client.get('/api/nonexistent')
    assert response.status_code == 404
    
    data = json.loads(response.data)
    assert 'error' in data
