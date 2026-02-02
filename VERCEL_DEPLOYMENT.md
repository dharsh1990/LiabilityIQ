# Deploying LiabilityIQ to Vercel

This guide will help you deploy the LiabilityIQ Flask application to Vercel.

## Prerequisites

1. A Vercel account (sign up at https://vercel.com)
2. Vercel CLI installed (`npm i -g vercel`)
3. Git repository (GitHub, GitLab, or Bitbucket)

## Important Considerations

⚠️ **Vercel Serverless Limitations:**
- **Ephemeral File System**: Files written to disk are temporary and will be lost between function invocations
- **Execution Time Limits**: Free tier has 10-second timeout, Pro has 60 seconds
- **Memory Limits**: 1024 MB on free tier
- **Cold Starts**: First request may be slower

**For LiabilityIQ:**
- Generated claims and dossiers will NOT persist between deployments
- PDF generation may be slow for large documents
- Consider using external storage (S3, database) for production

## Deployment Steps

### Option 1: Deploy via Vercel Dashboard (Recommended)

1. **Push your code to GitHub/GitLab/Bitbucket**
   ```bash
   git add .
   git commit -m "Prepare for Vercel deployment"
   git push origin main
   ```

2. **Go to Vercel Dashboard**
   - Visit https://vercel.com/new
   - Import your Git repository
   - Vercel will auto-detect Python

3. **Configure Environment Variables**
   - Go to Project Settings → Environment Variables
   - Add: `OPENAI_API_KEY` (if using AI features)
   - Add any other required environment variables

4. **Deploy**
   - Click "Deploy"
   - Wait for build to complete
   - Your app will be live!

### Option 2: Deploy via Vercel CLI

1. **Install Vercel CLI**
   ```bash
   npm i -g vercel
   ```

2. **Login to Vercel**
   ```bash
   vercel login
   ```

3. **Deploy**
   ```bash
   vercel
   ```
   
   Follow the prompts:
   - Link to existing project? No (first time)
   - Project name: liabilityiq (or your choice)
   - Directory: ./
   - Override settings? No

4. **Set Environment Variables**
   ```bash
   vercel env add OPENAI_API_KEY
   # Enter your API key when prompted
   ```

5. **Deploy to Production**
   ```bash
   vercel --prod
   ```

## Configuration Files

The following files are already configured:

- `vercel.json` - Vercel configuration
- `api/index.py` - Serverless function entry point
- `.vercelignore` - Files to exclude from deployment
- `requirements.txt` - Python dependencies

## Environment Variables

Set these in Vercel Dashboard → Project Settings → Environment Variables:

- `OPENAI_API_KEY` - Your OpenAI API key (if using AI features)

## Post-Deployment

1. **Test the deployment**
   - Visit your Vercel URL
   - Test claim generation
   - Test claim processing

2. **Monitor Function Logs**
   - Go to Vercel Dashboard → Your Project → Functions
   - Check logs for any errors

3. **Set up Custom Domain** (Optional)
   - Go to Project Settings → Domains
   - Add your custom domain

## Troubleshooting

### Issue: Import errors
- **Solution**: Ensure all `src/` modules are properly imported
- Check that `api/index.py` has correct path setup

### Issue: File not found errors
- **Solution**: Remember Vercel has ephemeral file system
- Consider using external storage for persistent data

### Issue: Timeout errors
- **Solution**: 
  - Upgrade to Pro plan for longer timeouts
  - Optimize PDF generation
  - Consider async processing

### Issue: Memory errors
- **Solution**:
  - Reduce PDF complexity
  - Optimize document processing
  - Upgrade plan for more memory

## Production Recommendations

For production use, consider:

1. **External Storage**: Use AWS S3, Google Cloud Storage, or database for:
   - Generated claim files
   - PDF documents
   - Dossier HTML files

2. **Database**: Use PostgreSQL/MongoDB for:
   - Claim metadata
   - User sessions
   - Configuration

3. **Background Jobs**: Use Vercel Cron or external service for:
   - Long-running processing
   - Scheduled tasks

4. **Caching**: Use Vercel Edge Caching or Redis for:
   - Frequently accessed data
   - Static assets

## Support

- Vercel Docs: https://vercel.com/docs
- Python Runtime: https://vercel.com/docs/concepts/functions/serverless-functions/runtimes/python
- Community: https://github.com/vercel/vercel/discussions
