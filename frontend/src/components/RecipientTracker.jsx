import React, { useEffect, useState } from "react";
import { fetchCampaigns, fetchCampaignRecipients } from "../services/api";

function friendlyError(e) {
  if (e.code === "ECONNABORTED" || e.message?.includes("timeout"))
    return "Request timed out — is the server running?";
  if (e.response) return `Server error ${e.response.status}`;
  return "Cannot reach backend";
}

export default function RecipientTracker() {
  const [campaigns, setCampaigns] = useState([]);
  const [selectedId, setSelectedId] = useState(null);
  const [recipients, setRecipients] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    fetchCampaigns()
      .then((data) => {
        setCampaigns(data);
        if (data.length > 0) setSelectedId(data[0].id);
        setError(null);
      })
      .catch((e) => setError(friendlyError(e)));
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    setError(null);
    fetchCampaignRecipients(selectedId)
      .then((data) => { setRecipients(data); setError(null); })
      .catch((e) => setError(friendlyError(e)))
      .finally(() => setLoading(false));
  }, [selectedId]);

  const StatusBadge = ({ ok, label }) => (
    <span style={{
      display: "inline-block", padding: "2px 10px", borderRadius: 99,
      fontSize: 11, fontWeight: 700,
      background: ok ? "#d1fae5" : "#f1f5f9",
      color: ok ? "#065f46" : "#94a3b8",
    }}>
      {ok ? "✓" : "–"} {label}
    </span>
  );

  return (
    <div>
      {error && (
        <div style={styles.errorBanner}>⚠ {error}</div>
      )}

      {/* Campaign selector */}
      <div style={styles.selectorRow}>
        <label style={styles.label}>Select Campaign</label>
        <select
          style={styles.select}
          value={selectedId || ""}
          onChange={(e) => setSelectedId(Number(e.target.value))}
        >
          {campaigns.map((c) => (
            <option key={c.id} value={c.id}>
              {c.name} — {new Date(c.created_at).toLocaleDateString()}
            </option>
          ))}
        </select>
      </div>

      {/* Summary row */}
      {recipients.length > 0 && (
        <div style={styles.summaryRow}>
          {[
            { label: "Total",      value: recipients.length,                                    color: "#4F46E5" },
            { label: "Opened",     value: recipients.filter((r) => r.is_opened).length,         color: "#10B981" },
            { label: "Replied",    value: recipients.filter((r) => r.is_replied).length,        color: "#F59E0B" },
            { label: "Follow-ups", value: recipients.filter((r) => r.followup_count > 0).length, color: "#8B5CF6" },
          ].map((s) => (
            <div key={s.label} style={{ ...styles.summaryCard, borderTop: `3px solid ${s.color}` }}>
              <div style={{ fontSize: 22, fontWeight: 800, color: s.color }}>{s.value}</div>
              <div style={{ fontSize: 12, color: "#64748b" }}>{s.label}</div>
            </div>
          ))}
        </div>
      )}

      {/* Table */}
      {loading ? (
        <div style={styles.empty}>Loading…</div>
      ) : recipients.length === 0 && !error ? (
        <div style={styles.empty}>No recipients found for this campaign.</div>
      ) : (
        <div style={styles.tableWrapper}>
          <table style={styles.table}>
            <thead>
              <tr>
                {["Name", "Email", "Sent At", "Opened", "Replied", "Follow-ups"].map((h) => (
                  <th key={h} style={styles.th}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {recipients.map((r, i) => (
                <tr key={r.id} style={{ background: i % 2 === 0 ? "#fff" : "#f8fafc" }}>
                  <td style={styles.td}>
                    <strong>{r.name}</strong>
                    {r.is_followup && <span style={styles.followupTag}> ↩ follow-up</span>}
                  </td>
                  <td style={styles.td}>{r.email}</td>
                  <td style={styles.td}>{r.sent_at ? new Date(r.sent_at).toLocaleString() : "—"}</td>
                  <td style={styles.td}>
                    <StatusBadge ok={r.is_opened} label={r.is_opened ? `×${r.open_count}` : "No"} />
                  </td>
                  <td style={styles.td}>
                    <StatusBadge ok={r.is_replied} label={r.is_replied ? "Yes" : "No"} />
                  </td>
                  <td style={styles.td}>
                    {r.followup_count > 0 ? (
                      <span style={styles.followupCount}>{r.followup_count} sent</span>
                    ) : (
                      <span style={{ color: "#cbd5e1", fontSize: 12 }}>—</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

const styles = {
  selectorRow: { display: "flex", alignItems: "center", gap: 12, marginBottom: 16 },
  label: { fontSize: 13, fontWeight: 600, color: "#475569", whiteSpace: "nowrap" },
  select: {
    flex: 1, padding: "8px 12px", border: "1px solid #e2e8f0",
    borderRadius: 8, fontSize: 14, outline: "none", background: "#fff",
  },
  summaryRow: { display: "flex", gap: 12, marginBottom: 16 },
  summaryCard: {
    flex: 1, background: "#fff", border: "1px solid #e2e8f0",
    borderRadius: 8, padding: "12px", textAlign: "center",
  },
  tableWrapper: { overflowX: "auto", borderRadius: 10, border: "1px solid #e2e8f0" },
  table: { width: "100%", borderCollapse: "collapse", fontSize: 13 },
  th: {
    padding: "10px 14px", background: "#f8fafc", fontWeight: 700,
    color: "#475569", textAlign: "left", borderBottom: "1px solid #e2e8f0", whiteSpace: "nowrap",
  },
  td: { padding: "10px 14px", color: "#334155", borderBottom: "1px solid #f1f5f9", whiteSpace: "nowrap" },
  followupTag: { fontSize: 10, color: "#8B5CF6", fontWeight: 600 },
  followupCount: {
    fontSize: 11, background: "#ede9fe", color: "#6d28d9",
    padding: "2px 8px", borderRadius: 99, fontWeight: 600,
  },
  empty: { padding: 40, textAlign: "center", color: "#94a3b8", fontSize: 14 },
  errorBanner: {
    background: "#FEF2F2", border: "1px solid #FCA5A5", borderRadius: 8,
    padding: "10px 14px", fontSize: 13, color: "#B91C1C", marginBottom: 14,
  },
};