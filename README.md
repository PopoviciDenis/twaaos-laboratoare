# TWAAOS - Laboratoare RCC/SC

Acest repository conține rezolvări pentru laboratoarele TWAAOS:

- `lab02_fastapi_inventar/` - laboratorul 2: serviciu FastAPI simplu pentru gestiunea produselor în memorie.
- `gestionar_sarcini_final/` - aplicația finală pentru laboratoarele 3, 4, 5 și 7: FastAPI + SQLite + JWT + interfață web + deployment.
- `.gemini/` și `scripts/` - materiale pentru laboratorul 6: skill-uri Gemini CLI, comandă personalizată și agent headless.
- `docs/lab06_raport.md` - scurt raport explicativ pentru laboratorul 6.

## Rulare rapidă aplicație finală

```bash
cd gestionar_sarcini_final
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
python -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))" > .env
echo "ALGORITHM=HS256" >> .env
echo "EXPIRARE_TOKEN_MINUTE=60" >> .env
echo "DATABASE_PATH=sarcini.db" >> .env
uvicorn main:app --reload
```

Deschide în browser:

```text
http://127.0.0.1:8000
```

Swagger UI:

```text
http://127.0.0.1:8000/docs
```

## Deployment recomandat

Pentru cerințele cursului, varianta cea mai sigură este Render.com, deoarece materialul laboratorului 5 este construit pentru Render. Repository-ul include `render.yaml`.

Pentru Vercel există și `vercel.json`, dar SQLite pe Vercel este efemer și poate pierde datele. Pentru laborator este acceptabil dacă formularul cere doar link funcțional.


## Rulare rapidă pe Windows CMD

```cmd
cd gestionar_sarcini_final
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(32))" > .env
echo ALGORITHM=HS256>>.env
echo EXPIRARE_TOKEN_MINUTE=60>>.env
echo DATABASE_PATH=sarcini.db>>.env
python -m uvicorn main:app --reload
```

Deschide în browser: `http://127.0.0.1:8000`
