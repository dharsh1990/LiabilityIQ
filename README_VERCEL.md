# Quick Vercel Deployment Guide

## Quick Start

1. **Install Vercel CLI** (if not already installed):
   ```bash
   npm i -g vercel
   ```

2. **Login to Vercel**:
   ```bash
   vercel login
   ```

3. **Deploy**:
   ```bash
   vercel
   ```

4. **Set Environment Variables** (if using AI features):
   ```bash
   vercel env add OPENAI_API_KEY
   ```

5. **Deploy to Production**:
   ```bash
   vercel --prod
   ```

## Files Created for Vercel

- ✅ `vercel.json` - Vercel configuration
- ✅ `api/index.py` - Serverless function entry point  
- ✅ `.vercelignore` - Files to exclude
- ✅ `VERCEL_DEPLOYMENT.md` - Detailed deployment guide

## Important Notes

⚠️ **Vercel Limitations:**
- Files are **ephemeral** - generated claims/dossiers won't persist
- Function timeout: 60 seconds (Pro plan) or 10 seconds (Free)
- Consider external storage (S3, database) for production

## Alternative: Deploy via GitHub

1. Push code to GitHub
2. Go to https://vercel.com/new
3. Import your repository
4. Vercel will auto-detect Python
5. Add environment variables in dashboard
6. Deploy!

See `VERCEL_DEPLOYMENT.md` for detailed instructions.
