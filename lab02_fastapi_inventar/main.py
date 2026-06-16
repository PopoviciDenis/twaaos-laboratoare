from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI(title="Gestiune inventar", version="1.0.0")


class Produs(BaseModel):
    id: int = Field(gt=0)
    nume: str = Field(min_length=1, max_length=100)
    pret: float = Field(ge=0)
    stoc: int = Field(default=0, ge=0)


inventar: list[Produs] = []


@app.get("/")
def radacina():
    return {"status": "activ", "mesaj": "API Gestiune inventar"}


@app.get("/produse")
def obtine_toate_produsele(stoc_minim: int | None = None):
    if stoc_minim is None:
        return inventar
    return [produs for produs in inventar if produs.stoc >= stoc_minim]


@app.get("/produse/{produs_id}")
def obtine_produs(produs_id: int):
    for produs in inventar:
        if produs.id == produs_id:
            return produs
    raise HTTPException(status_code=404, detail=f"Produsul cu ID-ul {produs_id} nu a fost găsit.")


@app.post("/produse", status_code=201)
def adauga_produs(produs: Produs):
    for produs_existent in inventar:
        if produs_existent.id == produs.id:
            raise HTTPException(status_code=400, detail="Există deja un produs cu acest ID.")
    inventar.append(produs)
    return produs


@app.put("/produse/{produs_id}")
def actualizeaza_produs(produs_id: int, produs_actualizat: Produs):
    for index, produs in enumerate(inventar):
        if produs.id == produs_id:
            produs_actualizat.id = produs_id
            inventar[index] = produs_actualizat
            return produs_actualizat
    raise HTTPException(status_code=404, detail=f"Produsul cu ID-ul {produs_id} nu a fost găsit.")


@app.delete("/produse/{produs_id}")
def sterge_produs(produs_id: int):
    for index, produs in enumerate(inventar):
        if produs.id == produs_id:
            produs_sters = inventar.pop(index)
            return {"mesaj": f"Produsul cu ID-ul {produs_id} a fost șters.", "produs": produs_sters}
    raise HTTPException(status_code=404, detail=f"Produsul cu ID-ul {produs_id} nu a fost găsit.")
