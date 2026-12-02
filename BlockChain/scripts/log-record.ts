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
if (!isHex(recordHash, { size: 32 }) || /^0x0{64}$/i.test(recordHash)) {
  throw new Error("RECORD_HASH must be a non-zero 32-byte hex hash, including the 0x prefix.");
}

const { viem } = await network.create({ network: "localhost" });
const contract = await viem.getContractAt("IntegrityLog", address);
const transactionHash = await contract.write.logRecord([patientId, recordHash]);
const publicClient = await viem.getPublicClient();
const receipt = await publicClient.waitForTransactionReceipt({ hash: transactionHash });

console.log("Logged record ID " + patientId + ".");
console.log("Transaction: " + transactionHash);
console.log("Block: " + receipt.blockNumber);
