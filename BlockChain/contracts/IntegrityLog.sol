// SPDX-License-Identifier: MIT
pragma solidity ^0.8.34;

/// @title IntegrityLog
/// @notice Stores one write-once 32-byte commitment per application record ID.
/// @dev Never store patient names, symptoms, or other medical data on-chain.
contract IntegrityLog {
    struct Entry {
        bytes32 recordHash;
        uint64 timestamp;
        address loggedBy;
        bool exists;
    }

    address public owner;
    address public pendingOwner;

    mapping(uint256 patientId => Entry entry) private entries;

    error Unauthorized(address caller);
    error ZeroAddress();
    error InvalidPatientId();
    error EmptyRecordHash();
    error RecordAlreadyLogged(uint256 patientId);
    error NoOwnershipTransferPending();

    event RecordLogged(
        uint256 indexed patientId,
        bytes32 indexed recordHash,
        uint64 timestamp,
        address indexed loggedBy
    );
    event OwnershipTransferStarted(address indexed currentOwner, address indexed pendingOwner);
    event OwnershipTransferred(address indexed previousOwner, address indexed newOwner);
    event OwnershipTransferCancelled(address indexed currentOwner, address indexed cancelledOwner);

    modifier onlyOwner() {
        if (msg.sender != owner) revert Unauthorized(msg.sender);
        _;
    }

    constructor() {
        owner = msg.sender;
        emit OwnershipTransferred(address(0), msg.sender);
    }

    /// @notice Write a record commitment once. Only the owner can submit it.
    function logRecord(uint256 patientId, bytes32 recordHash) external onlyOwner {
        if (patientId == 0) revert InvalidPatientId();
        if (recordHash == bytes32(0)) revert EmptyRecordHash();
        if (entries[patientId].exists) revert RecordAlreadyLogged(patientId);

        uint64 loggedAt = uint64(block.timestamp);
        entries[patientId] = Entry({
            recordHash: recordHash,
            timestamp: loggedAt,
            loggedBy: msg.sender,
            exists: true
        });

        emit RecordLogged(patientId, recordHash, loggedAt, msg.sender);
    }

    /// @notice Start a two-step transfer so a typo cannot permanently lose write access.
    function transferOwnership(address newOwner) external onlyOwner {
        if (newOwner == address(0)) revert ZeroAddress();
        pendingOwner = newOwner;
        emit OwnershipTransferStarted(owner, newOwner);
    }

    /// @notice Complete an ownership transfer from the proposed new owner account.
    function acceptOwnership() external {
        if (msg.sender != pendingOwner) revert Unauthorized(msg.sender);

        address previousOwner = owner;
        owner = msg.sender;
        pendingOwner = address(0);
        emit OwnershipTransferred(previousOwner, msg.sender);
    }

    /// @notice Cancel a pending ownership transfer.
    function cancelOwnershipTransfer() external onlyOwner {
        address cancelledOwner = pendingOwner;
        if (cancelledOwner == address(0)) revert NoOwnershipTransferPending();
        pendingOwner = address(0);
        emit OwnershipTransferCancelled(owner, cancelledOwner);
    }

    /// @notice Return the stored commitment and audit metadata for a record ID.
    function getRecord(uint256 patientId)
        external
        view
        returns (bytes32 recordHash, uint64 timestamp, address loggedBy, bool exists)
    {
        Entry storage entry = entries[patientId];
        return (entry.recordHash, entry.timestamp, entry.loggedBy, entry.exists);
    }

    /// @notice Return true only when the record exists and its commitment matches.
    function verifyRecord(uint256 patientId, bytes32 candidateHash) external view returns (bool) {
        Entry storage entry = entries[patientId];
        return entry.exists && entry.recordHash == candidateHash;
    }
}
