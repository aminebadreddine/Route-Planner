"""
Database models for SmartRoute Planner
"""

from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from app import db

class Route(db.Model):
    """Route model for storing optimized routes"""
    __tablename__ = 'routes'
    
    id = db.Column(db.Integer, primary_key=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    total_distance = db.Column(db.Float, nullable=False)  # in meters
    total_duration = db.Column(db.Float, nullable=False)  # in seconds
    num_stops = db.Column(db.Integer, nullable=False)
    
    # Relationship to stops
    stops = db.relationship('Stop', backref='route', lazy=True, cascade='all, delete-orphan')
    
    def to_dict(self):
        return {
            'id': self.id,
            'created_at': self.created_at.isoformat(),
            'total_distance': self.total_distance,
            'total_duration': self.total_duration,
            'num_stops': self.num_stops
        }

class Stop(db.Model):
    """Stop model for storing individual stops in routes"""
    __tablename__ = 'stops'
    
    id = db.Column(db.Integer, primary_key=True)
    route_id = db.Column(db.Integer, db.ForeignKey('routes.id'), nullable=False)
    lat = db.Column(db.Float, nullable=False)
    lon = db.Column(db.Float, nullable=False)
    order_index = db.Column(db.Integer, nullable=False)
    eta = db.Column(db.DateTime)  # Estimated time of arrival
    distance_from_previous = db.Column(db.Float, default=0)  # in meters
    
    def to_dict(self):
        return {
            'id': self.id,
            'route_id': self.route_id,
            'lat': self.lat,
            'lon': self.lon,
            'order_index': self.order_index,
            'eta': self.eta.isoformat() if self.eta else None,
            'distance_from_previous': self.distance_from_previous
        }

class Metric(db.Model):
    """Metrics model for storing performance data"""
    __tablename__ = 'metrics'
    
    id = db.Column(db.Integer, primary_key=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    latency_ms = db.Column(db.Float)  # Request latency in milliseconds
    cache_hit = db.Column(db.Boolean, default=False)  # Whether cache was hit
    osrm_status = db.Column(db.Boolean, default=True)  # Whether OSRM request succeeded
    
    def to_dict(self):
        return {
            'id': self.id,
            'timestamp': self.timestamp.isoformat(),
            'latency_ms': self.latency_ms,
            'cache_hit': self.cache_hit,
            'osrm_status': self.osrm_status
        }
