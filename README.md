# MIC-SAGE

A Django-based information assistant for DVR & Dr. HS MIC College of Technology. The responsive landing page includes the supplied campus photo, college contact and location details, official links, and a source-linked FAQ chat.

The assistant uses curated FAQ intent matching; it is not connected to a generative AI model. It avoids inventing current admissions, fee, exam, results, or placement information and directs users to official sources.

Visitors can leave an anonymous rating and optional comment. Signed-in users can opt in to linking their account for follow-up. The staff dashboard uses local VADER NLP to estimate English-comment sentiment; feedback text is not sent to an external AI service.

## Run locally (Windows)

From the project directory:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000).

## Render deployment

The included `render.yaml` defines a free Docker web service. In Render, create a Blueprint from this repository and apply the configuration. Render generates `DJANGO_SECRET_KEY`; the service runs database migrations on startup and serves collected static assets through WhiteNoise.

The free service uses SQLite on ephemeral storage. User accounts and chat history may be lost when Render restarts or redeploys the service. Do not use the free instance for production student records; persistent data requires a persistent disk or managed database.

Set `DJANGO_ALLOWED_HOSTS` to the deployed host if it is not a `*.onrender.com` domain. Keep `DJANGO_DEBUG=false` and never commit `.env` files or database files.

### Create the first administrator on the free Render plan

Free Render web services do not provide Shell or SSH access. To create an admin without putting credentials in source control:

1. In the Render Dashboard, open the `mic-sage` service and go to **Environment**.
2. Add `MIC_ADMIN_USERNAME` and `MIC_ADMIN_PASSWORD`; optionally add `MIC_ADMIN_EMAIL`. Set a strong, unique password directly in Render and never share it in chat.
3. Save changes and wait for the service to redeploy. On startup, migrations run first and the bootstrap command creates the staff superuser if it does not already exist.
4. Sign in at `/admin-login/` with the exact username and password you configured.

The bootstrap command is a no-op when the variables are unset, never logs the password, does not overwrite existing staff passwords, and refuses to promote an existing student account. Keep these environment variables configured on the free plan: if its ephemeral SQLite database is reset, startup can recreate the admin. This does not make student or chat data persistent.

Student sign-in, registration, and staff access use a shared account navigation. Student sign-in can keep a session for 14 days when requested; otherwise it ends when the browser closes. Passwords can be revealed while entering them, and registration continues to enforce Django's server-side password rules.

The staff workspace includes tabbed student, conversation, and feedback views. Feedback summaries show ratings and approximate sentiment categories; staff should read comments directly rather than treat automated sentiment as authoritative.

## Official information sources

- [MIC official website](https://www.mictech.edu.in/)
- [MIC examinations portal](https://exams.mictech.ac.in/Login.aspx)
- [MIC contact page](https://www.mictech.edu.in/contact)
- [MIC campus gallery](https://www.mictech.edu.in/gallery)

Confirm time-sensitive details with the college. Never enter passwords or private exam information in the chatbot.

## Tests

```powershell
python manage.py test chatbot
```
