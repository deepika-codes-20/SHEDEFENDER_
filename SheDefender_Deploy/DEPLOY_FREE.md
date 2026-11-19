# SheDefender — free deployment (Firebase + Render + Neon)

This project has a React/Vite frontend and a Python Flask + SQLAlchemy backend. Firebase Hosting serves the frontend; Render runs the Python API; Neon supplies persistent PostgreSQL storage. Firebase Hosting alone cannot execute this Flask backend.

## Services and free-tier caveats

- Firebase Hosting: free Spark hosting quota is available for static files.
- Render: choose the Free web-service instance. It sleeps after 15 minutes without traffic; the first request after sleep can take about a minute. Its filesystem is temporary, so do not use SQLite for hosted data.
- Neon: create a Free PostgreSQL project and use its pooled connection string.
- Resend: configure its HTTPS email API. Render Free blocks outbound SMTP ports 25/465/587. A verified sending domain is needed to send to arbitrary recipients; Resend's test sender is restricted.

Free tiers and quotas can change. This setup is suitable for a student demo/prototype, not a safety-critical production service. Do not rely on it as an emergency-services system.

## 1. Push this project to GitHub

1. Create a new GitHub repository.
2. Upload the contents of this folder (the folder containing `backend`, `frontend`, `requirements.txt`, `render.yaml`, and `firebase.json`).
3. Do not upload `.env`, database files, `.venv`, or `node_modules`.

## 2. Create the persistent database on Neon

1. Sign up at https://neon.tech and create a Free PostgreSQL project.
2. Open **Connect** and copy the pooled connection string.
3. Keep it private. It will look like a PostgreSQL URL. Render will pass it as `DATABASE_URL`; the backend automatically converts `postgresql://` to the Psycopg 3 SQLAlchemy driver.
4. Do not use the local SQLite file for deployment. The application creates tables and applies its small compatibility migration when the API starts.

## 3. Create the email sender on Resend

1. Sign up at https://resend.com.
2. Add and verify a domain you control, following Resend's DNS instructions.
3. Create an API key.
4. Use a sender such as `SheDefender <noreply@your-verified-domain.com>` for `EMAIL_FROM`.
5. Keep the API key private. The app now sends OTP and SOS emails over the Resend HTTPS API. SMTP remains only as a local-development fallback.

## 4. Deploy the Flask API on Render

1. Sign up at https://render.com and connect your GitHub account.
2. Choose **New → Blueprint** and select the repository. Render reads `render.yaml` and creates the `shedefender-api` web service.
3. In the Render service's **Environment** page, fill these values:
   - `DATABASE_URL`: Neon pooled connection string.
   - `RESEND_API_KEY`: your Resend API key.
   - `EMAIL_FROM`: sender identity verified in Resend.
   - `CORS_ORIGINS`: temporarily set `http://localhost:5173,http://127.0.0.1:5173`. After Firebase deploy, replace this with both Firebase domains, comma-separated:
     `https://YOUR_PROJECT_ID.web.app,https://YOUR_PROJECT_ID.firebaseapp.com`
4. Save changes and wait for deployment.
5. Open `https://YOUR-RENDER-SERVICE.onrender.com/api/health`. It must return JSON with `"status": "healthy"`. Copy the Render service URL.

## 5. Build and deploy the React frontend to Firebase Hosting

Create a Firebase project at https://console.firebase.google.com (choose the no-cost Spark plan), then install Node.js (LTS) and Firebase CLI once. Open Command Prompt in this project folder:

```bat
npm.cmd install -g firebase-tools
firebase login
cd frontend
copy .env.production.example .env.production
```

Edit `frontend/.env.production` and replace the placeholder with your actual Render URL:

```env
VITE_API_URL=https://YOUR-RENDER-SERVICE.onrender.com
```

Then build and deploy from the project root:

```bat
cd ..
cd frontend
npm.cmd install
npm.cmd run build
cd ..
firebase use --add
firebase deploy --only hosting
```

When `firebase use --add` prompts you, select the Firebase project you created in the Firebase Console. The included `firebase.json` publishes `frontend/dist` and rewrites app routes to `index.html`.

Your frontend URL will be:
`https://YOUR_PROJECT_ID.web.app`

## 6. Allow the Firebase domain in the API

After Firebase deployment, go to Render → `shedefender-api` → Environment and set `CORS_ORIGINS` to:

```text
https://YOUR_PROJECT_ID.web.app,https://YOUR_PROJECT_ID.firebaseapp.com
```

If you use a custom domain, add it to the comma-separated list too. Save and redeploy the API.

## 7. Create the first Admin account

The admin bootstrap script must connect to the same Neon database as the deployed API.

1. On your Windows computer, create a private project-root `.env` file based on `.env.example`.
2. Put the same Neon `DATABASE_URL`, `RESEND_API_KEY`, `EMAIL_FROM`, and two new random secrets in it. Do not share or commit this file.
3. In Command Prompt at the project root, install Python dependencies if needed:

```bat
py -m pip install -r requirements.txt
py backend\bootstrap_admin.py
```

4. Follow the prompts and enter the OTP received by email. This creates the first Admin in the hosted Neon database. Do not run this script again once an Admin exists.

## 8. Final checks

- Open the Firebase URL and register a test user. Confirm the OTP arrives.
- Sign in and check the dashboard.
- Test incident reporting and admin review.
- Test SOS only with consenting test contacts and explain that this prototype does not contact police or emergency services.
- Check Render logs if an API call fails. The first API request after idle may be slow because the free service has slept.

## Important security notes

- Rotate any Gmail App Password or API key that was ever included in a shared ZIP, screenshot, source file, or public repository.
- Never commit `.env`, `.env.production`, credentials, database files, or tokens.
- The deployment archive deliberately excludes the uploaded local database and private environment file. It starts with a fresh hosted database.
- Free hosting is not an appropriate reliability guarantee for a real emergency response platform. Use a managed production database, always-on backend, monitoring, backups, and security review before real-world use.
