/* Pure evidence-field check; no filesystem/network or execution. */
export function assessRecovery(e) {
  if (!e || typeof e !== "object" || Array.isArray(e)) throw new TypeError("Evidence object required");
  const issues = [];
  const count = (x) => Number.isSafeInteger(x) && x >= 0;
  const timestamp = (x) => typeof x === "string" && /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z$/.test(x) && Number.isFinite(Date.parse(x)) ? Date.parse(x) : null;
  const archiveTime = timestamp(e.snapshotUtc), activationTime = timestamp(e.latestActivationUtc);
  if (archiveTime === null || activationTime === null) issues.push("TIMESTAMP_UNCONFIRMED");
  else if (archiveTime < activationTime && e.postSnapshotDeltaVerified !== true) issues.push("POST_SNAPSHOT_ACTIVATION_NOT_ACCOUNTED");
  if (!count(e.expectedParts) || e.expectedParts === 0 || !count(e.verifiedParts) || e.verifiedParts !== e.expectedParts || e.wholeArchiveDigestVerified !== true) issues.push("ARCHIVE_INTEGRITY_UNPROVEN");
  if (e.storageAudienceVerified !== true) issues.push("STORAGE_AUDIENCE_UNPROVEN");
  if (e.publicContentSanitized !== true) issues.push("PUBLIC_CONTENT_SANITIZATION_UNPROVEN");
  if (e.fullSourceVerified !== true || e.catalogDatabaseVerified !== true) issues.push("BODY_NOT_RESTORED");
  if (e.freshHostExecutionVerified !== true) issues.push("FRESH_HOST_EXECUTION_UNPROVEN");
  if (e.baselineReconciliationVerified !== true) issues.push("BASELINE_RECONCILIATION_UNPROVEN");
  const inventory = {};
  for (const key of ["registeredWebRoutes","localNativeEntries","offlineCalculationIds","catalogReferences","reportedInvocable"]) {
    const value = e.inventory?.[key];
    inventory[key] = count(value) ? value : null;
  }
  if (Object.values(inventory).some(x => x === null)) issues.push("INVENTORY_PARTIAL");
  if (e.distinctExecutionReceiptsVerified !== true) issues.push("DISTINCT_EXECUTABLE_COUNT_UNPROVEN");
  return { disposition: issues.length ? "HOLD" : "EVIDENCE_FIELDS_COMPLETE_REVIEW_REQUIRED", issues, inventory, combinedExecutableCount: null, note: "This checks provided evidence fields only. No archive, permissions, execution, or authenticity is verified by this function." };
}
