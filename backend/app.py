"""
SmartRoute Planner Flask Application
Main application entry point with route optimization API
"""

import os
import logging
from datetime import datetime
from flask import Flask, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_cors import CORS
from dotenv import load_dotenv
from gevent import monkey

# Monkey patch for gevent compatibility
monkey.patch_all()

# Load environment variables
load_dotenv()

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'postgresql://postgres:postgres@localhost:5432/smartroute')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db = SQLAlchemy(app)
migrate = Migrate(app, db)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Import modules after app initialization
from models import Route, Stop, Metric
from cache import CacheManager
from routes.route_optimizer import RouteOptimizer

# Initialize services
cache_manager = CacheManager()
route_optimizer = RouteOptimizer()

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    try:
        # Check database connection
        from sqlalchemy import text
        db.session.execute(text('SELECT 1'))
        db_status = 'healthy'
    except Exception as e:
        logger.error(f"Database health check failed: {e}")
        db_status = 'unhealthy'
    
    try:
        # Check Redis connection
        cache_manager.redis_client.ping()
        redis_status = 'healthy'
    except Exception as e:
        logger.error(f"Redis health check failed: {e}")
        redis_status = 'unhealthy'
    
    try:
        # Check OSRM connection
        osrm_status = 'healthy' if route_optimizer.check_osrm_health() else 'unavailable'
    except Exception as e:
        logger.warning(f"OSRM service unavailable: {e}")
        osrm_status = 'unavailable'
    
    return jsonify({
        'status': 'healthy' if all(status == 'healthy' for status in [db_status, redis_status, osrm_status]) else 'degraded',
        'services': {
            'database': db_status,
            'redis': redis_status,
            'osrm': osrm_status
        },
        'timestamp': datetime.utcnow().isoformat()
    })

@app.route('/api/route', methods=['POST'])
def optimize_route():
    """
    Optimize route for multiple stops
    Expected JSON: {"stops": [{"lat": float, "lon": float}, ...]}
    """
    start_time = datetime.utcnow()
    
    try:
        data = request.get_json()
        if not data or 'stops' not in data:
            return jsonify({'error': 'Invalid request. Expected JSON with "stops" array.'}), 400
        
        stops = data['stops']
        if len(stops) < 2:
            return jsonify({'error': 'At least 2 stops required for route optimization.'}), 400
        
        # Validate stop coordinates
        for i, stop in enumerate(stops):
            if 'lat' not in stop or 'lon' not in stop:
                return jsonify({'error': f'Stop {i} missing lat/lon coordinates.'}), 400
            try:
                float(stop['lat'])
                float(stop['lon'])
            except (ValueError, TypeError):
                return jsonify({'error': f'Stop {i} has invalid coordinates.'}), 400
        
        # Generate cache key for this route
        cache_key = cache_manager.generate_route_key(stops)
        
        # Try to get from cache first
        cached_result = cache_manager.get_route(cache_key)
        if cached_result:
            logger.info(f"Cache hit for route with {len(stops)} stops")
            latency = (datetime.utcnow() - start_time).total_seconds() * 1000
            # Save metric to database
            metric = Metric(latency_ms=latency, cache_hit=True, osrm_status=True)
            db.session.add(metric)
            db.session.commit()
            cache_manager.record_metric(start_time, True, True, latency)
            return jsonify(cached_result)
        
        # Optimize route using OSRM
        optimized_route = route_optimizer.optimize_route(stops)
        
        # Save to database
        route = Route(
            total_distance=optimized_route['total_distance'],
            total_duration=optimized_route['total_duration'],
            num_stops=len(stops)
        )
        db.session.add(route)
        db.session.flush()  # Get the route ID
        
        # Save stops with optimized order
        for i, stop_data in enumerate(optimized_route['stops']):
            stop = Stop(
                route_id=route.id,
                lat=stop_data['lat'],
                lon=stop_data['lon'],
                order_index=i,
                eta=stop_data.get('eta'),
                distance_from_previous=stop_data.get('distance_from_previous', 0)
            )
            db.session.add(stop)
        
        db.session.commit()
        
        # Cache the result
        cache_manager.cache_route(cache_key, optimized_route)
        
        # Record metrics
        latency = (datetime.utcnow() - start_time).total_seconds() * 1000
        # Save metric to database
        metric = Metric(latency_ms=latency, cache_hit=False, osrm_status=True)
        db.session.add(metric)
        db.session.commit()
        cache_manager.record_metric(start_time, False, True, latency)
        
        logger.info(f"Route optimized for {len(stops)} stops in {latency:.2f}ms")
        
        return jsonify(optimized_route)
        
    except Exception as e:
        logger.error(f"Route optimization failed: {e}")
        db.session.rollback()
        # Save error metric to database
        try:
            latency = (datetime.utcnow() - start_time).total_seconds() * 1000
            metric = Metric(latency_ms=latency, cache_hit=False, osrm_status=False)
            db.session.add(metric)
            db.session.commit()
        except Exception as metric_error:
            logger.error(f"Failed to record error metric: {metric_error}")
        cache_manager.record_metric(start_time, False, False)
        
        # Return specific error message for coverage area issues, otherwise generic error
        error_msg = str(e)
        if 'outside' in error_msg.lower() or 'coverage' in error_msg.lower() or 'monaco' in error_msg.lower():
            return jsonify({'error': error_msg}), 400
        return jsonify({'error': f'Route optimization failed: {error_msg}'}), 500

@app.route('/api/metrics', methods=['GET'])
def get_metrics():
    """Get application metrics"""
    try:
        # Get recent metrics from database
        recent_metrics = Metric.query.order_by(Metric.timestamp.desc()).limit(100).all()
        
        # Calculate statistics
        if recent_metrics:
            latencies = [m.latency_ms for m in recent_metrics if m.latency_ms is not None]
            cache_hits = sum(1 for m in recent_metrics if m.cache_hit)
            
            stats = {
                'total_requests': len(recent_metrics),
                'cache_hit_rate': cache_hits / len(recent_metrics) if recent_metrics else 0,
                'avg_latency_ms': sum(latencies) / len(latencies) if latencies else 0,
                'p95_latency_ms': sorted(latencies)[int(len(latencies) * 0.95)] if latencies else 0,
                'osrm_success_rate': sum(1 for m in recent_metrics if m.osrm_status) / len(recent_metrics) if recent_metrics else 0
            }
        else:
            stats = {
                'total_requests': 0,
                'cache_hit_rate': 0,
                'avg_latency_ms': 0,
                'p95_latency_ms': 0,
                'osrm_success_rate': 0
            }
        
        return jsonify(stats)
        
    except Exception as e:
        logger.error(f"Failed to get metrics: {e}")
        return jsonify({'error': 'Failed to retrieve metrics.'}), 500

@app.route('/api/routes', methods=['GET'])
def get_routes():
    """Get recent routes"""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        routes = Route.query.order_by(Route.created_at.desc()).paginate(
            page=page, per_page=per_page, error_out=False
        )
        
        result = {
            'routes': [{
                'id': route.id,
                'created_at': route.created_at.isoformat(),
                'total_distance': route.total_distance,
                'total_duration': route.total_duration,
                'num_stops': route.num_stops
            } for route in routes.items],
            'total': routes.total,
            'pages': routes.pages,
            'current_page': page
        }
        
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Failed to get routes: {e}")
        return jsonify({'error': 'Failed to retrieve routes.'}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    # Create tables if they don't exist
    with app.app_context():
        db.create_all()
    
    app.run(host='0.0.0.0', port=8000, debug=True)
