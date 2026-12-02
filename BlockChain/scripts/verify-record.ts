import { network } from "hardhat";
import { getAddress, isAddress, isHex } from "viem";

function required(name: string): string {
  const value = process.env[name]?.trim();
  if (!value) throw new Error("Set " + name + " in this terminal before running the script.");
  return value;
}

const addressInput = required("INTEGRITY_LOG_ADDRESS");
const patientId = BigInt(required("PATIENT_ID"));
const recordHash = required("RECORD_HASH");

if (!isAddress(addressInput, { strict: false })) throw new Error("INTEGRITY_LOG_ADDRESS must be a 0x-prefixed 20-byte EVM address.");
const address = getAddress(addressInput);
if (patientId <= 0n) throw new Error("PATIENT_ID must be a positive integer.");
if (!isHex(recordHash, { size: 32 })) {
  throw new Error("RECORD_HASH must be a 32-byte hex hash, including the 0x prefix.");
}

const { viem } = await network.create({ network: "localhost" });
const contract = await viem.getContractAt("IntegrityLog", address);
const [storedHash, timestamp, loggedBy, exists] = await contract.read.getRecord([patientId]);
const matches = await contract.read.verifyRecord([patientId, recordHash]);

console.log("Record ID: " + patientId);
console.log("Exists: " + exists);
console.log("Stored hash: " + storedHash);
console.log("Logged at (Unix seconds): " + timestamp);
console.log("Logged by: " + loggedBy);
console.log("Hash matches: " + matches);

if (!matches) process.exitCode = 1;
