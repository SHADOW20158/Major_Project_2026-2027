import hashlib

from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy.orm import Session

from database import Base, engine, SessionLocal
from models import Patient, LedgerBlock
from ledger import add_block, validate_chain
from predictor import predict_condition
from chain_service import ChainBridgeError, get_chain_status, log_record as log_record_on_chain, verify_record as verify_record_on_chain

# Create the patients and ledger tables in healthcare.db if they don't exist yet.
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Healthcare CDSS Backend", version="0.2.0")

# Allow the React dev server (any localhost port) to call this API.
app.add_middleware(
    CORSMiddleware,
    allow_origin_regex=r"http://(localhost|127\.0\.0\.1)(:\d+)?",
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

# Returns the SHA-256 fingerprint of a patient record's content.
def compute_hash(name: str, symptoms: str) -> str:
    content = f"{name}|{symptoms}"
    return hashlib.sha256(content.encode("utf-8")).hexdigest()

# Converts a patient row into a plain dictionary for the JSON response.
def patient_to_dict(p: Patient) -> dict:
    return {
        "id": p.id,
        "name": p.name,
        "symptoms": p.symptoms,
        "created_at": p.created_at.isoformat() if p.created_at else None,
        "record_hash": p.record_hash,
    }

# Converts a ledger block into a plain dictionary for the JSON response.
def block_to_dict(b: LedgerBlock) -> dict:
    return {
        "block_id": b.id,
        "patient_id": b.patient_id,
        "event_type": b.event_type,
        "record_hash": b.record_hash,
        "timestamp": b.timestamp,
        "prev_hash": b.prev_hash,
        "block_hash": b.block_hash,
    }

# Shape of the data expected when a new patient is submitted.
class PatientInput(BaseModel):
    name: str
    symptoms: str

# Root page, so the bare address does not show "Not Found".
@app.get("/")
def root():
    return {"message": "Healthcare CDSS backend is running", "docs": "/docs"}

# Confirms the server is alive.
@app.get("/health")
def health_check():
    return {"status": "ok"}

# Saves a new patient, hashes the record, and logs the event on the ledger.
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

    # Keep the existing local SQLite hash-chain audit trail.
    block = add_block(db, new_patient.id, "RECORD_CREATED", new_patient.record_hash)

    # Anchor only the record hash on the local Hardhat chain. The record itself
    # stays in SQLite. Save the patient even if Hardhat is unavailable so the
    # backend's ordinary database and ledger remain usable during a demo.
    on_chain = None
    on_chain_error = None
    try:
        on_chain = log_record_on_chain(new_patient.id, new_patient.record_hash)
    except ChainBridgeError as exc:
        on_chain_error = str(exc)

    return {
        "message": "Patient record saved to the backend and local ledger",
        "id": new_patient.id,
        "record_hash": new_patient.record_hash,
        "ledger_block_id": block.id,
        "block_hash": block.block_hash,
        "on_chain_tx": on_chain["transaction_hash"] if on_chain else None,
        "on_chain_block": on_chain["block_number"] if on_chain else None,
        "on_chain_error": on_chain_error,
    }

# Reports whether the local Hardhat node and deployed IntegrityLog contract respond.
@app.get("/chain/status")
def chain_status():
    try:
        return get_chain_status()
    except ChainBridgeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

# Compares the current backend record hash with the write-once hash on-chain.
@app.get("/chain/verify/{patient_id}")
def verify_chain_record(patient_id: int, db: Session = Depends(get_db)):
    patient = db.query(Patient).filter(Patient.id == patient_id).first()
    if patient is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    if not patient.record_hash:
        raise HTTPException(status_code=422, detail="Patient record has no hash to verify")

    try:
        result = verify_record_on_chain(patient.id, patient.record_hash)
    except ChainBridgeError as exc:
        raise HTTPException(status_code=503, detail=str(exc))

    integrity = (
        "UNANCHORED" if not result["exists"]
        else "OK" if result["hash_matches"]
        else "TAMPERED"
    )
    return {
        "id": patient.id,
        "exists": result["exists"],
        "on_chain_hash": result["stored_hash"],
        "current_hash": "0x" + patient.record_hash.removeprefix("0x"),
        "timestamp": result["timestamp"],
        "logged_by": result["logged_by"],
        "integrity": integrity,
    }

# Returns every saved patient.
@app.get("/patients")
def list_patients(db: Session = Depends(get_db)):
    return [patient_to_dict(p) for p in db.query(Patient).all()]

# Returns one patient by ID, or a 404 error if it does not exist.
@app.get("/patients/{patient_id}")
def get_patient(patient_id: int, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == patient_id).first()
    if p is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    return patient_to_dict(p)

# Returns every block in the ledger, oldest first.
@app.get("/ledger")
def get_ledger(db: Session = Depends(get_db)):
    blocks = db.query(LedgerBlock).order_by(LedgerBlock.id.asc()).all()
    return [block_to_dict(b) for b in blocks]

# Checks that the whole ledger chain is intact.
@app.get("/ledger/validate")
def validate_ledger(db: Session = Depends(get_db)):
    return validate_chain(db)

# Recomputes the record's hash and compares it with the hash on the ledger.
# The ledger is the source of truth, not the patients table.
@app.get("/verify/{patient_id}")
def verify_patient(patient_id: int, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == patient_id).first()
    if p is None:
        raise HTTPException(status_code=404, detail="Patient not found")

    block = (
        db.query(LedgerBlock)
        .filter(
            LedgerBlock.patient_id == patient_id,
            LedgerBlock.event_type == "RECORD_CREATED",
        )
        .order_by(LedgerBlock.id.asc())
        .first()
    )
    if block is None:
        raise HTTPException(status_code=404, detail="No ledger entry found for this patient")

    recomputed = compute_hash(p.name, p.symptoms)
    return {
        "id": p.id,
        "ledger_block_id": block.id,
        "ledger_hash": block.record_hash,
        "database_hash": p.record_hash,
        "recomputed_hash": recomputed,
        "integrity": "OK" if recomputed == block.record_hash else "TAMPERED",
    }

# TESTING ONLY: simulates unauthorized modification of a record.
# With cover_tracks=true it also overwrites the hash stored in the
# patients table, like an attacker hiding their change. The ledger
# still catches it because the original hash is on the ledger.
@app.post("/demo/tamper/{patient_id}")
def tamper_demo(patient_id: int, cover_tracks: bool = False, db: Session = Depends(get_db)):
    p = db.query(Patient).filter(Patient.id == patient_id).first()
    if p is None:
        raise HTTPException(status_code=404, detail="Patient not found")
    p.symptoms = p.symptoms + " (modified)"
    if cover_tracks:
        p.record_hash = compute_hash(p.name, p.symptoms)
    db.commit()
    return {"message": "Record modified (testing only)", "cover_tracks": cover_tracks}

# TESTING ONLY: corrupts one ledger block to show chain validation fails.
@app.post("/demo/tamper-block/{block_id}")
def tamper_block_demo(block_id: int, db: Session = Depends(get_db)):
    b = db.query(LedgerBlock).filter(LedgerBlock.id == block_id).first()
    if b is None:
        raise HTTPException(status_code=404, detail="Block not found")
    b.record_hash = "f" * 64
    db.commit()
    return {"message": "Ledger block modified (testing only)", "block_id": block_id}

# Input shape for the AI prediction endpoint.
class SymptomInput(BaseModel):
    symptoms: str

# Returns a preliminary AI triage suggestion for a symptom description.
@app.post("/predict")
def predict(data: SymptomInput):
    try:
        return predict_condition(data.symptoms)
    except FileNotFoundError:
        raise HTTPException(status_code=503, detail="AI model not found. Run AI_Module/train_eval.py first.")
