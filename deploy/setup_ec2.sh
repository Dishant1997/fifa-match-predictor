#!/bin/bash
# EC2 Amazon Linux 2023 / Ubuntu 22.04 setup script
# Run once on a fresh instance.
set -euo pipefail

echo "=== Installing system dependencies ==="
sudo apt-get update -y
sudo apt-get install -y docker.io docker-compose nginx certbot python3-certbot-nginx git curl

sudo systemctl enable docker
sudo systemctl start docker
sudo usermod -aG docker $USER

echo "=== Cloning repo ==="
git clone https://github.com/YOUR_USERNAME/fifa-match-predictor.git
cd fifa-match-predictor

echo "=== Configuring environment ==="
cp .env.example .env
echo "Edit .env with your real API keys, then re-run deployment."
echo ""
echo "=== Next steps ==="
echo "1. nano .env                           # fill in all keys"
echo "2. docker-compose up -d               # start services"
echo "3. docker-compose exec api python -m pipeline.seed_historical"
echo "4. docker-compose exec api python models/train.py"
echo "5. docker-compose exec api python run_pipeline.py"
echo "6. sudo certbot --nginx -d your-domain.com"
