#!/bin/bash
# First-time SSL certificate setup for jlxy.info
# Run this ONCE on the server: sudo bash init-ssl.sh

set -e

DOMAIN="jlxy.info"
EMAIL="homeseek123@gmail.com"

echo "=== AuroraVision SSL Setup ==="
echo "Domain: $DOMAIN"
echo ""

# Step 1: Create temp nginx config (HTTP only, for ACME challenge)
echo "[1/4] Setting up temporary HTTP-only nginx..."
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

# Step 2: Start nginx with HTTP-only config
echo "[2/4] Starting nginx (HTTP only)..."
docker compose up -d nginx
sleep 3

# Step 3: Request certificate
echo "[3/4] Requesting Let's Encrypt certificate..."
docker compose run --rm certbot certonly \
    --webroot \
    --webroot-path=/var/www/certbot \
    --email "$EMAIL" \
    --agree-tos \
    --no-eff-email \
    -d "$DOMAIN" \
    -d "www.$DOMAIN"

# Step 4: Restore SSL nginx config and restart
echo "[4/4] Restoring HTTPS nginx config..."
cp nginx/nginx.conf.ssl nginx/nginx.conf
rm -f nginx/nginx.conf.ssl
docker compose restart nginx

echo ""
echo "=== SSL Setup Complete! ==="
echo "Visit: https://$DOMAIN"
echo ""
echo "Certificate auto-renewal is handled by the certbot container."
