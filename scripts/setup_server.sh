#!/bin/bash
# =============================================================================
# Z2 Notes - Production Server Setup Script
# Run as root on a fresh Ubuntu 22.04/24.04 VPS:
#   curl -fsSL https://raw.githubusercontent.com/zakiraziz/Standalone-Backend-API-with-Auth-Tests-and-Docs/main/scripts/setup_server.sh | bash
# =============================================================================

set -euo pipefail

echo "=============================================="
echo " Z2 Notes - Production Server Setup"
echo "=============================================="

# --- 1. System updates ---
echo "[1/6] Updating system packages..."
apt-get update -y
apt-get upgrade -y

# --- 2. Install Docker & Docker Compose ---
echo "[2/6] Installing Docker and Docker Compose..."
if ! command -v docker &> /dev/null; then
    curl -fsSL https://get.docker.com | sh
    systemctl enable docker
    systemctl start docker
fi

if ! command -v docker compose &> /dev/null; then
    apt-get install -y docker-compose-plugin
fi

docker --version
docker compose version

# --- 3. Install firewall (UFW) ---
echo "[3/6] Configuring firewall..."
apt-get install -y ufw
ufw allow 22/tcp   # SSH
ufw allow 80/tcp   # HTTP
ufw allow 443/tcp  # HTTPS
ufw --force enable

# --- 4. Create deploy user ---
echo "[4/6] Creating deploy user..."
if ! id -u deploy &> /dev/null; then
    useradd -m -s /bin/bash deploy
    usermod -aG docker deploy
    mkdir -p /home/deploy/z2-notes
    chown -R deploy:deploy /home/deploy/z2-notes
    echo "Deploy user created. Set a password: passwd deploy"
fi

# --- 5. Install monitoring tools ---
echo "[5/6] Installing monitoring tools..."
apt-get install -y htop iotop net-tools

# --- 6. Create swap (if low RAM) ---
echo "[6/6] Checking swap..."
if [ "$(free -m | awk '/^Swap:/ {print $2}')" -lt 2048 ]; then
    echo "Creating 2GB swap file..."
    fallocate -l 2G /swapfile
    chmod 600 /swapfile
    mkswap /swapfile
    swapon /swapfile
    echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

echo ""
echo "=============================================="
echo " Server setup complete!"
echo ""
echo " Next steps:"
echo " 1. Set deploy user password:  passwd deploy"
echo " 2. Copy repo to server:"
echo "    scp -r Standalone-Backend-API-with-Auth-Tests-and-Docs deploy@YOUR_SERVER_IP:/home/deploy/z2-notes/"
echo " 3. SSH in and run:"
echo "    ssh deploy@YOUR_SERVER_IP"
echo "    cd /home/deploy/z2-notes/Standalone-Backend-API-with-Auth-Tests-and-Docs"
echo "    ./scripts/deploy.sh"
echo "=============================================="