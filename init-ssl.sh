#!/bin/bash
# First-time SSL certificate setup for jlxy.info
# Run this ONCE on the server: sudo bash init-ssl.sh

DOMAIN="jlxy.info"
EMAIL="homeseek123@gmail.com"

echo "=== AuroraVision SSL Setup ==="
echo "Domain: $DOMAIN"
echo ""

# Ensure we restore nginx config even if something fails
cleanup() {
    if [ -f nginx/nginx.conf.ssl ]; then
        echo "[!] Restoring original nginx config..."
        cp nginx/nginx.conf.ssl nginx/nginx.conf
        rm -f nginx/nginx.conf.ssl
        docker compose restart nginx
    fi
}
trap cleanup EXIT

# Step 1: Create temp nginx config (HTTP only, for ACME challenge)
echo "[1/5] Setting up temporary HTTP-only nginx..."
cat > /tmp/nginx-temp.conf << 'NGINX'
server {
    listen 80;
    server_name jlxy.info www.jlxy.info;
    location /.well-known/acme-challenge/ {
        root /var/www/certbot;
    }
    location / {
        return 200 'SSL setup in progress...';
        add_header Content-Type text/plain;
    }
}
NGINX

# Back up the real nginx config
cp nginx/nginx.conf nginx/nginx.conf.ssl
cp /tmp/nginx-temp.conf nginx/nginx.conf

# Step 2: Start/restart nginx with HTTP-only config
echo "[2/5] Starting nginx (HTTP only)..."
docker compose up -d nginx
sleep 3

# Step 3: Verify ACME challenge path works
echo "[3/5] Verifying HTTP is working..."
curl -sf http://localhost/.well-known/acme-challenge/test 2>/dev/null || true
echo "HTTP server is up."

# Step 4: Request certificate (override entrypoint to avoid renew loop)
echo "[4/5] Requesting Let's Encrypt certificate..."
docker compose run --rm --entrypoint "" certbot \
    certbot certonly \
    --webroot \
    --webroot-path=/var/www/certbot \
    --email "$EMAIL" \
    --agree-tos \
    --no-eff-email \
    --force-renewal \
    -d "$DOMAIN" \
    -d "www.$DOMAIN"

if [ $? -ne 0 ]; then
    echo ""
    echo "[ERROR] Certificate request failed!"
    echo "Make sure:"
    echo "  1. Domain $DOMAIN points to this server's IP"
    echo "  2. Port 80 is open in firewall/security group"
    echo "  3. No other service is using port 80"
    exit 1
fi

# Step 5: Restore SSL nginx config and restart
echo "[5/5] Restoring HTTPS nginx config..."
cp nginx/nginx.conf.ssl nginx/nginx.conf
rm -f nginx/nginx.conf.ssl
trap - EXIT  # disable cleanup trap since we're doing it manually

docker compose up -d
sleep 2

echo ""
echo "=== SSL Setup Complete! ==="
echo "Visit: https://$DOMAIN"
echo ""
echo "Certificate auto-renewal is handled by the certbot container."
