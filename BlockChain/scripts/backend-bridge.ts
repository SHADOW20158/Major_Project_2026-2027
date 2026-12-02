import { network } from "hardhat";
import { getAddress, isAddress, isHex } from "viem";

const RESULT_PREFIX = "CHAIN_RESULT:";

function required(name: string): string {
  const value = process.env[name]?.trim();
  if (!value) throw new Error(`Set ${name} before running the backend bridge.`);
  return value;
}

function contractAddress() {
  const input = required("INTEGRITY_LOG_ADDRESS");
  if (!isAddress(input, { strict: false })) {
    throw new Error("INTEGRITY_LOG_ADDRESS must be a 0x-prefixed 20-byte EVM address.");
  }
  return getAddress(input);
}

function recordHash() {
  const value = required("CHAIN_RECORD_HASH");
  if (!isHex(value, { size: 32 })) {
    throw new Error("CHAIN_RECORD_HASH must be a 0x-prefixed 32-byte hash.");
  }
  return value;
}

function patientId() {
  const value = BigInt(required("CHAIN_PATIENT_ID"));
  if (value <= 0n) throw new Error("CHAIN_PATIENT_ID must be a positive integer.");
  return value;
}

const action = required("CHAIN_ACTION");
const address = contractAddress();
const { viem } = await network.create({ network: "localhost" });
const publicClient = await viem.getPublicClient();

if (action === "status") {
  const [chainId, blockNumber, bytecode] = await Promise.all([
    publicClient.getChainId(),
    publicClient.getBlockNumber(),
    publicClient.getBytecode({ address }),
  ]);
  console.log(
    RESULT_PREFIX +
      JSON.stringify({
        connected: chainId === 31337 && Boolean(bytecode && bytecode !== "0x"),
        chain_id: chainId,
        block_number: Number(blockNumber),
        contract_address: address,
      }),
  );
} else if (action === "log") {
  const contract = await viem.getContractAt("IntegrityLog", address);
  const transactionHash = await contract.write.logRecord([patientId(), recordHash()]);
  const receipt = await publicClient.waitForTransactionReceipt({ hash: transactionHash });
  console.log(
    RESULT_PREFIX +
      JSON.stringify({ transaction_hash: transactionHash, block_number: Number(receipt.blockNumber) }),
  );
} else if (action === "verify") {
  const contract = await viem.getContractAt("IntegrityLog", address);
  const [storedHash, timestamp, loggedBy, exists] = await contract.read.getRecord([patientId()]);
  const matches = exists && storedHash.toLowerCase() === recordHash().toLowerCase();
  console.log(
    RESULT_PREFIX +
      JSON.stringify({
        exists,
        stored_hash: storedHash,
        timestamp: Number(timestamp),
        logged_by: loggedBy,
        hash_matches: matches,
      }),
  );
} else {
  throw new Error("CHAIN_ACTION must be status, log, or verify.");
}
