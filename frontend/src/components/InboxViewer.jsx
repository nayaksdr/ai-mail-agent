import React, { useEffect, useState, useCallback, useRef } from "react";
import { fetchInbox } from "../services/api";

const POLL_INTERVAL = 30_000;

export default function InboxViewer() {
  const [emails, setEmails] = useState([]);
  const [loading, setLoading] = useState(true);
  const [expanded, setExpanded] = useState(null);
  const [error, setError] = useState(null);
  const failureCount = useRef(0);

  const load = useCallback(() => {
    fetchInbox(0, 30)
      .then((data) => {
        setEmails(data);
        setError(null);
        failureCount.current = 0;
      })
      .catch((e) => {
        failureCount.current += 1;
        const msg =
          e.code === "ECONNABORTED" || e.message?.includes("timeout")
            ? "Request timed out — is the server running?"
            : e.response
            ? `Server error ${e.response.status}`
            : "Cannot reach backend";
        setError(msg);
      })
      .finally(() => setLoading(false));
  }, []);

  useEffect(() => {
    load();
    const t = setInterval(() => {
      // Stop polling after 3 consecutive failures
      if (failureCount.current >= 3) return;
      load();
    }, POLL_INTERVAL);
    return () => clearInterval(t);
  }, [load]);

  if (loading) return <div style={styles.empty}>Loading inbox…</div>;

  if (error && emails.length === 0) {
    return (
      <div style={styles.empty}>
        <div style={{ color: "#B91C1C", marginBottom: 12 }}>⚠ {error}</div>
        <button style={styles.retryBtn} onClick={() => { failureCount.current = 0; load(); }}>
          Retry
        </button>
      </div>
    );
  }

  if (emails.length === 0)
    return <div style={styles.empty}>📭 No incoming emails yet. They'll appear here automatically.</div>;

  return (
    <div>
      {error && (
        <div style={styles.errorBanner}>
          ⚠ {error}
          {failureCount.current >= 3 && " · Auto-refresh paused."}
          <button style={styles.retryBtn} onClick={() => { failureCount.current = 0; load(); }}>
            Retry
          </button>
        </div>
      )}
      <div style={styles.list}>
        {emails.map((e) => (
          <div key={e.id} style={styles.card}>
            <div
              style={styles.header}
              onClick={() => setExpanded(expanded === e.id ? null : e.id)}
            >
              <div>
                <span style={styles.sender}>{e.sender_name || e.sender_email}</span>
                <span style={styles.senderEmail}> &lt;{e.sender_email}&gt;</span>
                {e.in_reply_to_tracking_id && (
                  <span style={styles.replyBadge}>↩ Reply</span>
                )}
              </div>
              <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
                {e.auto_replied && <span style={styles.aiTag}>🤖 Auto-replied</span>}
                <span style={styles.date}>{new Date(e.received_at).toLocaleString()}</span>
                <span style={{ color: "#94a3b8" }}>{expanded === e.id ? "▲" : "▼"}</span>
              </div>
            </div>

            <div style={styles.subject}>{e.subject}</div>

            {expanded === e.id && (
              <div style={styles.body}>
                <div style={styles.section}>
                  <div style={styles.sectionLabel}>📨 Their message</div>
                  <pre style={styles.pre}>{e.body}</pre>
                </div>
                {e.auto_replied && e.auto_reply_body && (
                  <div style={{ ...styles.section, background: "#f0fdf4", borderLeft: "3px solid #10B981" }}>
                    <div style={styles.sectionLabel}>🤖 AI auto-reply sent</div>
                    <pre style={styles.pre}>{e.auto_reply_body}</pre>
                  </div>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

const styles = {
  list: { display: "flex", flexDirection: "column", gap: 10, maxHeight: 480, overflowY: "auto" },
  card: { border: "1px solid #e2e8f0", borderRadius: 10, overflow: "hidden" },
  header: {
    display: "flex", justifyContent: "space-between", alignItems: "flex-start",
    padding: "12px 16px", cursor: "pointer", background: "#fff", gap: 8,
  },
  sender: { fontWeight: 700, fontSize: 14, color: "#1e293b" },
  senderEmail: { fontSize: 12, color: "#64748b" },
  replyBadge: {
    marginLeft: 8, fontSize: 11, background: "#ede9fe", color: "#6d28d9",
    padding: "2px 7px", borderRadius: 99, fontWeight: 600,
  },
  aiTag: {
    fontSize: 11, background: "#d1fae5", color: "#065f46",
    padding: "2px 8px", borderRadius: 99, fontWeight: 600,
  },
  date: { fontSize: 12, color: "#94a3b8", whiteSpace: "nowrap" },
  subject: { padding: "0 16px 10px", fontSize: 13, color: "#475569", fontStyle: "italic", background: "#fff" },
  body: { padding: 16, background: "#f8fafc", display: "flex", flexDirection: "column", gap: 12 },
  section: { background: "#fff", border: "1px solid #e2e8f0", borderRadius: 8, padding: 12 },
  sectionLabel: { fontSize: 12, fontWeight: 700, color: "#64748b", marginBottom: 8 },
  pre: {
    margin: 0, whiteSpace: "pre-wrap", wordBreak: "break-word",
    fontSize: 13, color: "#334155", fontFamily: "inherit",
  },
  empty: { padding: 40, textAlign: "center", color: "#94a3b8", fontSize: 14 },
  errorBanner: {
    background: "#FEF2F2", border: "1px solid #FCA5A5", borderRadius: 8,
    padding: "10px 14px", fontSize: 13, color: "#B91C1C",
    display: "flex", alignItems: "center", gap: 10, marginBottom: 12,
  },
  retryBtn: {
    marginLeft: "auto", padding: "4px 12px", border: "1px solid #FCA5A5",
    borderRadius: 6, background: "#fff", color: "#B91C1C", cursor: "pointer",
    fontSize: 12, fontWeight: 600,
  },
};