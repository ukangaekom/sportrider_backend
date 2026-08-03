import asyncio
import time
import statistics
import logging
from typing import List
import httpx

logging.basicConfig(level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logger = logging.getLogger("benchmark")

TARGET_URL = "http://127.0.0.1:8000/health"
TOTAL_REQUESTS = 40000
CONCURRENCY_LIMIT = 500  # 500 active concurrent connections in pool batching


async def fetch(client: httpx.AsyncClient, semaphore: asyncio.Semaphore) -> float:
    start = time.perf_counter()
    async with semaphore:
        try:
            resp = await client.get(TARGET_URL)
            latency = (time.perf_counter() - start) * 1000.0  # ms
            return latency if resp.status_code == 200 else -1.0
        except Exception:
            return -1.0


async def run_benchmark():
    logger.info(f"--- Starting 40,000 Parallel Requests Benchmark against {TARGET_URL} ---")
    
    semaphore = asyncio.Semaphore(CONCURRENCY_LIMIT)
    limits = httpx.Limits(max_keepalive_connections=500, max_connections=1000)
    timeout = httpx.Timeout(15.0, connect=5.0)

    async with httpx.AsyncClient(limits=limits, timeout=timeout) as client:
        # Warmup request
        try:
            await client.get(TARGET_URL)
        except Exception as e:
            logger.error(f"Target server unreachable at {TARGET_URL}: {e}")
            return

        start_time = time.perf_counter()
        
        # Fire 40,000 tasks
        tasks = [fetch(client, semaphore) for _ in range(TOTAL_REQUESTS)]
        results: List[float] = await asyncio.gather(*tasks)
        
        total_duration = time.perf_counter() - start_time

    successful_latencies = [l for l in results if l >= 0]
    failures = TOTAL_REQUESTS - len(successful_latencies)
    rps = len(successful_latencies) / total_duration if total_duration > 0 else 0

    logger.info("\n" + "="*50)
    logger.info("       BENCHMARK RESULTS (40,000 PARALLEL REQUESTS)")
    logger.info("="*50)
    logger.info(f" Total Requests Sent    : {TOTAL_REQUESTS:,}")
    logger.info(f" Successful (200 OK)    : {len(successful_latencies):,}")
    logger.info(f" Failed / Errored       : {failures:,}")
    logger.info(f" Total Time Elapsed     : {total_duration:.3f} seconds")
    logger.info(f" Throughput (RPS)       : {rps:,.2f} req/sec")

    if successful_latencies:
        successful_latencies.sort()
        mean_lat = statistics.mean(successful_latencies)
        p50 = successful_latencies[int(len(successful_latencies) * 0.50)]
        p90 = successful_latencies[int(len(successful_latencies) * 0.90)]
        p95 = successful_latencies[int(len(successful_latencies) * 0.95)]
        p99 = successful_latencies[int(len(successful_latencies) * 0.99)]

        logger.info(f" Mean Latency           : {mean_lat:.2f} ms")
        logger.info(f" 50th Percentile (p50)  : {p50:.2f} ms")
        logger.info(f" 90th Percentile (p90)  : {p90:.2f} ms")
        logger.info(f" 95th Percentile (p95)  : {p95:.2f} ms")
        logger.info(f" 99th Percentile (p99)  : {p99:.2f} ms")
    logger.info("="*50)


if __name__ == "__main__":
    asyncio.run(run_benchmark())
