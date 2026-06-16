import os
import sqlite3
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from typing import Optional

import jwt
from dotenv import load_dotenv
from fastapi import Depends, FastAPI, HTTPException
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from fastapi.staticfiles import StaticFiles
from passlib.context import CryptContext
from pydantic import BaseModel, Field, field_validator

load_dotenv()

# Numele variabilelor de mediu rămân cele din materialul de laborator / platformele cloud.
CHEIE_SECRETA = os.environ.get("SECRET_KEY", "cheie-dev-schimbati-in-productie")
ALGORITM_JWT = os.environ.get("ALGORITHM", "HS256")
EXPIRARE_TOKEN_MINUTE = int(os.environ.get("EXPIRARE_TOKEN_MINUTE", "60"))
CALE_BAZA_DATE = os.environ.get("DATABASE_PATH")
if not CALE_BAZA_DATE:
    CALE_BAZA_DATE = "/tmp/sarcini.db" if os.environ.get("VERCEL") else "sarcini.db"

context_parola = CryptContext(schemes=["bcrypt"], deprecated="auto")
schema_oauth2 = OAuth2PasswordBearer(tokenUrl="autentificare")


def initializeaza_baza_date():
    director_baza_date = os.path.dirname(CALE_BAZA_DATE)
    if director_baza_date:
        os.makedirs(director_baza_date, exist_ok=True)

    conexiune = sqlite3.connect(CALE_BAZA_DATE)
    conexiune.execute("PRAGMA foreign_keys = ON")
    conexiune.execute("""
        CREATE TABLE IF NOT EXISTS utilizatori (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT UNIQUE NOT NULL,
            parola_hash TEXT NOT NULL,
            data_crearii TEXT NOT NULL
        )
    """)
    conexiune.execute("""
        CREATE TABLE IF NOT EXISTS sarcini (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            titlu TEXT NOT NULL,
            descriere TEXT,
            finalizata INTEGER DEFAULT 0,
            data_crearii TEXT NOT NULL,
            utilizator_id INTEGER NOT NULL,
            FOREIGN KEY (utilizator_id) REFERENCES utilizatori(id)
        )
    """)
    conexiune.commit()
    conexiune.close()


def obtine_conexiune_baza_date():
    conexiune = sqlite3.connect(CALE_BAZA_DATE, check_same_thread=False)
    conexiune.row_factory = sqlite3.Row
    try:
        conexiune.execute("PRAGMA foreign_keys = ON")
        yield conexiune
    finally:
        conexiune.close()


@asynccontextmanager
async def durata_de_viata(app: FastAPI):
    initializeaza_baza_date()
    yield


# Variabila trebuie să rămână "app" deoarece comanda de pornire este: uvicorn main:app
app = FastAPI(title="Gestionar de sarcini", version="1.0.0", lifespan=durata_de_viata)


class UtilizatorInregistrare(BaseModel):
    email: str = Field(min_length=5, max_length=100)
    parola: str = Field(min_length=8, max_length=100)

    @field_validator("email")
    @classmethod
    def valideaza_email(cls, valoare: str) -> str:
        if "@" not in valoare or "." not in valoare.split("@")[-1]:
            raise ValueError("Adresa de email nu este validă.")
        return valoare.lower().strip()


class SarcinaCreare(BaseModel):
    titlu: str = Field(min_length=1, max_length=200)
    descriere: Optional[str] = Field(default=None, max_length=1000)


class SarcinaActualizare(BaseModel):
    titlu: Optional[str] = Field(default=None, min_length=1, max_length=200)
    descriere: Optional[str] = Field(default=None, max_length=1000)
    finalizata: Optional[bool] = None


def transforma_rand_sarcina_in_dictionar(rand: sqlite3.Row) -> dict:
    date_sarcina = dict(rand)
    date_sarcina["finalizata"] = bool(date_sarcina["finalizata"])
    return date_sarcina


def hasheaza_parola(parola: str) -> str:
    return context_parola.hash(parola)


def verifica_parola(parola: str, parola_hash: str) -> bool:
    return context_parola.verify(parola, parola_hash)


def creeaza_token(date_token: dict) -> str:
    date_token_copie = date_token.copy()
    date_token_copie["exp"] = datetime.now(timezone.utc) + timedelta(minutes=EXPIRARE_TOKEN_MINUTE)
    return jwt.encode(date_token_copie, CHEIE_SECRETA, algorithm=ALGORITM_JWT)


def obtine_utilizator_curent(
    token: str = Depends(schema_oauth2),
    baza_date: sqlite3.Connection = Depends(obtine_conexiune_baza_date),
):
    try:
        continut_token = jwt.decode(token, CHEIE_SECRETA, algorithms=[ALGORITM_JWT])
        email: str | None = continut_token.get("sub")
        if not email:
            raise HTTPException(status_code=401, detail="Token invalid.")
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expirat. Autentificați-vă din nou.")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Token invalid.")

    utilizator = baza_date.execute("SELECT * FROM utilizatori WHERE email = ?", (email,)).fetchone()
    if not utilizator:
        raise HTTPException(status_code=401, detail="Utilizatorul nu există.")
    return utilizator


@app.get("/healthz")
def verifica_stare_aplicatie():
    return {"status": "ok"}


@app.post("/inregistrare", status_code=201)
def inregistrare(
    utilizator: UtilizatorInregistrare,
    baza_date: sqlite3.Connection = Depends(obtine_conexiune_baza_date),
):
    utilizator_existent = baza_date.execute(
        "SELECT id FROM utilizatori WHERE email = ?",
        (utilizator.email,),
    ).fetchone()
    if utilizator_existent:
        raise HTTPException(status_code=400, detail="Adresa de email este deja înregistrată.")

    baza_date.execute(
        "INSERT INTO utilizatori (email, parola_hash, data_crearii) VALUES (?, ?, ?)",
        (
            utilizator.email,
            hasheaza_parola(utilizator.parola),
            datetime.now().isoformat(timespec="seconds"),
        ),
    )
    baza_date.commit()
    return {"mesaj": f"Utilizatorul {utilizator.email} a fost înregistrat cu succes."}


@app.post("/autentificare")
def autentificare(
    formular: OAuth2PasswordRequestForm = Depends(),
    baza_date: sqlite3.Connection = Depends(obtine_conexiune_baza_date),
):
    email = formular.username.lower().strip()
    utilizator = baza_date.execute("SELECT * FROM utilizatori WHERE email = ?", (email,)).fetchone()
    if not utilizator or not verifica_parola(formular.password, utilizator["parola_hash"]):
        raise HTTPException(status_code=401, detail="Email sau parolă incorectă.")

    token = creeaza_token({"sub": utilizator["email"]})
    # Denumirile access_token și token_type sunt păstrate pentru compatibilitate OAuth2/FastAPI.
    return {"access_token": token, "token_type": "bearer"}


@app.get("/utilizatori/eu")
def obtine_utilizator_autentificat(utilizator_curent=Depends(obtine_utilizator_curent)):
    return {
        "id": utilizator_curent["id"],
        "email": utilizator_curent["email"],
        "data_crearii": utilizator_curent["data_crearii"],
    }


@app.get("/sarcini")
def obtine_sarcini(
    doar_nefinalizate: bool = False,
    baza_date: sqlite3.Connection = Depends(obtine_conexiune_baza_date),
    utilizator_curent=Depends(obtine_utilizator_curent),
):
    if doar_nefinalizate:
        randuri_sarcini = baza_date.execute(
            "SELECT * FROM sarcini WHERE utilizator_id = ? AND finalizata = 0 ORDER BY id DESC",
            (utilizator_curent["id"],),
        ).fetchall()
    else:
        randuri_sarcini = baza_date.execute(
            "SELECT * FROM sarcini WHERE utilizator_id = ? ORDER BY id DESC",
            (utilizator_curent["id"],),
        ).fetchall()
    return [transforma_rand_sarcina_in_dictionar(rand) for rand in randuri_sarcini]


@app.get("/sarcini/{sarcina_id}")
def obtine_sarcina(
    sarcina_id: int,
    baza_date: sqlite3.Connection = Depends(obtine_conexiune_baza_date),
    utilizator_curent=Depends(obtine_utilizator_curent),
):
    sarcina = baza_date.execute(
        "SELECT * FROM sarcini WHERE id = ? AND utilizator_id = ?",
        (sarcina_id, utilizator_curent["id"]),
    ).fetchone()
    if not sarcina:
        raise HTTPException(status_code=404, detail="Sarcina nu a fost găsită.")
    return transforma_rand_sarcina_in_dictionar(sarcina)


@app.post("/sarcini", status_code=201)
def creeaza_sarcina(
    sarcina: SarcinaCreare,
    baza_date: sqlite3.Connection = Depends(obtine_conexiune_baza_date),
    utilizator_curent=Depends(obtine_utilizator_curent),
):
    cursor = baza_date.execute(
        "INSERT INTO sarcini (titlu, descriere, data_crearii, utilizator_id) VALUES (?, ?, ?, ?)",
        (
            sarcina.titlu.strip(),
            sarcina.descriere,
            datetime.now().isoformat(timespec="seconds"),
            utilizator_curent["id"],
        ),
    )
    baza_date.commit()
    sarcina_noua = baza_date.execute("SELECT * FROM sarcini WHERE id = ?", (cursor.lastrowid,)).fetchone()
    return transforma_rand_sarcina_in_dictionar(sarcina_noua)


@app.put("/sarcini/{sarcina_id}")
def actualizeaza_sarcina(
    sarcina_id: int,
    date_actualizare: SarcinaActualizare,
    baza_date: sqlite3.Connection = Depends(obtine_conexiune_baza_date),
    utilizator_curent=Depends(obtine_utilizator_curent),
):
    sarcina = baza_date.execute(
        "SELECT * FROM sarcini WHERE id = ? AND utilizator_id = ?",
        (sarcina_id, utilizator_curent["id"]),
    ).fetchone()
    if not sarcina:
        raise HTTPException(status_code=404, detail="Sarcina nu a fost găsită.")

    date_sarcina = dict(sarcina)
    titlu_nou = date_actualizare.titlu.strip() if date_actualizare.titlu is not None else date_sarcina["titlu"]
    descriere_noua = date_actualizare.descriere if date_actualizare.descriere is not None else date_sarcina["descriere"]
    finalizata_noua = int(date_actualizare.finalizata) if date_actualizare.finalizata is not None else date_sarcina["finalizata"]

    baza_date.execute(
        "UPDATE sarcini SET titlu = ?, descriere = ?, finalizata = ? WHERE id = ? AND utilizator_id = ?",
        (titlu_nou, descriere_noua, finalizata_noua, sarcina_id, utilizator_curent["id"]),
    )
    baza_date.commit()
    sarcina_actualizata = baza_date.execute("SELECT * FROM sarcini WHERE id = ?", (sarcina_id,)).fetchone()
    return transforma_rand_sarcina_in_dictionar(sarcina_actualizata)


@app.patch("/sarcini/{sarcina_id}/finalizeaza")
@app.patch("/sarcini/{sarcina_id}/finaliza")
def finalizeaza_sarcina(
    sarcina_id: int,
    baza_date: sqlite3.Connection = Depends(obtine_conexiune_baza_date),
    utilizator_curent=Depends(obtine_utilizator_curent),
):
    sarcina = baza_date.execute(
        "SELECT * FROM sarcini WHERE id = ? AND utilizator_id = ?",
        (sarcina_id, utilizator_curent["id"]),
    ).fetchone()
    if not sarcina:
        raise HTTPException(status_code=404, detail="Sarcina nu a fost găsită.")

    baza_date.execute(
        "UPDATE sarcini SET finalizata = 1 WHERE id = ? AND utilizator_id = ?",
        (sarcina_id, utilizator_curent["id"]),
    )
    baza_date.commit()
    sarcina_actualizata = baza_date.execute("SELECT * FROM sarcini WHERE id = ?", (sarcina_id,)).fetchone()
    return transforma_rand_sarcina_in_dictionar(sarcina_actualizata)


@app.delete("/sarcini/{sarcina_id}")
def sterge_sarcina(
    sarcina_id: int,
    baza_date: sqlite3.Connection = Depends(obtine_conexiune_baza_date),
    utilizator_curent=Depends(obtine_utilizator_curent),
):
    sarcina = baza_date.execute(
        "SELECT * FROM sarcini WHERE id = ? AND utilizator_id = ?",
        (sarcina_id, utilizator_curent["id"]),
    ).fetchone()
    if not sarcina:
        raise HTTPException(status_code=404, detail="Sarcina nu a fost găsită.")

    baza_date.execute(
        "DELETE FROM sarcini WHERE id = ? AND utilizator_id = ?",
        (sarcina_id, utilizator_curent["id"]),
    )
    baza_date.commit()
    return {"mesaj": f"Sarcina cu ID-ul {sarcina_id} a fost ștearsă."}


# Ultimul rând de rute: servește interfața web din folderul static.
app.mount("/", StaticFiles(directory="static", html=True), name="static")
