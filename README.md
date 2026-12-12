# MIC-SAGE

A Django-based information assistant for DVR & Dr. HS MIC College of Technology. The responsive landing page includes the supplied campus photo, college contact and location details, official links, and a source-linked FAQ chat.

The assistant uses curated FAQ intent matching; it is not connected to a generative AI model. It avoids inventing current admissions, fee, exam, results, or placement information and directs users to official sources.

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

To create an administrator after deployment, open the Render service shell and run:

```text
python manage.py createsuperuser
```

The custom administrator login only accepts existing staff accounts; no default admin credentials are configured.

Student sign-in, registration, and staff access use a shared account navigation. Student sign-in can keep a session for 14 days when requested; otherwise it ends when the browser closes. Passwords can be revealed while entering them, and registration continues to enforce Django's server-side password rules.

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
