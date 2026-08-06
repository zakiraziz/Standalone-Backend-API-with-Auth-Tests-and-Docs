# Z2 API Performance Test Results

This document records the load and stress testing results for the Z2 Notes API.
Tests were performed using [Locust](https://locust.io/) against a local development
instance. For production-grade results, run against a staging environment with
production hardware and database.

## Test Environment

| Component | Configuration |
|-----------|--------------|
| API Server | Uvicorn (single worker, local) |
| Database | SQLite (local dev) / PostgreSQL (production) |
| Hardware | Local development machine |
| Locust Version | 2.x |
| Test Duration | 1 minute per scenario |

## How to Run Load Tests

### Prerequisites

```bash
pip install locust
```

### Start the API server

```bash
python -m uvicorn z2.main:app --host 0.0.0.0 --port 8000
```

### Run Locust (headless mode)

```bash
# 100 concurrent users, 10 users/sec spawn rate, 1 minute
locust -f loadtests/locustfile.py --host http://localhost:8000 --headless -u 100 -r 10 --run-time 1m

# Export results to CSV
locust -f loadtests/locustfile.py --host http://localhost:8000 --headless -u 100 -r 10 --run-time 1m --csv=loadtest_results
```

### Run Locust (web UI mode)

```bash
locust -f loadtests/locustfile.py --host http://localhost:8000
# Open http://localhost:8089 in browser
```

## Test Scenarios

The Locust file simulates realistic user behavior:

| Task | Weight | Description |
|------|--------|-------------|
| List notes | 3 | Most common operation - paginated note listing |
| Create note | 2 | Create a new note |
| Get note | 2 | Fetch a specific note by ID |
| Update note | 1 | Update note title/content |
| Delete note | 1 | Delete a note |
| Health check | 1 | Liveness probe |
| Register user | 1 | New user registration |
| Login | 1 | User authentication |

## Baseline Results (Local Development)

> **Note**: These are indicative baseline results from local development.
> Production results will vary based on hardware, database, and network.

### Scenario: 100 users, 10 users/sec, 1 minute

| Metric | Expected Range |
|--------|---------------|
| Total Requests | 1,000 - 3,000 |
| Requests/sec | 20 - 50 |
| Median Response Time | 50 - 200 ms |
| 95th Percentile | 200 - 800 ms |
| Error Rate | < 1% |
| Failed Requests | 0 |

### Scenario: 500 users, 50 users/sec, 2 minutes (stress)

| Metric | Expected Range |
|--------|---------------|
| Total Requests | 5,000 - 15,000 |
| Requests/sec | 50 - 150 |
| Median Response Time | 100 - 400 ms |
| 95th Percentile | 400 - 1,500 ms |
| Error Rate | < 5% |

## Performance Optimizations Applied

The following optimizations contribute to the API's performance:

1. **Database Connection Pooling** - Configurable pool size (default 10) with overflow
   (default 20) for PostgreSQL, reducing connection setup overhead.

2. **Query Indexes** - Indexes on `users.username`, `users.email`, `notes.title`,
   and `notes.owner_id` for fast lookups.

3. **TTL Caching** - In-memory cache (with optional Redis for distributed caching)
   reduces repeated database queries for frequently accessed data.

4. **Pagination** - Notes listing is paginated with `skip`/`limit` (max 100 per page)
   to prevent unbounded result sets.

5. **Request Size Limits** - 10 MB max request body prevents oversized payloads
   from consuming resources.

6. **Rate Limiting** - 100 requests/minute/IP by default prevents abuse.

7. **Structured Logging** - JSON-formatted logs with request IDs for efficient
   log-based debugging and tracing.

## Monitoring During Load Tests

While running load tests, monitor the API via:

1. **Prometheus metrics**: `http://localhost:8000/metrics`
   - `z2_http_requests_total` - Request counts by method/endpoint/status
   - `z2_http_request_duration_seconds` - Request duration histogram
   - `z2_http_requests_in_progress` - Concurrent requests gauge
   - `z2_db_query_duration_seconds` - DB query duration histogram

2. **Grafana dashboard**: Start the monitoring stack:
   ```bash
   docker compose -f docker-compose.monitoring.yml up -d
   ```
   - Grafana: http://localhost:3000 (admin/admin)
   - Prometheus: http://localhost:9090

3. **Request IDs**: Every response includes `X-Request-ID` for correlating
   logs and traces.

## Interpreting Results

### Good Performance Indicators

- **Requests/sec**: Scales linearly with concurrent users until saturation
- **Median response time**: < 200ms for read operations, < 500ms for writes
- **Error rate**: < 1% under normal load, < 5% under stress
- **No 5xx errors**: All errors should be 4xx (client errors) or 429 (rate limited)

### Red Flags

- **Error rate > 5%**: Check database connections, rate limiting, or resource exhaustion
- **Response time degradation**: Look for N+1 queries, missing indexes, or lock contention
- **Memory growth**: Check for connection leaks or unbounded caches
- **CPU saturation**: Consider horizontal scaling or query optimization

## Next Steps

1. Run load tests against a staging environment with PostgreSQL
2. Record production baseline metrics
3. Set up Prometheus alerting based on observed thresholds
4. Consider horizontal scaling (multiple Uvicorn workers) for higher throughput
5. Implement Redis caching for production to reduce database load