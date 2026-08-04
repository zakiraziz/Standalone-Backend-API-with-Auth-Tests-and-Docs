@echo off
setlocal enabledelayedexpansion

cd /d "Standalone-Backend-API-with-Auth-Tests-and-Docs"

echo === Commit 1: Security hardening (config, middleware, auth, env) ===
git add .gitignore .env.example
git add src/z2/config/__init__.py
git add src/z2/middleware/__init__.py
git add src/z2/auth/__init__.py
git add src/z2/routes/auth_routes.py
git add tests/conftest.py
git add tests/test_security.py
git commit -m "Security hardening: config validation, middleware, restricted CORS, JWT validation" 2>&1

echo === Done ===
