"""
Route optimization engine using OSRM (Open Source Routing Machine)
Handles route calculation, optimization, and ETA computation
"""

import requests
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Tuple
import os
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)

class RouteOptimizer:
    """Handles route optimization using OSRM"""
    
    def __init__(self):
        """Initialize OSRM connection"""
        self.osrm_url = os.getenv('OSRM_URL', 'http://localhost:5000')
        self.timeout = 30  # seconds
        
    def check_osrm_health(self) -> bool:
        """
        Check if OSRM service is healthy
        """
        try:
            # Simple health check using a test route
            test_url = f"{self.osrm_url}/route/v1/driving/7.017,43.738;7.018,43.739?overview=false"
            response = requests.get(test_url, timeout=5)
            return response.status_code == 200
        except Exception as e:
            logger.warning(f"OSRM service not available: {e}")
            return False
    
    def get_route_distance_duration(self, coordinates: List[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Get distance and duration for a route with given coordinates
        Returns (distance_meters, duration_seconds)
        """
        try:
            # Format coordinates for OSRM API
            coord_str = ';'.join([f"{lon},{lat}" for lat, lon in coordinates])
            url = f"{self.osrm_url}/route/v1/driving/{coord_str}"
            
            params = {
                'overview': 'full',  # Get full route geometry
                'steps': 'false',
                'geometries': 'geojson'
            }
            
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            if data.get('code') != 'Ok' or not data.get('routes'):
                raise Exception(f"OSRM returned error: {data.get('message', 'Unknown error')}")
            
            route = data['routes'][0]
            distance = route['distance']  # meters
            duration = route['duration']  # seconds
            
            # Check if coordinates were snapped (coordinates outside coverage area)
            # If waypoints exist and are far from input coordinates, it means snapping occurred
            waypoints = data.get('waypoints', [])
            if waypoints and len(waypoints) == len(coordinates):
                max_snap_distance = 1000  # meters - if snapped more than 1km, likely out of coverage
                for i, waypoint in enumerate(waypoints):
                    if 'location' in waypoint:
                        snapped_lon, snapped_lat = waypoint['location']
                        input_lat, input_lon = coordinates[i]
                        # Calculate haversine distance between input and snapped location
                        snap_dist_km = self._haversine_distance((input_lat, input_lon), (snapped_lat, snapped_lon))
                        if snap_dist_km * 1000 > max_snap_distance:  # Convert km to meters
                            raise Exception(
                                f"Coordinates outside OSRM coverage area. "
                                f"Input ({input_lat}, {input_lon}) was snapped to Monaco area. "
                                f"Please use coordinates within Monaco (approximately 43.72-43.76°N, 7.40-7.44°E)."
                            )
            
            # Check for invalid route (distance/duration of 0 when coordinates are valid)
            if distance == 0 and duration == 0 and len(coordinates) >= 2:
                # Check if coordinates are actually different
                if len(coordinates) == 2:
                    coord1, coord2 = coordinates
                    if abs(coord1[0] - coord2[0]) > 0.001 or abs(coord1[1] - coord2[1]) > 0.001:
                        raise Exception(
                            "OSRM could not find a route between the given coordinates. "
                            "They may be outside the coverage area (Monaco region). "
                            "Please ensure coordinates are within Monaco (approximately 43.72-43.76°N, 7.40-7.44°E)."
                        )
            
            return distance, duration
            
        except Exception as e:
            error_msg = str(e)
            # If it's an out-of-coverage error, re-raise it (don't fall back)
            if 'outside' in error_msg.lower() or 'coverage' in error_msg.lower() or 'monaco' in error_msg.lower():
                logger.error(f"Coordinates outside coverage area: {e}")
                raise
            logger.warning(f"OSRM not available, using fallback calculation: {e}")
            # Fallback: calculate approximate distance using haversine formula
            return self._calculate_fallback_route(coordinates)
    
    def get_route_geometry(self, coordinates: List[Tuple[float, float]]) -> List[List[float]]:
        """
        Get the full route geometry (coordinates along the road path)
        Returns list of [lat, lon] coordinates
        """
        try:
            # Format coordinates for OSRM API
            coord_str = ';'.join([f"{lon},{lat}" for lat, lon in coordinates])
            url = f"{self.osrm_url}/route/v1/driving/{coord_str}"
            
            params = {
                'overview': 'full',
                'geometries': 'geojson'
            }
            
            response = requests.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            if data.get('code') != 'Ok' or not data.get('routes'):
                # Check if it's an out-of-coverage error
                error_msg = data.get('message', '')
                if 'NoRoute' in error_msg or 'Cannot find route' in error_msg:
                    raise Exception(
                        "OSRM could not find a route between the given coordinates. "
                        "They may be outside the coverage area (Monaco region)."
                    )
                # Fallback to straight line for other errors
                return [[lat, lon] for lat, lon in coordinates]
            
            # Extract geometry coordinates from GeoJSON
            route = data['routes'][0]
            geometry = route.get('geometry', {}).get('coordinates', [])
            
            # If geometry is empty or route has 0 distance, coordinates may be out of coverage
            if not geometry or (route.get('distance', 0) == 0 and len(coordinates) >= 2):
                # Check waypoints to see if snapping occurred
                waypoints = data.get('waypoints', [])
                if waypoints and len(waypoints) == len(coordinates):
                    for i, waypoint in enumerate(waypoints):
                        if 'location' in waypoint:
                            snapped_lon, snapped_lat = waypoint['location']
                            input_lat, input_lon = coordinates[i]
                            snap_dist_km = self._haversine_distance((input_lat, input_lon), (snapped_lat, snapped_lon))
                            if snap_dist_km * 1000 > 1000:  # More than 1km snap
                                raise Exception(
                                    f"Coordinates outside OSRM coverage area. "
                                    f"Please use coordinates within Monaco (approximately 43.72-43.76°N, 7.40-7.44°E)."
                                )
            
            # OSRM returns [lon, lat], but we need [lat, lon] for the frontend
            return [[coord[1], coord[0]] for coord in geometry] if geometry else [[lat, lon] for lat, lon in coordinates]
            
        except Exception as e:
            error_msg = str(e)
            # If it's an out-of-coverage error, re-raise it (don't fall back)
            if 'outside' in error_msg.lower() or 'coverage' in error_msg.lower() or 'monaco' in error_msg.lower():
                logger.error(f"Coordinates outside coverage area: {e}")
                raise
            logger.warning(f"Failed to get route geometry: {e}")
            # Fallback to straight line between waypoints
            return [[lat, lon] for lat, lon in coordinates]
    
    def optimize_route_order(self, stops: List[Dict[str, float]]) -> List[Dict[str, Any]]:
        """
        Optimize the order of stops to minimize total travel time
        Uses 2-opt improvement algorithm starting from nearest neighbor solution
        """
        if len(stops) <= 2:
            # For 1-2 stops, no optimization needed
            return [{'lat': stop['lat'], 'lon': stop['lon'], 'original_index': i} 
                   for i, stop in enumerate(stops)]
        
        # Convert to coordinate tuples for easier manipulation
        coordinates = [(stop['lat'], stop['lon']) for stop in stops]
        
        # Use 2-opt improvement algorithm for all route sizes
        # Start with nearest neighbor as initial solution
        initial_coords = self._get_nearest_neighbor_coordinates(coordinates)
        
        # Apply 2-opt improvements
        improved_coords = self._two_opt_improvement(initial_coords)
        
        # Map back to original stop data
        result = []
        for i, (lat, lon) in enumerate(improved_coords):
            original_index = next(j for j, stop in enumerate(stops) 
                                if abs(stop['lat'] - lat) < 0.0001 and abs(stop['lon'] - lon) < 0.0001)
            result.append({
                'lat': lat,
                'lon': lon,
                'original_index': original_index,
                'order_index': i
            })
        
        return result
    
    def _two_opt_improvement(self, route: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """
        2-opt improvement algorithm for route optimization
        Iteratively improves route by swapping edges until no improvement is found
        """
        if len(route) <= 2:
            return route
        
        improved = True
        best_route = route.copy()
        max_iterations = 100  # Prevent infinite loops
        iteration = 0
        
        while improved and iteration < max_iterations:
            improved = False
            iteration += 1
            
            # Try all possible 2-opt swaps
            for i in range(1, len(best_route) - 2):
                for j in range(i + 1, len(best_route)):
                    if j - i == 1:
                        continue  # Skip adjacent edges
                    
                    # Create new route by reversing segment between i and j
                    new_route = best_route[:i] + best_route[i:j+1][::-1] + best_route[j+1:]
                    
                    # Calculate if this swap improves the route
                    # Use haversine distance for quick evaluation
                    current_cost = self._calculate_route_cost_haversine(best_route)
                    new_cost = self._calculate_route_cost_haversine(new_route)
                    
                    if new_cost < current_cost:
                        best_route = new_route
                        improved = True
                        break  # Found improvement, restart from beginning
                
                if improved:
                    break
        
        return best_route
    
    def _calculate_route_cost_haversine(self, route: List[Tuple[float, float]]) -> float:
        """
        Calculate total route cost using haversine distance (for quick evaluation)
        """
        if len(route) < 2:
            return 0.0
        
        total_cost = 0.0
        for i in range(1, len(route)):
            total_cost += self._haversine_distance(route[i-1], route[i])
        
        return total_cost
    
    def _get_nearest_neighbor_coordinates(self, coordinates: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
        """
        Get nearest neighbor route as a list of coordinate tuples (for use in 2-opt)
        """
        if len(coordinates) <= 1:
            return coordinates
        
        unvisited = coordinates[1:]  # All stops except the first one
        current = coordinates[0]  # Start from first stop
        route = [current]
        
        while unvisited:
            # Find nearest unvisited stop
            nearest = min(unvisited, key=lambda coord: self._haversine_distance(current, coord))
            route.append(nearest)
            unvisited.remove(nearest)
            current = nearest
        
        return route
    
    def _nearest_neighbor_optimization(self, coordinates: List[Tuple[float, float]], 
                                     original_stops: List[Dict[str, float]]) -> List[Dict[str, Any]]:
        """
        Nearest neighbor heuristic for larger sets of stops
        """
        unvisited = coordinates[1:]  # All stops except the first one
        current = coordinates[0]  # Start from first stop
        route = [current]
        
        while unvisited:
            # Find nearest unvisited stop
            nearest = min(unvisited, key=lambda coord: self._haversine_distance(current, coord))
            route.append(nearest)
            unvisited.remove(nearest)
            current = nearest
        
        # Map back to original stop data
        result = []
        for i, (lat, lon) in enumerate(route):
            original_index = next(j for j, stop in enumerate(original_stops) 
                                if abs(stop['lat'] - lat) < 0.0001 and abs(stop['lon'] - lon) < 0.0001)
            result.append({
                'lat': lat,
                'lon': lon,
                'original_index': original_index,
                'order_index': i
            })
        
        return result
    
    def _haversine_distance(self, coord1: Tuple[float, float], coord2: Tuple[float, float]) -> float:
        """
        Calculate haversine distance between two coordinates
        """
        import math
        
        lat1, lon1 = coord1
        lat2, lon2 = coord2
        
        # Convert to radians
        lat1, lon1, lat2, lon2 = map(math.radians, [lat1, lon1, lat2, lon2])
        
        # Haversine formula
        dlat = lat2 - lat1
        dlon = lon2 - lon1
        a = math.sin(dlat/2)**2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon/2)**2
        c = 2 * math.asin(math.sqrt(a))
        
        # Earth radius in kilometers
        r = 6371
        return c * r
    
    def _calculate_fallback_route(self, coordinates: List[Tuple[float, float]]) -> Tuple[float, float]:
        """
        Fallback route calculation when OSRM is not available
        Returns approximate distance and duration
        """
        if len(coordinates) < 2:
            return 0.0, 0.0
        
        total_distance = 0.0
        for i in range(1, len(coordinates)):
            distance_km = self._haversine_distance(coordinates[i-1], coordinates[i])
            total_distance += distance_km
        
        # Convert to meters
        distance_meters = total_distance * 1000
        
        # Estimate duration: assume average speed of 30 km/h in city
        duration_hours = total_distance / 30.0
        duration_seconds = duration_hours * 3600
        
        return distance_meters, duration_seconds
    
    def calculate_etas(self, optimized_stops: List[Dict[str, Any]], 
                      start_time: datetime = None) -> List[Dict[str, Any]]:
        """
        Calculate ETAs for each stop based on optimized route
        """
        if start_time is None:
            start_time = datetime.utcnow()
        
        result = []
        current_time = start_time
        
        for i, stop in enumerate(optimized_stops):
            # Calculate travel time and distance to this stop
            if i == 0:
                # First stop - no travel time or distance
                travel_duration = 0
                distance_from_previous = 0
            else:
                # Get travel time and distance from previous stop
                try:
                    prev_stop = optimized_stops[i-1]
                    coordinates = [(prev_stop['lat'], prev_stop['lon']), (stop['lat'], stop['lon'])]
                    distance_from_previous, travel_duration = self.get_route_distance_duration(coordinates)
                except Exception as e:
                    error_msg = str(e)
                    # If it's an out-of-coverage error, re-raise it (don't silently continue)
                    if 'outside' in error_msg.lower() or 'coverage' in error_msg.lower() or 'monaco' in error_msg.lower():
                        logger.error(f"Coordinates outside coverage area in calculate_etas: {e}")
                        raise
                    logger.warning(f"Failed to calculate travel time to stop {i}: {e}")
                    travel_duration = 0
                    distance_from_previous = 0
            
            # Calculate ETA
            eta = current_time + timedelta(seconds=travel_duration)
            
            stop_result = stop.copy()
            stop_result['eta'] = eta.isoformat()
            stop_result['distance_from_previous'] = distance_from_previous
            
            result.append(stop_result)
            current_time = eta
        
        return result
    
    def optimize_route(self, stops: List[Dict[str, float]]) -> Dict[str, Any]:
        """
        Main route optimization function
        Returns optimized route with stops, total distance, duration, and ETAs
        """
        try:
            # Optimize stop order
            optimized_stops = self.optimize_route_order(stops)
            
            # Calculate ETAs
            stops_with_etas = self.calculate_etas(optimized_stops)
            
            # Get total route distance and duration
            coordinates = [(stop['lat'], stop['lon']) for stop in optimized_stops]
            total_distance, total_duration = self.get_route_distance_duration(coordinates)
            
            # Get route geometry (the actual path following roads)
            geometry = self.get_route_geometry(coordinates)
            
            return {
                'stops': stops_with_etas,
                'geometry': geometry,
                'total_distance': total_distance,
                'total_duration': total_duration,
                'optimization_method': '2-opt',
                'num_stops': len(stops),
                'created_at': datetime.utcnow().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Route optimization failed: {e}")
            raise

