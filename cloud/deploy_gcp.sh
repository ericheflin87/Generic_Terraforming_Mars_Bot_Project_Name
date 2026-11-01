#!/bin/bash
# Deploy TMBot to a Google Cloud Always-Free e2-micro VM (us-east1). Run after: gcloud auth login && gcloud config set project PROJECT
# Usage: TMBOT_PASSWORD=... ./cloud/deploy_gcp.sh
set -euo pipefail
cd "$(dirname "$0")/.."
: "${TMBOT_PASSWORD:?set TMBOT_PASSWORD}"
VM=${VM:-tmbot}; ZONE=${ZONE:-us-east1-b}
gcloud services enable compute.googleapis.com
gcloud compute instances describe "$VM" --zone "$ZONE" >/dev/null 2>&1 || \
  gcloud compute instances create "$VM" --zone "$ZONE" --machine-type e2-micro \
    --image-family debian-12 --image-project debian-cloud --boot-disk-size 30GB --boot-disk-type pd-standard \
    --tags tmbot-web
gcloud compute firewall-rules describe tmbot-web >/dev/null 2>&1 || \
  gcloud compute firewall-rules create tmbot-web --allow tcp:80,tcp:443 --target-tags tmbot-web
tar czf /tmp/tmbot.tgz tmbot rules data cloud
gcloud compute scp /tmp/tmbot.tgz "$VM":/tmp/ --zone "$ZONE"
IP=$(gcloud compute instances describe "$VM" --zone "$ZONE" --format='get(networkInterfaces[0].accessConfigs[0].natIP)')
HOST="${IP//./-}.sslip.io"
gcloud compute ssh "$VM" --zone "$ZONE" --command "set -e
sudo apt-get update -qq && sudo apt-get install -y -qq python3 caddy
id tmbot >/dev/null 2>&1 || sudo useradd -r -m tmbot
sudo mkdir -p /opt/tm-bot /var/lib/tmbot && sudo tar xzf /tmp/tmbot.tgz -C /opt/tm-bot && sudo chown -R tmbot /var/lib/tmbot
echo 'TMBOT_PASSWORD=$TMBOT_PASSWORD' | sudo tee /etc/tmbot.env >/dev/null && sudo chmod 600 /etc/tmbot.env
sudo cp /opt/tm-bot/cloud/tmbot.service /etc/systemd/system/ && sudo systemctl daemon-reload && sudo systemctl enable --now tmbot && sudo systemctl restart tmbot
printf '%s {\n  reverse_proxy 127.0.0.1:8080\n}\n' $HOST | sudo tee /etc/caddy/Caddyfile >/dev/null && sudo systemctl restart caddy"
echo "Open https://$HOST  (any username, password = TMBOT_PASSWORD)"
