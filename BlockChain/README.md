# Healthcare CDSS integrity contract

This folder contains the Solidity integrity contract and a local Hardhat workflow. The contract stores one 32-byte record commitment per application record ID. It does not store names, symptoms, or other medical text.

> **Demo scope:** the FastAPI backend can connect to this local Hardhat chain when configured below. Its “Ledger” remains a separate SQLite hash chain. Use synthetic records only; do not submit real patient information to a public chain.

## Folder map

```text
BlockChain/
├── contracts/IntegrityLog.sol          Contract source
├── ignition/modules/IntegrityLog.ts    Repeatable deployment definition
├── scripts/log-record.ts               Write one record commitment
├── scripts/verify-record.ts            Read and compare a commitment
├── scripts/backend-bridge.ts           Backend chain status, write, and verify calls
├── hardhat.config.ts                   Compiler and local network settings
└── package.json                        Short commands for the workflow
```

## Requirements

- Node.js 22.13 or newer
- npm

From VS Code, open a terminal in the `BlockChain` folder. Install dependencies once and compile:

```powershell
npm install
npm run compile
```

## Run a local blockchain demo

### 1. Start the local chain

In terminal 1, from `BlockChain`:

```powershell
npm run node:local
```

Keep this terminal open. Hardhat prints local development accounts and private keys. These keys are public test keys for this local chain only; never fund or reuse them on a real network.

### 2. Deploy the contract

In terminal 2, also from `BlockChain`:

```powershell
npm run deploy:local
```

Copy the `IntegrityLog` address printed by Hardhat Ignition.

### 3. Log a synthetic record hash

In terminal 2, set the address, a positive demo ID, and a 32-byte sample hash:

```powershell
$env:INTEGRITY_LOG_ADDRESS = "PASTE_DEPLOYED_ADDRESS_HERE"
$env:PATIENT_ID = "1001"
$env:RECORD_HASH = "0x" + ("ab" * 32)
npm run log:local
```

The same ID can only be logged once. Use another ID to log another record.

### 4. Verify it

Keep the same three environment values in terminal 2, then run:

```powershell
npm run verify:local
```

Expected output includes `Exists: true` and `Hash matches: true`. To demonstrate a mismatch, set `RECORD_HASH` to a different 32-byte value and run the verify command again; it will print `Hash matches: false` and return a non-zero exit code.

## Connect the FastAPI and React prototype

Start the Hardhat node and deploy IntegrityLog as above. In the **same PowerShell terminal used to start FastAPI**, set the deployed address (the local Hardhat node exposes unlocked demo accounts to the backend bridge):

```powershell
$env:INTEGRITY_LOG_ADDRESS = "PASTE_DEPLOYED_ADDRESS_HERE"
```

Then start the backend from `Backend` and the frontend from `Frontend/Healthcare_frontend`. When you save a new synthetic patient in the dashboard, FastAPI writes its SHA-256 record hash to SQLite and submits that hash to IntegrityLog. The dashboard's `/chain/status` and `/chain/verify/{id}` requests then display chain state and verification. If Hardhat is unavailable, the patient still saves to SQLite and the UI reports that it was not anchored.

Restarting the local Hardhat node resets its chain state. Start a fresh node, deploy the contract again, update `INTEGRITY_LOG_ADDRESS`, and then start the backend. The hash written by this demo is derived from the entered name and symptoms; do not use real patient data with this unsalted demo hash.

## What the contract enforces

- Only `owner` can call `logRecord`.
- IDs must be positive and hashes must not be zero.
- Each ID can be written once; an existing hash cannot be overwritten.
- Ownership transfer requires the proposed account to accept it.
- `RecordLogged` gives indexers the ID, commitment, timestamp, and writer address.
- `getRecord` reads the stored commitment and audit metadata; `verifyRecord` compares a candidate hash.

## Privacy and real-data boundary

Never put medical text, names, or directly identifying patient IDs on a public chain. A plain hash of predictable text can sometimes be guessed. For any future connection to patient data, have the backend create a random per-record salt and store only a salted commitment on-chain; keep the salt and original record off-chain. Use synthetic data for this demo.

## Next integration step

The backend must connect to the same JSON-RPC endpoint, load this contract's ABI and address, and sign writes with the contract owner account. It then needs API routes for chain status and per-record verification. The React dashboard already calls `/chain/status` and `/chain/verify/{id}`, but those backend routes are not implemented yet.
