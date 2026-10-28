import hashlib

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import Base, engine, SessionLocal
from models import Patient

# Create the "patients" table in healthcare.db if it doesn't exist yet.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Healthcare CDSS Backend", version="0.1.0")

# Allow the React dev server to call this API from the browser.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# Gives each request its own database session and closes it afterward.
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

# Returns the SHA-256 fingerprint of a record's content.
def compute_hash(name: str, symptoms: str) -> str:
    content = f"{name}|{symptoms}"
    return hashlib.sha256(content.encode("utf-8")).hexdigest()

# Converts a database row into a plain dictionary for the JSON response.
def patient_to_dict(p: Patient) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "symptoms": p.symptoms,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "record_hash": p.record_hash,
    }

# Shape of the data expected when a new patient is submitted.
class PatientInput(BaseModel):
    name: str
    symptoms: str

# Root page, so the bare address no longer shows "Not Found".
@app.get("/")
def root():
    return {"message": "Healthcare CDSS backend is running", "docs": "/docs"}

# Confirms the server is alive.
@app.get("/health")
def health_check():
    return {"status": "ok"}

# Saves a new patient and stores a SHA-256 hash of the record.
@app.post("/patients")
def create_patient(data: PatientInput, db: Session = Depends(get_db)):
    new_patient = Patient(
        name=data.name,
        symptoms=data.symptoms,
        record_hash=compute_hash(data.name, data.symptoms),
    )
    db.add(new_patient)       # stage the new record
    db.commit()               # save it to the database
    db.refresh(new_patient)   # reload to get the auto-generated ID
    return {
        "message": "Patient record saved",
        "id": new_patient.id,
        "record_hash": new_patient.record_hash,
    }

# Returns every saved patient.
@app.get("/patients")
def list_patients(db: Session = Depends(get_db)):
    return [patient_to_dict(p) for p in db.query(Patient).all()]

# Returns one patient by ID, or a 404 error if it doesn't exist.
@app.get("/patients/{patient_id}")
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == patient_id).first()
    if p is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient_to_dict(p)

# Recomputes the hash from the current data and compares it with the stored one.
@app.get("/verify/{patient_id}")
def verify_patient(patient_id: int, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == patient_id).first()
    if p is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    recomputed = compute_hash(p.name, p.symptoms)
    return {
        "id": p.id,
        "stored_hash": p.record_hash,
        "recomputed_hash": recomputed,
        "integrity": "OK" if recomputed == p.record_hash else "TAMPERED",
    }

# TESTING ONLY: changes a record without updating its hash,
# to simulate unauthorized modification and show that /verify detects it.
@app.post("/demo/tamper/{patient_id}")
def tamper_demo(patient_id: int, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == patient_id).first()
    if p is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    p.symptoms = p.symptoms + " (modified)"
    db.commit()
    return {"message": "Record modified without updating its hash (testing only)"}