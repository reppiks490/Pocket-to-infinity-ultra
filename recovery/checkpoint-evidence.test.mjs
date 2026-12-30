import assert from 'node:assert/strict';
import { assessRecovery } from './checkpoint-evidence.mjs';
const cases = [
  [
    "snapshot predates activation",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 0,
      "inventory": {
        "registeredWebRoutes": 1000,
        "offlineCalculationIds": 83,
        "reportedInvocable": 1954
      }
    },
    "POST_SNAPSHOT_ACTIVATION_NOT_ACCOUNTED"
  ],
  [
    "missing archive",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 0,
      "inventory": {
        "registeredWebRoutes": 1000,
        "offlineCalculationIds": 83,
        "reportedInvocable": 1954
      }
    },
    "ARCHIVE_INTEGRITY_UNPROVEN"
  ],
  [
    "body not recovered",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 0,
      "inventory": {
        "registeredWebRoutes": 1000,
        "offlineCalculationIds": 83,
        "reportedInvocable": 1954
      }
    },
    "BODY_NOT_RESTORED"
  ],
  [
    "fresh host not proved",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 0,
      "inventory": {
        "registeredWebRoutes": 1000,
        "offlineCalculationIds": 83,
        "reportedInvocable": 1954
      }
    },
    "FRESH_HOST_EXECUTION_UNPROVEN"
  ],
  [
    "storage audience unproved",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 0,
      "inventory": {
        "registeredWebRoutes": 1000,
        "offlineCalculationIds": 83,
        "reportedInvocable": 1954
      }
    },
    "STORAGE_AUDIENCE_UNPROVEN"
  ],
  [
    "baseline reconciliation missing",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 0,
      "inventory": {
        "registeredWebRoutes": 1000,
        "offlineCalculationIds": 83,
        "reportedInvocable": 1954
      }
    },
    "BASELINE_RECONCILIATION_UNPROVEN"
  ],
  [
    "unknown inventory stays null",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 0,
      "inventory": {
        "registeredWebRoutes": 1000,
        "offlineCalculationIds": 83,
        "reportedInvocable": 1954
      }
    },
    "INVENTORY_PARTIAL"
  ],
  [
    "no distinct receipts",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 0,
      "inventory": {
        "registeredWebRoutes": 1000,
        "offlineCalculationIds": 83,
        "reportedInvocable": 1954
      }
    },
    "DISTINCT_EXECUTABLE_COUNT_UNPROVEN"
  ],
  [
    "bad timestamp",
    {
      "snapshotUtc": "tomorrow",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 18,
      "inventory": {
        "registeredWebRoutes": 1000,
        "localNativeEntries": 0,
        "offlineCalculationIds": 83,
        "catalogReferences": 8326,
        "reportedInvocable": 1954
      },
      "postSnapshotDeltaVerified": true,
      "wholeArchiveDigestVerified": true,
      "fullSourceVerified": true,
      "catalogDatabaseVerified": true,
      "freshHostExecutionVerified": true,
      "baselineReconciliationVerified": true,
      "distinctExecutionReceiptsVerified": true,
      "storageAudienceVerified": true,
      "publicContentSanitized": true
    },
    "TIMESTAMP_UNCONFIRMED"
  ],
  [
    "wrong part count",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 17,
      "inventory": {
        "registeredWebRoutes": 1000,
        "localNativeEntries": 0,
        "offlineCalculationIds": 83,
        "catalogReferences": 8326,
        "reportedInvocable": 1954
      },
      "postSnapshotDeltaVerified": true,
      "wholeArchiveDigestVerified": true,
      "fullSourceVerified": true,
      "catalogDatabaseVerified": true,
      "freshHostExecutionVerified": true,
      "baselineReconciliationVerified": true,
      "distinctExecutionReceiptsVerified": true,
      "storageAudienceVerified": true,
      "publicContentSanitized": true
    },
    "ARCHIVE_INTEGRITY_UNPROVEN"
  ],
  [
    "unproved delta",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 18,
      "inventory": {
        "registeredWebRoutes": 1000,
        "localNativeEntries": 0,
        "offlineCalculationIds": 83,
        "catalogReferences": 8326,
        "reportedInvocable": 1954
      },
      "postSnapshotDeltaVerified": false,
      "wholeArchiveDigestVerified": true,
      "fullSourceVerified": true,
      "catalogDatabaseVerified": true,
      "freshHostExecutionVerified": true,
      "baselineReconciliationVerified": true,
      "distinctExecutionReceiptsVerified": true,
      "storageAudienceVerified": true,
      "publicContentSanitized": true
    },
    "POST_SNAPSHOT_ACTIVATION_NOT_ACCOUNTED"
  ],
  [
    "invalid count",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 18,
      "inventory": {
        "registeredWebRoutes": 1000,
        "localNativeEntries": 0,
        "offlineCalculationIds": -1,
        "catalogReferences": 8326,
        "reportedInvocable": 1954
      },
      "postSnapshotDeltaVerified": true,
      "wholeArchiveDigestVerified": true,
      "fullSourceVerified": true,
      "catalogDatabaseVerified": true,
      "freshHostExecutionVerified": true,
      "baselineReconciliationVerified": true,
      "distinctExecutionReceiptsVerified": true,
      "storageAudienceVerified": true,
      "publicContentSanitized": true
    },
    "INVENTORY_PARTIAL"
  ],
  [
    "public content not sanitized",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 18,
      "inventory": {
        "registeredWebRoutes": 1000,
        "localNativeEntries": 0,
        "offlineCalculationIds": 83,
        "catalogReferences": 8326,
        "reportedInvocable": 1954
      },
      "postSnapshotDeltaVerified": true,
      "wholeArchiveDigestVerified": true,
      "fullSourceVerified": true,
      "catalogDatabaseVerified": true,
      "freshHostExecutionVerified": true,
      "baselineReconciliationVerified": true,
      "distinctExecutionReceiptsVerified": true,
      "storageAudienceVerified": true,
      "publicContentSanitized": false
    },
    "PUBLIC_CONTENT_SANITIZATION_UNPROVEN"
  ],
  [
    "complete synthetic evidence",
    {
      "snapshotUtc": "2026-12-30T02:18:38Z",
      "latestActivationUtc": "2026-12-30T02:50:00Z",
      "expectedParts": 18,
      "verifiedParts": 18,
      "inventory": {
        "registeredWebRoutes": 1000,
        "localNativeEntries": 0,
        "offlineCalculationIds": 83,
        "catalogReferences": 8326,
        "reportedInvocable": 1954
      },
      "postSnapshotDeltaVerified": true,
      "wholeArchiveDigestVerified": true,
      "fullSourceVerified": true,
      "catalogDatabaseVerified": true,
      "freshHostExecutionVerified": true,
      "baselineReconciliationVerified": true,
      "distinctExecutionReceiptsVerified": true,
      "storageAudienceVerified": true,
      "publicContentSanitized": true
    },
    null
  ]
];
for (const [name,input,expected] of cases) {
  const out=assessRecovery(input);
  assert.equal(out.combinedExecutableCount,null,name);
  if(expected) {assert.ok(out.issues.includes(expected),name); assert.equal(out.disposition,'HOLD',name);}
  else {assert.deepEqual(out.issues,[],name);assert.equal(out.disposition,'EVIDENCE_FIELDS_COMPLETE_REVIEW_REQUIRED',name);}
}
console.log(`${cases.length} evidence-field controls passed`);
