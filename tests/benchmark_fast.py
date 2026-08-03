import asyncio
import time
import statistics
import multiprocessing as mp
from typing import List, Tuple
import aiohttp

TARGET_URL = "http://127.0.0.1:8000/health"
TOTAL_REQUESTS = 40000
WORKER_PROCESSES = 8
REQUESTS_PER_WORKER = TOTAL_REQUESTS // WORKER_PROCESSES


async def worker_task(count: int) -> Tuple[List[float], int]:
    latencies = []
    errors = 0
    connector = aiohttp.TCPConnector(limit=1000, keepalive_timeout=30)
    timeout = aiohttp.ClientTimeout(total=10)
    
    async with aiohttp.ClientSession(connector=connector, timeout=timeout) as session:
        for _ in range(count):
            start = time.perf_counter()
            try:
                async with session.get(TARGET_URL) as resp:
                    if resp.status == 200:
                        latencies.append((time.perf_counter() - start) * 1000.0)
                    else:
                        errors += 1
            except Exception:
                errors += 1
    return latencies, errors


def run_worker_process(count: int, return_dict, worker_id: int):
    latencies, errors = asyncio.run(worker_task(count))
    return_dict[worker_id] = (latencies, errors)


def run_multiprocess_benchmark():
    print(f"--- Launching High-Speed 40,000 Parallel Request Benchmark ---")
    print(f" Target Endpoint        : {TARGET_URL}")
    print(f" Total Requests         : {TOTAL_REQUESTS:,}")
    print(f" Worker Processes       : {WORKER_PROCESSES} cores")
    print(f" Requests Per Worker    : {REQUESTS_PER_WORKER:,}\n")

    manager = mp.Manager()
    return_dict = manager.dict()
    processes = []

    start_time = time.perf_counter()

    for i in range(WORKER_PROCESSES):
        p = mp.Process(target=run_worker_process, args=(REQUESTS_PER_WORKER, return_dict, i))
        processes.append(p)
        p.start()

    for p in processes:
        p.join()

    total_duration = time.perf_counter() - start_time

    all_latencies: List[float] = []
    total_errors = 0

    for i in range(WORKER_PROCESSES):
        lat, err = return_dict[i]
        all_latencies.extend(lat)
        total_errors += err

    successful_count = len(all_latencies)
    rps = successful_count / total_duration if total_duration > 0 else 0

    print("=" * 60)
    print("           40,000 PARALLEL REQUEST BENCHMARK RESULTS")
    print("=" * 60)
    print(f" Total Requests Dispatched: {TOTAL_REQUESTS:,}")
    print(f" Successful Requests (200) : {successful_count:,}")
    print(f" Failed / Dropped          : {total_errors:,}")
    print(f" Total Test Duration       : {total_duration:.3f} seconds")
    print(f" Throughput (Req/Sec)      : {rps:,.2f} RPS")

    if all_latencies:
        all_latencies.sort()
        mean_lat = statistics.mean(all_latencies)
        p50 = all_latencies[int(len(all_latencies) * 0.50)]
        p90 = all_latencies[int(len(all_latencies) * 0.90)]
        p95 = all_latencies[int(len(all_latencies) * 0.95)]
        p99 = all_latencies[int(len(all_latencies) * 0.99)]

        print(f" Average Latency           : {mean_lat:.2f} ms")
        print(f" Latency p50 (Median)      : {p50:.2f} ms")
        print(f" Latency p90               : {p90:.2f} ms")
        print(f" Latency p95               : {p95:.2f} ms")
        print(f" Latency p99               : {p99:.2f} ms")
    print("=" * 60)


if __name__ == "__main__":
    run_multiprocess_benchmark()
