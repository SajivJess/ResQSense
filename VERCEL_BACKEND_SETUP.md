# Vercel Deployment Configuration for ResQSense Backend

## Vercel Project Settings

### Root Directory
```text
./
```
*(Keep as root since `vercel.json` references `backend/server.py`.)*

### Build Settings
- **Framework Preset**: Other
- **Build Command**: *(leave empty — Vercel handles Python automatically)*
- **Output Directory**: *(leave empty)*
- **Install Command**: `pip install -r backend/requirements.txt`

### Environment Variables

Add these in **Vercel Dashboard -> Settings -> Environment Variables**:

```env
GEMINI_API_KEY=your_gemini_api_key_here
SUPABASE_URL=https://your-project.supabase.co
SUPABASE_SERVICE_KEY=your_service_role_key_here
ALLOWED_ORIGINS=https://your-frontend.netlify.app,http://localhost:5173
ENVIRONMENT=production
```

## Files Included

1. `vercel.json` — Vercel serverless configuration
2. `backend/requirements.txt` — Python dependencies

## After Deployment

1. Copy your Vercel backend URL (e.g., `https://your-backend.vercel.app`).
2. Update your Netlify / frontend environment variable:
   ```env
   VITE_API_URL=https://your-backend.vercel.app
   ```
3. Redeploy the frontend.
