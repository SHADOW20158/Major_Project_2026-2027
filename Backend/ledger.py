import hashlib
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from models import LedgerBlock

# The "previous hash" used by the very first block, which has no parent.
GENESIS_HASH = "0" * 64


# Returns the SHA-256 hash of a block's contents.
def compute_block_hash(patient_id, event_type, record_hash, timestamp, prev_hash) -> str:
    content = f"{patient_id}|{event_type}|{record_hash}|{timestamp}|{prev_hash}"
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


# Appends a new block to the end of the ledger and returns it.
def add_block(db: Session, patient_id: int, event_type: str, record_hash: str) -> LedgerBlock:
    # Find the latest block so the new block can point back to it
    last = db.query(LedgerBlock).order_by(LedgerBlock.id.desc()).first()
    prev_hash = last.block_hash if last else GENESIS_HASH

    timestamp = datetime.now(timezone.utc).isoformat()
    block_hash = compute_block_hash(patient_id, event_type, record_hash, timestamp, prev_hash)

    block = LedgerBlock(
        patient_id=patient_id,
        event_type=event_type,
        record_hash=record_hash,
        timestamp=timestamp,
        prev_hash=prev_hash,
        block_hash=block_hash,
    )
    db.add(block)
    db.commit()
    db.refresh(block)
    return block


# Walks through the whole chain and checks every block.
# A block is valid if it points to the previous block's hash
# and its own hash matches its contents.
def validate_chain(db: Session) -> dict:
    blocks = db.query(LedgerBlock).order_by(LedgerBlock.id.asc()).all()
    expected_prev = GENESIS_HASH

    for b in blocks:
        recomputed = compute_block_hash(
            b.patient_id, b.event_type, b.record_hash, b.timestamp, b.prev_hash
        )
        if b.prev_hash != expected_prev or b.block_hash != recomputed:
            return {"valid": False, "broken_at_block": b.id, "total_blocks": len(blocks)}
        expected_prev = b.block_hash

    return {"valid": True, "broken_at_block": None, "total_blocks": len(blocks)}