# Backup and Deployment Guide

## Overview
This guide covers the backup strategy and deployment configuration for the Orion Africa Credit Scoring application with persistent data storage.

## Directory Structure for Backups

```
orion-africa-credit-scoring/
├── data/                    # Host-mounted data directories
│   ├── postgres/           # PostgreSQL data (persistent)
│   └── redis/              # Redis data (persistent)
├── backups/                # Backup storage
│   ├── postgres/           # Database backups
│   ├── redis/              # Redis backups
│   └── uploads/            # Upload directory backups
├── uploads/                # User uploaded files
├── backup.sh              # Automated backup script
├── restore.sh             # Backup restore script
└── docker-compose.yml     # Updated with host mounting
```

## Changes Made to docker-compose.yml

### 1. Host Directory Mounting
- **PostgreSQL**: `./data/postgres:/var/lib/postgresql/data`
- **Redis**: `./data/redis:/data`
- **Backup Directories**: Added `/backups` mount points for all services

### 2. Benefits
- **Data Persistence**: Data survives container recreation
- **Easy Backups**: Direct access to data files from host
- **Portability**: Easy to move data between servers
- **Monitoring**: Can monitor disk usage directly on host

## Backup Scripts

### backup.sh
Automated backup script that creates:
- Compressed PostgreSQL database dumps
- Tar.gz archives of uploads directory
- Redis RDB snapshots
- Automatic cleanup of backups older than 7 days

Usage:
```bash
./backup.sh
```

### restore.sh
Interactive restore script supporting:
- Database restoration from specific backup
- Uploads directory restoration
- Full system restore from latest backups

Usage:
```bash
./restore.sh database orion_db_backup_20250905_120000.sql.gz
./restore.sh uploads uploads_backup_20250905_120000.tar.gz
./restore.sh all  # Restore latest backups
```

## Deployment to Digital Ocean

### 1. Server Preparation
```bash
# Install Docker and Docker Compose
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Create application directory
sudo mkdir -p /opt/orion-africa-credit-scoring
sudo chown $USER:$USER /opt/orion-africa-credit-scoring
```

### 2. Deploy Application
```bash
# Clone repository
cd /opt/orion-africa-credit-scoring
git clone https://github.com/your-username/orion-africa-credit-scoring.git .

# Create data directories
mkdir -p data/postgres data/redis backups/postgres backups/redis backups/uploads

# Set proper permissions
sudo chown -R 1000:1000 data/ uploads/ backups/

# Start services
docker-compose up -d
```

### 3. Setup Automated Backups
```bash
# Add to crontab for daily backups at 2 AM
crontab -e

# Add this line:
0 2 * * * cd /opt/orion-africa-credit-scoring && ./backup.sh >> /var/log/orion-backup.log 2>&1
```

### 4. Firewall Configuration
```bash
# Allow required ports
sudo ufw allow 22     # SSH
sudo ufw allow 8000   # FastAPI
sudo ufw allow 5555   # Flower (optional)
sudo ufw enable
```

## Monitoring and Maintenance

### Health Checks
```bash
# Check service status
docker-compose ps

# Check logs
docker-compose logs web
docker-compose logs postgres
docker-compose logs redis

# Check disk usage
df -h
du -sh data/ backups/
```

### Backup Verification
```bash
# List recent backups
ls -la backups/postgres/
ls -la backups/uploads/

# Test restore (use with caution)
./restore.sh database latest_backup_file.sql.gz
```

## Security Considerations

1. **Database Passwords**: Change default passwords in docker-compose.yml
2. **File Permissions**: Ensure proper ownership of data directories
3. **Backup Security**: Consider encrypting backup files for sensitive data
4. **Network Security**: Use firewall rules to restrict access
5. **SSL/TLS**: Configure reverse proxy (nginx) for HTTPS in production

## Disaster Recovery

### Full System Recovery
1. Install Docker and Docker Compose on new server
2. Clone repository
3. Copy backup files to new server
4. Run restore script for latest backups
5. Start services with docker-compose

### Partial Recovery
- **Database only**: Use `./restore.sh database <backup_file>`
- **Uploads only**: Use `./restore.sh uploads <backup_file>`

## Troubleshooting

### Common Issues
1. **Permission Denied**: Check file ownership and permissions
2. **Disk Space**: Monitor backup directory size and cleanup old backups
3. **Container Won't Start**: Check docker-compose logs for errors
4. **Database Connection**: Verify PostgreSQL service is healthy

### Log Files
- Application logs: `docker-compose logs web`
- Database logs: `docker-compose logs postgres`
- Backup logs: `/var/log/orion-backup.log`
