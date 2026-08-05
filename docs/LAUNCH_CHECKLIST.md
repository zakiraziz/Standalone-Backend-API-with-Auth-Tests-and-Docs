# Z2 Notes - Production Launch Checklist

Use this checklist before going live. Every item must be verified.

## 1. DNS & Domain

- [ ] Domain purchased and DNS A record points to server IP
- [ ] `yourdomain.com` resolves correctly (`dig yourdomain.com`)
- [ ] `www.yourdomain.com` resolves (if used)
- [ ] API subdomain resolves (if using `api.yourdomain.com`)
- [ ] TTL set to 300s (5 min) for fast failover

## 2. HTTPS & Certificates

- [ ] Caddy configured with real domain (not `yourdomain.com`)
- [ ] Let's Encrypt certificate issued successfully
- [ ] HTTPS redirect works (HTTP → HTTPS)
- [ ] HSTS header present: `Strict-Transport-Security: max-age=31536000`
- [ ] Certificate auto-renewal configured (Caddy handles automatically)
- [ ] Test with `curl -I https://yourdomain.com`

## 3. Environment Variables

- [ ] `JWT_SECRET_KEY` is a secure 64+ char random string
- [ ] `POSTGRES_PASSWORD` is strong and unique
- [ ] `CORS_ORIGINS` lists only your real domains
- [ ] `APP_ENV=production`
- [ ] `DEBUG=false`
- [ ] `SENTRY_DSN` set (if using Sentry)
- [ ] `GRAFANA_ADMIN_PASSWORD` set
- [ ] `.env` file NOT committed to git
- [ ] No secrets in any committed file

## 4. Database

- [ ] PostgreSQL running and healthy
- [ ] Migrations applied: `alembic upgrade head`
- [ ] Database backups scheduled (daily at minimum)
- [ ] Backup restore tested (see Disaster Recovery)
- [ ] Connection pooling configured (`DB_POOL_SIZE`, `DB_MAX_OVERFLOW`)
- [ ] Indexes created for `user_id`, `created_at`, `updated_at`

## 5. Application

- [ ] API health check: `GET /health` returns 200
- [ ] Readiness check: `GET /ready` returns 200 with `database: connected`
- [ ] Frontend loads at `https://yourdomain.com`
- [ ] API docs available at `https://yourdomain.com/docs`
- [ ] Register → Login → Create note → Edit → Delete → Logout works
- [ ] Rate limiting active (check `X-RateLimit-*` headers)
- [ ] Request size limit enforced (10 MB default)
- [ ] Security headers present on all responses

## 6. CORS

- [ ] `CORS_ORIGINS` matches your frontend domain exactly
- [ ] No wildcard `*` in production
- [ ] Preflight OPTIONS requests return correct headers
- [ ] Test from browser: frontend can call API without CORS errors

## 7. Monitoring & Alerts

- [ ] Prometheus scraping `/metrics` successfully
- [ ] Grafana dashboard showing request metrics
- [ ] Alert rules configured (error rate, slow requests, instance down)
- [ ] Sentry capturing errors (if configured)
- [ ] Logs accessible and structured (JSON format)
- [ ] Log rotation configured

## 8. Redis & Celery

- [ ] Redis running and healthy
- [ ] Celery worker running
- [ ] Celery can process tasks (test with a simple task)
- [ ] Redis persistence enabled (AOF)

## 9. Docker & Infrastructure

- [ ] All containers have `restart: unless-stopped`
- [ ] Health checks configured for all services
- [ ] Resource limits set (memory, CPU)
- [ ] Non-root user running the API container
- [ ] Ports 80/443 exposed; 8000 not exposed publicly
- [ ] Docker volumes persistent (postgres-data, redis-data)

## 10. Backups & Disaster Recovery

- [ ] Backup script runs successfully
- [ ] Backup file is non-empty
- [ ] Restore procedure tested end-to-end
- [ ] Users and notes verified intact after restore
- [ ] Backup retention policy (7 days) working
- [ ] Off-site backup configured (optional but recommended)

## 11. Security Verification

- [ ] All 31 security verification tests pass
- [ ] No `.env`, `.pem`, `.key` files in git
- [ ] JWT tokens expire (60 min)
- [ ] Password hashing with bcrypt
- [ ] Ownership checks prevent cross-user access
- [ ] Input validation rejects invalid data
- [ ] Rate limiting protects against brute force

## 12. Performance

- [ ] Load test completed (Locust)
- [ ] API response times < 200ms for typical requests
- [ ] Database queries optimized with indexes
- [ ] Caching enabled for frequently accessed data
- [ ] No N+1 query patterns

## 13. Rollback Plan

- [ ] Previous Docker image tagged and available
- [ ] Database migration rollback procedure documented
- [ ] Backup available for restore if needed
- [ ] Rollback tested in staging

## 14. Final Smoke Test

- [ ] Register a new user
- [ ] Login
- [ ] Create a note
- [ ] Search/paginate notes
- [ ] Edit the note
- [ ] Delete the note
- [ ] Logout
- [ ] Login again
- [ ] Verify all data persists

---

## Go/No-Go Decision

**GO** when all items above are checked.

**NO-GO** if any security item fails, backups can't be restored, or the app can't handle expected load.