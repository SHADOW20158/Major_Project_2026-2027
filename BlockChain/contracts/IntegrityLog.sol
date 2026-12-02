// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

// IntegrityLog stores SHA-256 fingerprints of patient records.
// No medical data is ever stored on-chain, only IDs and hashes.
contract IntegrityLog {
    // The only account allowed to write to the log (the backend account)
    address public owner;

    // One log entry per patient record
    struct Entry {
        bytes32 recordHash;   // SHA-256 fingerprint (exactly 32 bytes)
        uint256 timestamp;    // block time when it was logged
        address sender;       // account that logged it
        bool exists;          // true once the record has been logged
    }

    // patientId => entry
    mapping(uint256 => Entry) private entries;

    // Event emitted every time a record is logged
    event RecordLogged(
        uint256 indexed patientId,
        bytes32 recordHash,
        uint256 timestamp,
        address indexed sender
    );

    // The account that deploys the contract becomes the owner
    constructor() {
        owner = msg.sender;
    }

    // Logs a record's hash. Write-once: an existing entry can never be changed.
    function logRecord(uint256 patientId, bytes32 recordHash) external {
        require(msg.sender == owner, "Only the owner can log records");
        require(!entries[patientId].exists, "Record already logged");
        entries[patientId] = Entry(recordHash, block.timestamp, msg.sender, true);
        emit RecordLogged(patientId, recordHash, block.timestamp, msg.sender);
    }

    // Returns the stored entry for a patient
    function getRecord(uint256 patientId)
        external
        view
        returns (bytes32, uint256, address, bool)
    {
        Entry memory e = entries[patientId];
        return (e.recordHash, e.timestamp, e.sender, e.exists);
    }

    // Returns true only if the given hash matches what was logged
    function verifyRecord(uint256 patientId, bytes32 recordHash)
        external
        view
        returns (bool)
    {
        Entry memory e = entries[patientId];
        return e.exists && e.recordHash == recordHash;
    }
}