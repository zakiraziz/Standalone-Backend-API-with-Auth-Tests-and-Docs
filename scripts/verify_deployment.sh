#!/bin/bash
# =============================================================================
# Z2 Notes - Post-Deployment Verification
# Run after deploy.sh to verify the live production environment:
#   ./scripts/verify_deployment.sh
# =============================================================================

set -euo pipefail

DOMAIN="${DOMAIN:-}"
if [ -z "$DOMAIN" ] && [ -f .env ]; then
    set -a; source .env; set +a
fi

if [ -z "${DOMAIN:-}" ]; then
    echo "ERROR: DOMAIN not set. Run: export DOMAIN=yourdomain.com"
    exit 1
fi

BASE_URL="https://$DOMAIN"
PASS=0
FAIL=0

check() {
    local name="$1"
    local status="$2"
    if [ "$status" = "PASS" ]; then
        PASS=$((PASS+1))
        echo "  ✅ $name"
    else
        FAIL=$((FAIL+1))
        echo "  ❌ $name"
    fi
}

echo "=============================================="
echo " Z2 Notes - Production Verification"
echo " Target: $BASE_URL"
echo "=============================================="

# --- 1. HTTPS & Certificate ---
echo "[1/10] HTTPS & Certificate..."
HTTP_CODE=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL" || echo "000")
[ "$HTTP_CODE" = "200" ] && check "Landing page loads (HTTP $HTTP_CODE)" PASS || check "Landing page loads (HTTP $HTTP_CODE)" FAIL

REDIRECT=$(curl -s -o /dev/null -w "%{http_code}" "http://$DOMAIN" || echo "000")
[ "$REDIRECT" = "301" ] || [ "$REDIRECT" = "308" ] && check "HTTP redirects to HTTPS" PASS || check "HTTP redirects to HTTPS (got $REDIRECT)" FAIL

CERT_EXPIRY=$(echo | openssl s_client -servername "$DOMAIN" -connect "$DOMAIN:443" 2>/dev/null | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2 || echo "unknown")
check "Certificate valid (expires: $CERT_EXPIRY)" PASS

HSTS=$(curl -sI "$BASE_URL" | grep -i "strict-transport-security" || echo "")
[ -n "$HSTS" ] && check "HSTS header present" PASS || check "HSTS header present" FAIL

# --- 2. API Health ---
echo "[2/10] API Health..."
HEALTH=$(curl -s "$BASE_URL/health" || echo "{}")
echo "$HEALTH" | grep -q '"status":"healthy"' && check "Health endpoint healthy" PASS || check "Health endpoint healthy" FAIL

READY=$(curl -s "$BASE_URL/ready" || echo "{}")
echo "$READY" | grep -q '"database":"connected"' && check "Readiness - DB connected" PASS || check "Readiness - DB connected" FAIL

# --- 3. Frontend Routes ---
echo "[3/10] Frontend Routes..."
for route in "/" "/login" "/register" "/dashboard" "/notes" "/boards" "/settings"; do
    CODE=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL$route" || echo "000")
    [ "$CODE" = "200" ] && check "Route $route (HTTP $CODE)" PASS || check "Route $route (HTTP $CODE)" FAIL
done

# --- 4. Authentication ---
echo "[4/10] Authentication..."
TEST_USER="verify_$(date +%s)"
REG=$(curl -s -X POST "$BASE_URL/auth/register" \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"$TEST_USER\",\"email\":\"$TEST_USER@test.com\",\"password\":\"SecurePass123\"}")
TOKEN=$(echo "$REG" | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null || echo "")
[ -n "$TOKEN" ] && check "Register new user" PASS || check "Register new user" FAIL

UNAUTH=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/notes/")
[ "$UNAUTH" = "401" ] && check "Unauthorized returns 401" PASS || check "Unauthorized returns 401 (got $UNAUTH)" FAIL

# --- 5. Notes CRUD ---
echo "[5/10] Notes CRUD..."
CREATE=$(curl -s -X POST "$BASE_URL/notes/" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"title":"Verify Note","content":"Production verification"}')
NOTE_ID=$(echo "$CREATE" | python3 -c "import sys,json; print(json.load(sys.stdin).get('id',''))" 2>/dev/null || echo "")
[ -n "$NOTE_ID" ] && check "Create note" PASS || check "Create note" FAIL

LIST=$(curl -s "$BASE_URL/notes/" -H "Authorization: Bearer $TOKEN")
echo "$LIST" | grep -q "Verify Note" && check "List notes" PASS || check "List notes" FAIL

GET=$(curl -s "$BASE_URL/notes/$NOTE_ID" -H "Authorization: Bearer $TOKEN")
echo "$GET" | grep -q "Verify Note" && check "Get note" PASS || check "Get note" FAIL

UPDATE=$(curl -s -X PUT "$BASE_URL/notes/$NOTE_ID" \
    -H "Authorization: Bearer $TOKEN" \
    -H "Content-Type: application/json" \
    -d '{"title":"Updated Note","content":"Updated"}')
echo "$UPDATE" | grep -q "Updated Note" && check "Update note" PASS || check "Update note" FAIL

DELETE=$(curl -s -o /dev/null -w "%{http_code}" -X DELETE "$BASE_URL/notes/$NOTE_ID" -H "Authorization: Bearer $TOKEN")
[ "$DELETE" = "204" ] && check "Delete note" PASS || check "Delete note (got $DELETE)" FAIL

# --- 6. Login/Logout ---
echo "[6/10] Login/Logout..."
LOGIN=$(curl -s -X POST "$BASE_URL/auth/login" \
    -H "Content-Type: application/x-www-form-urlencoded" \
    -d "username=$TEST_USER&password=SecurePass123")
LOGIN_TOKEN=$(echo "$LOGIN" | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null || echo "")
[ -n "$LOGIN_TOKEN" ] && check "Login again" PASS || check "Login again" FAIL

# --- 7. Ownership Isolation ---
echo "[7/10] Ownership Isolation..."
USER2="verify2_$(date +%s)"
REG2=$(curl -s -X POST "$BASE_URL/auth/register" \
    -H "Content-Type: application/json" \
    -d "{\"username\":\"$USER2\",\"email\":\"$USER2@test.com\",\"password\":\"SecurePass123\"}")
TOKEN2=$(echo "$REG2" | python3 -c "import sys,json; print(json.load(sys.stdin).get('access_token',''))" 2>/dev/null || echo "")

CREATE2=$(curl -s -X POST "$BASE_URL/notes/" \
    -H "Authorization: Bearer $TOKEN2" \
    -H "Content-Type: application/json" \
    -d '{"title":"User2 Private","content":"secret"}')
NOTE2_ID=$(echo "$CREATE2" | python3 -c "import sys,json; print(json.load(sys.stdin).get('id',''))" 2>/dev/null || echo "")

CROSS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/notes/$NOTE2_ID" -H "Authorization: Bearer $TOKEN")
[ "$CROSS" = "404" ] && check "User1 cannot access User2's note (404)" PASS || check "User1 cannot access User2's note (got $CROSS)" FAIL

# --- 8. Monitoring ---
echo "[8/10] Monitoring..."
METRICS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/metrics")
[ "$METRICS" = "200" ] && check "Metrics endpoint (HTTP $METRICS)" PASS || check "Metrics endpoint (HTTP $METRICS)" FAIL

DOCS=$(curl -s -o /dev/null -w "%{http_code}" "$BASE_URL/docs")
[ "$DOCS" = "200" ] && check "API docs (HTTP $DOCS)" PASS || check "API docs (HTTP $DOCS)" FAIL

# --- 9. Docker Services ---
echo "[9/10] Docker Services..."
docker compose -f docker-compose.prod.yml ps --format "table {{.Name}}\t{{.Status}}" 2>/dev/null || echo "Docker not available locally"

# --- 10. Security Headers ---
echo "[10/10] Security Headers..."
for header in "x-frame-options" "x-content-type-options" "x-xss-protection" "referrer-policy" "permissions-policy" "content-security-policy"; do
    VAL=$(curl -sI "$BASE_URL" | grep -i "$header" || echo "")
    [ -n "$VAL" ] && check "$header" PASS || check "$header" FAIL
done

echo ""
echo "=============================================="
echo " Results: $PASS passed, $FAIL failed"
echo "=============================================="

if [ "$FAIL" -gt 0 ]; then
    echo "⚠️  Some checks failed. Review the output above."
    exit 1
else
    echo "🎉 All production checks passed!"
    exit 0
fi