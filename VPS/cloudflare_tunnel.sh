#!/bin/bash
# ==============================
# Cloudflare Tunnel 설치 & 설정 (Proxmox 전용)
# ==============================

# 환경 변수
TUNNEL_NAME="home-tunnel"
DOMAIN="example.com"
PROXMOX_IP="192.168.0.10"
FASTAPI_IP="192.168.0.20"
FASTAPI_PORT="8000"
NAS_IP="192.168.0.30"
NAS_PORT="5000"
CONFIG_FILE="/etc/cloudflared/config.yml"

echo "1️⃣ Cloudflare 패키지 설치..."
curl -fsSL https://pkg.cloudflare.com/install.sh | sudo bash
sudo apt update
sudo apt install -y cloudflared jq

echo "2️⃣ Cloudflare 로그인..."
cloudflared tunnel login

echo "3️⃣ Tunnel 생성..."
cloudflared tunnel create $TUNNEL_NAME

echo "4️⃣ Cloudflare DNS 연결..."
cloudflared tunnel route dns $TUNNEL_NAME $DOMAIN

echo "5️⃣ Config 파일 생성..."
sudo mkdir -p /etc/cloudflared
sudo tee $CONFIG_FILE > /dev/null <<EOL
tunnel: $TUNNEL_NAME
credentials-file: /root/.cloudflared/$TUNNEL_NAME.json

ingress:
  - hostname: $DOMAIN
    service: https://$PROXMOX_IP:8006
    originRequest:
      noTLSVerify: true
  - hostname: api.$DOMAIN
    service: http://$FASTAPI_IP:$FASTAPI_PORT
  - hostname: nas.$DOMAIN
    service: http://$NAS_IP:$NAS_PORT
  - service: http_status:404
EOL

echo "6️⃣ systemd 서비스 설치 및 실행..."
sudo cloudflared service install
sudo systemctl enable cloudflared
sudo systemctl start cloudflared
sudo systemctl status cloudflared

echo "🎉 완료! 다음 URL로 접속 가능:"
echo "Proxmox: https://$DOMAIN"
echo "FastAPI: https://api.$DOMAIN"
echo "NAS: https://nas.$DOMAIN"
