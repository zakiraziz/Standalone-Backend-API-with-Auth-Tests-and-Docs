# Z2 Notes - Deployment Guide

This guide covers deploying Z2 Notes to production using Docker Compose.

## Prerequisites

- Docker and Docker Compose installed
- A domain name pointing to your server
- PostgreSQL database (or use the included Docker service)
- Redis (or use the included Docker service)
- SSL certificate (Caddy will auto-generate with Let's Encrypt)

## Quick Start

### 1. Clone the Repository

```bash
git clone https://github.com/zakiraziz/Standalone-Backend-API-with-Auth-Tests-and-Docs.git
cd Standalone-Backend-API-with-Auth-Tests-and-Docs
```

### 2. Configure Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your settings
nano .env
```

**Required environment variables:**

```env
# Database
POSTGRES_USER=z2
POSTGRES_PASSWORD=your-secure-password-here
POSTGRES_DB=z2db

# JWT (generate with: python -c "import secrets; print(secrets.token_hex(32))")
JWT_SECRET_KEY=your-64-char-secret-key-here

# CORS (your actual domain)
CORS_ORIGINS=https://yourdomain.com,https://www.yourdomain.com

# App
APP_ENV=production
DEBUG=false
```

### 3. Deploy with Docker Compose

```bash
# Start all services
docker compose -f docker-compose.prod.yml up -d

# Verify services are running
docker compose -f docker-compose.prod.yml ps

# View logs
docker compose -f docker-compose.prod.yml logs -f api
```

### 4. Run Database Migrations

```bash
docker compose -f docker-compose.prod.yml exec api alembic upgrade head
```

### 5. Access the Application

- **Frontend**: https://yourdomain.com
- **API Docs**: https://yourdomain.com/docs
- **Health Check**: https://yourdomain.com/health
- **Metrics**: https://yourdomain.com/metrics
- **Grafana**: https://grafana.yourdomain.com (if configured)
- **Prometheus**: https://monitor.yourdomain.com (if configured)

## Configuration

### Environment Variables

See `.env.example` for all available options.

**Critical production settings:**

- `JWT_SECRET_KEY`: Must be a secure 64+ character random string
- `CORS_ORIGINS`: Must list your actual domain(s), no wildcards
- `APP_ENV=production`: Enables production mode
- `DEBUG=false`: Disables debug mode

### Caddy HTTPS Configuration

Edit `Caddyfile` and replace:

- `yourdomain.com` → your actual domain
- `your-email@example.com` → your email for Let's Encrypt
- `api.yourdomain.com` → your API subdomain (optional)

### Database Backups

**Linux/Mac:**
```bash
chmod +x scripts/backup.sh
./scripts/backup.sh /path/to/backups
```

**Windows:**
```powershell
.\scripts\backup.ps1 -BackupDir "C:\backups\z2"
```

**Automated daily backups (cron):**
```bash
# Add to crontab (crontab -e)
0 2 * * * /path/to/Standalone-Backend-API-with-Auth-Tests-and-Docs/scripts/backup.sh
```

## Monitoring

### Prometheus Metrics

Access metrics at: https://yourdomain.com/metrics

Key metrics:
- `http_requests_total` - Total HTTP requests
- `http_request_duration_seconds` - Request latency
- `db_query_duration_seconds` - Database query time
- `rate_limit_remaining` - Rate limit status

### Grafana Dashboards

1. Access Grafana at https://grafana.yourdomain.com
2. Login with admin credentials (set in docker-compose.prod.yml)
3. Import the pre-configured dashboard from `monitoring/grafana/dashboards/`

### Sentry Error Tracking

Set `SENTRY_DSN` in `.env` to enable error tracking.

## Scaling

### Horizontal Scaling

```bash
# Scale API instances
docker compose -f docker-compose.prod.yml up -d --scale api=3

# Scale Celery workers
docker compose -f docker-compose.prod.yml up -d --scale celery-worker=4
```

### Database Optimization

```sql
-- Add indexes for better performance
CREATE INDEX idx_notes_user_id ON notes(user_id);
CREATE INDEX idx_notes_created_at ON notes(created_at DESC);
CREATE INDEX idx_notes_updated_at ON notes(updated_at DESC);
```

## Security Checklist

- [ ] `JWT_SECRET_KEY` is a secure random 64+ character string
- [ ] `CORS_ORIGINS` lists only your actual domains
- [ ] `DEBUG=false` in production
- [ ] `APP_ENV=production`
- [ ] `.env` is not committed to Git
- [ ] HTTPS is enabled (Caddy auto-configures)
- [ ] Database credentials are strong
- [ ] Firewall allows only ports 80, 443
- [ ] Regular backups are configured
- [ ] Sentry is configured for error tracking
- [ ] Monitoring dashboards are set up

## Troubleshooting

### API won't start

```bash
# Check logs
docker compose -f docker-compose.prod.yml logs api

# Common issues:
# - Database not ready: Wait for postgres health check
# - Missing env vars: Check .env file
# - Port already in use: Change port in docker-compose.prod.yml
```

### Frontend not loading

```bash
# Rebuild frontend
docker compose -f docker-compose.prod.yml build api

# Check static files exist
docker compose -f docker-compose.prod.yml exec api ls -la /app/frontend/dist/
```

### Database connection issues

```bash
# Verify PostgreSQL is running
docker compose -f docker-compose.prod.yml exec postgres pg_isready

# Check connection from API
docker compose -f docker-compose.prod.yml exec api python -c "from z2.database import get_engine; print(get_engine().execute('SELECT 1'))"
```

### CORS errors

```bash
# Verify CORS_ORIGINS in .env matches your frontend domain
# Check CORS headers in response
curl -H "Origin: https://yourdomain.com" -I https://yourdomain.com/health
```

## Backup and Restore

### Backup

```bash
# Using script
./scripts/backup.sh

# Manual
docker compose -f docker-compose.prod.yml exec postgres pg_dump -U z2 z2db > backup.sql
```

### Restore

```bash
# Stop API
docker compose -f docker-compose.prod.yml stop api

# Restore database
docker compose -f docker-compose.prod.yml exec -T postgres psql -U z2 z2db < backup.sql

# Start API
docker compose -f docker-compose.prod.yml start api
```

## Updates

```bash
# Pull latest changes
git pull origin main

# Rebuild and restart
docker compose -f docker-compose.prod.yml up -d --build

# Run migrations
docker compose -f docker-compose.prod.yml exec api alembic upgrade head
```

## Support

- Documentation: https://github.com/zakiraziz/Standalone-Backend-API-with-Auth-Tests-and-Docs
- Issues: https://github.com/zakiraziz/Standalone-Backend-API-with-Auth-Tests-and-Docs/issues