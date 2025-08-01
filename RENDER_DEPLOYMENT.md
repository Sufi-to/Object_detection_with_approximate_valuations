# 🚀 Render Deployment Guide

## Quick Deploy to Render

### Option 1: One-Click Deploy (Recommended)
[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/Sufi-to/orion-africa-credit-scoring)

### Option 2: Manual Deployment

1. **Fork/Clone this repository** to your GitHub account

2. **Create a new Web Service on Render:**
   - Connect your GitHub repository
   - Choose "orion-africa-credit-scoring" repo

3. **Configure the service:**
   ```
   Name: orion-africa-api
   Runtime: Python 3
   Build Command: ./render_build.sh
   Start Command: ./render_start.sh
   ```

4. **Set Environment Variables:**
   ```
   HOST=0.0.0.0
   PORT=8000
   REDIS_URL=redis://localhost:6379
   MAX_FILE_SIZE=10485760
   ALLOWED_EXTENSIONS=.jpg,.jpeg,.png,.gif,.bmp,.webp
   ```

5. **Deploy!** 🚀

## 🔧 Configuration Options

### Free Tier Deployment
- Uses in-memory Redis (restarts will clear data)
- SQLite database (file-based)
- Single instance

### Production Deployment
- Add Render Redis addon: `REDIS_URL=redis://red-xxx:6379`
- Add PostgreSQL database: `DATABASE_URL=postgresql://...`
- Scale to multiple instances

## 📋 Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `HOST` | Server host | `0.0.0.0` |
| `PORT` | Server port | `8000` |
| `REDIS_URL` | Redis connection URL | `redis://localhost:6379` |
| `MAX_FILE_SIZE` | Max upload size (bytes) | `10485760` (10MB) |
| `ALLOWED_EXTENSIONS` | Allowed file extensions | `.jpg,.jpeg,.png,.gif,.bmp,.webp` |

## 🧪 Testing Your Deployment

After deployment, test these endpoints:

```bash
# Health check
curl https://your-app.onrender.com/health

# Upload test image
curl -X POST https://your-app.onrender.com/analysis/create_batch \
  -F "user_id=test_user" \
  -F "files=@test_image.jpg"
```

## 🔍 Monitoring

- **Logs**: Available in Render dashboard
- **Health**: `/health` endpoint
- **Metrics**: Built into Render dashboard

## 🆙 Upgrading to Production

1. **Add Redis addon** in Render dashboard
2. **Add PostgreSQL database** for persistence
3. **Update environment variables** to use managed services
4. **Scale to Starter plan** or higher for better performance

## 🐛 Troubleshooting

### Common Issues:

1. **Build fails**: Check `render_build.sh` permissions
2. **Redis connection**: Verify `REDIS_URL` environment variable
3. **File uploads**: Ensure upload directory permissions
4. **Import errors**: Check Python path in start script

### Logs:
```bash
# View logs in Render dashboard or via CLI
render logs -s your-service-id
```

## 📞 Support

- Create an issue in the repository
- Check Render documentation
- Review application logs
