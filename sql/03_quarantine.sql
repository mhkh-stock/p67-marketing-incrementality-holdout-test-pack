-- Quarantine counts by reason; must match planted_defects ledger.
SELECT quarantine_reason, COUNT(*) AS n
FROM quarantine
GROUP BY quarantine_reason
ORDER BY quarantine_reason;
