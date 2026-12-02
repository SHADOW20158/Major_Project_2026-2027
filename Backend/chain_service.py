"""Bridge the FastAPI backend to the local Hardhat IntegrityLog contract."""

import json
import os
import shutil
import subprocess
from pathlib import Path


BLOCKCHAIN_DIR = Path(__file__).resolve().parent.parent / "BlockChain"
RESULT_PREFIX = "CHAIN_RESULT:"


class ChainBridgeError(RuntimeError):
    """Raised when the local Hardhat node or contract cannot be reached."""


def _run_bridge(action: str, **values) -> dict:
    contract_address = os.getenv("INTEGRITY_LOG_ADDRESS", "").strip()
    if not contract_address:
        raise ChainBridgeError("Set INTEGRITY_LOG_ADDRESS in the backend terminal.")
    if not (BLOCKCHAIN_DIR / "node_modules").exists():
        raise ChainBridgeError("Blockchain dependencies are missing. Run npm install in BlockChain.")

    child_env = os.environ.copy()
    child_env["CHAIN_ACTION"] = action
    child_env["INTEGRITY_LOG_ADDRESS"] = contract_address
    for key, value in values.items():
        child_env[key] = str(value)

    npm = shutil.which("npm.cmd" if os.name == "nt" else "npm") or "npm"
    command = [npm, "run", "bridge:local"]
    try:
        # Windows runs npm.cmd through cmd.exe; shell=True is needed for .cmd files.
        completed = subprocess.run(
            command,
            cwd=BLOCKCHAIN_DIR,
            env=child_env,
            capture_output=True,
            text=True,
            timeout=45,
            check=False,
            shell=(os.name == "nt"),
        )
    except subprocess.TimeoutExpired as exc:
        raise ChainBridgeError("The local blockchain request timed out.") from exc
    except OSError as exc:
        raise ChainBridgeError("Could not start npm. Make sure Node.js and npm are installed.") from exc

    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "Hardhat bridge failed.").strip()
        raise ChainBridgeError(detail[-1200:])

    for line in reversed(completed.stdout.splitlines()):
        if line.startswith(RESULT_PREFIX):
            try:
                return json.loads(line[len(RESULT_PREFIX) :])
            except json.JSONDecodeError as exc:
                raise ChainBridgeError("Hardhat returned an invalid response.") from exc
    raise ChainBridgeError("Hardhat did not return a result. Check the local node and contract address.")


def get_chain_status() -> dict:
    return _run_bridge("status")


def log_record(patient_id: int, record_hash: str) -> dict:
    return _run_bridge(
        "log",
        CHAIN_PATIENT_ID=patient_id,
        CHAIN_RECORD_HASH="0x" + record_hash.removeprefix("0x"),
    )


def verify_record(patient_id: int, record_hash: str) -> dict:
    return _run_bridge(
        "verify",
        CHAIN_PATIENT_ID=patient_id,
        CHAIN_RECORD_HASH="0x" + record_hash.removeprefix("0x"),
    )
