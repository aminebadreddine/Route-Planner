"""
Load testing script for SmartRoute Planner
Simulates 2000 requests per minute as specified in requirements
"""

import asyncio
import aiohttp
import time
import statistics
from typing import List, Dict, Any
import random

class LoadTester:
    """Load testing client for SmartRoute Planner API"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.results = []
        
    def generate_test_stops(self, num_stops: int = None) -> List[Dict[str, float]]:
        """Generate random stops within Monaco area"""
        if num_stops is None:
            num_stops = random.randint(2, 8)
        
        # Monaco bounding box
        min_lat, max_lat = 43.7200, 43.7600
        min_lon, max_lon = 7.4000, 7.4500
        
        stops = []
        for _ in range(num_stops):
            lat = random.uniform(min_lat, max_lat)
            lon = random.uniform(min_lon, max_lon)
            stops.append({"lat": lat, "lon": lon})
        
        return stops
    
    async def single_request(self, session: aiohttp.ClientSession, stops: List[Dict[str, float]]) -> Dict[str, Any]:
        """Make a single route optimization request"""
        start_time = time.time()
        
        try:
            async with session.post(
                f"{self.base_url}/api/route",
                json={"stops": stops},
                timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                end_time = time.time()
                latency_ms = (end_time - start_time) * 1000
                
                if response.status == 200:
                    data = await response.json()
                    return {
                        "success": True,
                        "latency_ms": latency_ms,
                        "status_code": response.status,
                        "num_stops": len(stops),
                        "total_distance": data.get("total_distance", 0),
                        "total_duration": data.get("total_duration", 0)
                    }
                else:
                    return {
                        "success": False,
                        "latency_ms": latency_ms,
                        "status_code": response.status,
                        "error": await response.text()
                    }
        except Exception as e:
            end_time = time.time()
            latency_ms = (end_time - start_time) * 1000
            return {
                "success": False,
                "latency_ms": latency_ms,
                "error": str(e)
            }
    
    async def run_concurrent_requests(self, num_requests: int, max_concurrent: int = 50) -> List[Dict[str, Any]]:
        """Run multiple requests concurrently"""
        semaphore = asyncio.Semaphore(max_concurrent)
        
        async def bounded_request(session):
            async with semaphore:
                stops = self.generate_test_stops()
                return await self.single_request(session, stops)
        
        async with aiohttp.ClientSession() as session:
            tasks = [bounded_request(session) for _ in range(num_requests)]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter out exceptions
            return [r for r in results if isinstance(r, dict)]
    
    def calculate_statistics(self, results: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Calculate performance statistics"""
        successful_requests = [r for r in results if r["success"]]
        failed_requests = [r for r in results if not r["success"]]
        
        if not successful_requests:
            return {
                "total_requests": len(results),
                "successful_requests": 0,
                "failed_requests": len(failed_requests),
                "success_rate": 0,
                "avg_latency_ms": 0,
                "p50_latency_ms": 0,
                "p95_latency_ms": 0,
                "p99_latency_ms": 0,
                "max_latency_ms": 0,
                "min_latency_ms": 0
            }
        
        latencies = [r["latency_ms"] for r in successful_requests]
        
        return {
            "total_requests": len(results),
            "successful_requests": len(successful_requests),
            "failed_requests": len(failed_requests),
            "success_rate": len(successful_requests) / len(results),
            "avg_latency_ms": statistics.mean(latencies),
            "p50_latency_ms": statistics.median(latencies),
            "p95_latency_ms": sorted(latencies)[int(len(latencies) * 0.95)],
            "p99_latency_ms": sorted(latencies)[int(len(latencies) * 0.99)],
            "max_latency_ms": max(latencies),
            "min_latency_ms": min(latencies)
        }
    
    async def run_load_test(self, duration_minutes: int = 1, target_rps: int = 33) -> Dict[str, Any]:
        """
        Run load test for specified duration
        target_rps: requests per second (33 RPS = ~2000 RPM)
        """
        print(f"Starting load test: {duration_minutes} minute(s), {target_rps} RPS target")
        
        start_time = time.time()
        end_time = start_time + (duration_minutes * 60)
        all_results = []
        
        while time.time() < end_time:
            batch_start = time.time()
            
            # Run batch of requests
            batch_results = await self.run_concurrent_requests(target_rps)
            all_results.extend(batch_results)
            
            # Wait to maintain target RPS
            batch_duration = time.time() - batch_start
            sleep_time = max(0, 1.0 - batch_duration)
            
            if sleep_time > 0:
                await asyncio.sleep(sleep_time)
        
        # Calculate final statistics
        stats = self.calculate_statistics(all_results)
        
        print(f"\nLoad Test Results:")
        print(f"Duration: {duration_minutes} minute(s)")
        print(f"Total Requests: {stats['total_requests']}")
        print(f"Successful Requests: {stats['successful_requests']}")
        print(f"Failed Requests: {stats['failed_requests']}")
        print(f"Success Rate: {stats['success_rate']:.2%}")
        print(f"Average Latency: {stats['avg_latency_ms']:.2f} ms")
        print(f"Median Latency: {stats['p50_latency_ms']:.2f} ms")
        print(f"95th Percentile: {stats['p95_latency_ms']:.2f} ms")
        print(f"99th Percentile: {stats['p99_latency_ms']:.2f} ms")
        print(f"Max Latency: {stats['max_latency_ms']:.2f} ms")
        
        return stats

async def main():
    """Main function to run load test"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Load test SmartRoute Planner API')
    parser.add_argument('--duration', type=int, default=1, help='Test duration in minutes')
    parser.add_argument('--rps', type=int, default=33, help='Target requests per second')
    parser.add_argument('--url', type=str, default='http://localhost:8000', help='API base URL')
    
    args = parser.parse_args()
    
    tester = LoadTester(args.url)
    await tester.run_load_test(args.duration, args.rps)

if __name__ == "__main__":
    asyncio.run(main())
