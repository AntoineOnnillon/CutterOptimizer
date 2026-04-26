# 📦 Guide de déploiement production

Instructions pour déployer Cutter Optimizer en environnement production.

## Prérequis production

- Serveur Linux (Ubuntu 20.04+ recommandé)
- Docker + Docker Compose
- Domaine avec SSL/TLS
- Base de données (optionnel v1.1+)
- Monitoring (optionnel)

## 1. Préparation du serveur

### SSH sur serveur

```bash
ssh user@your-server.com
```

### Installer Docker

```bash
# Debian/Ubuntu
sudo apt-get update
sudo apt-get install -y docker.io docker-compose nginx

# Démarrer Docker
sudo systemctl enable docker
sudo systemctl start docker
```

## 2. Cloner et configurer projet

```bash
# Créer répertoire app
mkdir -p /opt/cutter-optimizer
cd /opt/cutter-optimizer

# Clone repo
git clone <repo-url> .

# Ou récupérer dossier
scp -r local/CutterOptimizer/* user@server:/opt/cutter-optimizer/
```

### Configuration production

```bash
# Créer .env
cat > .env << EOF
ENV=production
LOG_LEVEL=warning
API_HOST=0.0.0.0
API_PORT=8000
EOF

# Créer .env frontend
cat > frontend/.env << EOF
REACT_APP_API_URL=https://your-domain.com/api
REACT_APP_ENV=production
EOF
```

## 3. Nginx reverse proxy

### Configuration Nginx

```bash
sudo tee /etc/nginx/sites-available/cutter-optimizer << EOF
upstream backend {
    server backend:8000;
}

upstream frontend {
    server frontend:3000;
}

server {
    listen 80;
    server_name your-domain.com;
    
    # Redirect HTTP → HTTPS
    return 301 https://\$server_name\$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    ssl_certificate /etc/letsencrypt/live/your-domain.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/your-domain.com/privkey.pem;
    
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers HIGH:!aNULL:!MD5;
    ssl_prefer_server_ciphers on;
    
    # Frontend
    location / {
        proxy_pass http://frontend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade \$http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host \$host;
        proxy_cache_bypass \$http_upgrade;
    }
    
    # API
    location /api {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        
        # CORS
        add_header 'Access-Control-Allow-Origin' '*' always;
        add_header 'Access-Control-Allow-Methods' 'GET, POST, PUT, DELETE, OPTIONS' always;
        add_header 'Access-Control-Allow-Headers' 'Content-Type' always;
    }
}
EOF

# Activer site
sudo ln -s /etc/nginx/sites-available/cutter-optimizer /etc/nginx/sites-enabled/

# Test config
sudo nginx -t

# Reload
sudo systemctl reload nginx
```

### SSL avec Let's Encrypt

```bash
# Installer certbot
sudo apt-get install -y certbot python3-certbot-nginx

# Générer certificat
sudo certbot certonly --nginx -d your-domain.com

# Auto-renouvellement
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer
```

## 4. Docker Compose production

### docker-compose.prod.yml

```yaml
version: '3.8'

services:
  backend:
    build:
      context: ./backend
      dockerfile: Dockerfile
    container_name: cutter-backend-prod
    environment:
      - ENV=production
      - LOG_LEVEL=warning
    volumes:
      - ./backend/data:/app/data
    restart: always
    networks:
      - cutter-network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

  frontend:
    build:
      context: ./frontend
      dockerfile: Dockerfile
    container_name: cutter-frontend-prod
    restart: always
    networks:
      - cutter-network
    healthcheck:
      test: ["CMD", "wget", "--quiet", "--tries=1", "--spider", "http://localhost:3000/"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 40s

networks:
  cutter-network:
    driver: bridge
```

### Démarrage production

```bash
# Build
docker-compose -f docker-compose.prod.yml build

# Start
docker-compose -f docker-compose.prod.yml up -d

# Vérifier
docker-compose -f docker-compose.prod.yml ps
```

## 5. Monitoring & Logs

### Logs

```bash
# All services
docker-compose logs -f

# Backend only
docker-compose logs -f backend

# Export logs
docker-compose logs > logs.txt
```

### Health checks

```bash
# Vérifier backend
curl https://your-domain.com/api/health

# Vérifier frontend
curl https://your-domain.com/
```

## 6. Backups

### Backup données

```bash
# Créer archive
tar -czf cutter-backup-$(date +%Y%m%d).tar.gz backend/data/

# Sauvegarder
mkdir -p /backups
mv cutter-backup-*.tar.gz /backups/

# Automatiser (cron)
0 2 * * * cd /opt/cutter-optimizer && tar -czf /backups/backup-$(date +\%Y\%m\%d).tar.gz backend/data/ && find /backups -name 'backup-*' -mtime +30 -delete
```

### Restore

```bash
# Arrêter services
docker-compose down

# Restore archive
tar -xzf /backups/cutter-backup-YYYYMMDD.tar.gz

# Redémarrer
docker-compose -f docker-compose.prod.yml up -d
```

## 7. Mise à jour

### Update code

```bash
# Pull dernière version
git pull origin main

# Rebuild
docker-compose -f docker-compose.prod.yml build --no-cache

# Redémarrer
docker-compose -f docker-compose.prod.yml up -d
```

## 8. Monitoring avancé

### Prometheus + Grafana (optionnel)

```yaml
# Ajouter à docker-compose.prod.yml
prometheus:
  image: prom/prometheus
  volumes:
    - ./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml
  ports:
    - "9090:9090"

grafana:
  image: grafana/grafana
  ports:
    - "3001:3000"  # Note: 3000 est pris par notre app
  environment:
    - GF_SECURITY_ADMIN_PASSWORD=admin
```

## 9. Sécurité

### Checklist sécurité

- [ ] SSL/TLS configuré (Let's Encrypt)
- [ ] Firewall activé (UFW, Azure NSG, etc.)
- [ ] Ports fermés sauf 80/443
- [ ] Base de données sécurisée (v1.1+)
- [ ] Secrets non en hardcoded
- [ ] Logs centralisés
- [ ] Auto-backups configurés
- [ ] Monitoring actif

### Firewall exemple (UFW)

```bash
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp      # SSH
sudo ufw allow 80/tcp      # HTTP
sudo ufw allow 443/tcp     # HTTPS
sudo ufw enable
```

## 10. Scaling futur

### Ajouter base de données

```yaml
postgres:
  image: postgres:15
  environment:
    - POSTGRES_PASSWORD=secure_password
    - POSTGRES_DB=cutter_optimizer
  volumes:
    - postgres_data:/var/lib/postgresql/data
  restart: always

volumes:
  postgres_data:
```

### Load balancer

```bash
# Utiliser LB cloud (AWS ALB, Azure LB, etc.)
# Ou Nginx + plusieurs instances
```

## Dépannage production

### Conteneur crash

```bash
# Vérifier logs
docker-compose logs backend | tail -50

# Redémarrer service
docker-compose restart backend
```

### Mémoire insuffisante

```bash
# Vérifier utilisation
docker stats

# Limiter ressources (docker-compose.prod.yml)
services:
  backend:
    deploy:
      resources:
        limits:
          cpus: '1'
          memory: 1G
```

---

**Version** : 1.0.0  
**Last updated** : 2026-04-26  

Voir aussi : [README.md](README.md), [DOCKER-RUN.md](DOCKER-RUN.md)
