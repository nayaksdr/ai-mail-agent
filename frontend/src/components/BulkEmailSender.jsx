/**
 * BulkEmailSender.jsx
 * Path: frontend/src/components/BulkEmailSender.jsx
 *
 * NO papaparse needed — uses native CSV parser.
 * Only one dependency required:
 *   npm install xlsx
 */

import React, { useState, useRef, useCallback } from "react";
import * as XLSX from "xlsx";
import { sendCampaign } from "../services/api";

// ── Native CSV parser (no papaparse needed) ───────────────────────────────────

function parseCSVText(text) {
  const lines = text.trim().split(/\r?\n/);
  if (lines.length < 2) throw new Error("CSV must have a header row and at least one data row.");

  // Parse a single CSV line respecting quoted fields
  const parseLine = (line) => {
    const result = [];
    let cur = "";
    let inQuotes = false;
    for (let i = 0; i < line.length; i++) {
      const ch = line[i];
      if (ch === '"') {
        if (inQuotes && line[i + 1] === '"') { cur += '"'; i++; }
        else inQuotes = !inQuotes;
      } else if (ch === "," && !inQuotes) {
        result.push(cur.trim());
        cur = "";
      } else {
        cur += ch;
      }
    }
    result.push(cur.trim());
    return result;
  };

  const headers = parseLine(lines[0]).map((h) => h.toLowerCase().replace(/^"|"$/g, "").trim());
  const rows = [];

  for (let i = 1; i < lines.length; i++) {
    if (!lines[i].trim()) continue;
    const values = parseLine(lines[i]);
    const row = {};
    headers.forEach((h, idx) => { row[h] = (values[idx] ?? "").replace(/^"|"$/g, "").trim(); });
    rows.push(row);
  }

  return rows;
}

function parseUploadedFile(file) {
  return new Promise((resolve, reject) => {
    const ext = file.name.split(".").pop().toLowerCase();

    if (ext === "csv") {
      const reader = new FileReader();
      reader.onload = (e) => {
        try { resolve(parseCSVText(e.target.result)); }
        catch (err) { reject(err); }
      };
      reader.onerror = () => reject(new Error("Failed to read file."));
      reader.readAsText(file);
    } else if (ext === "xlsx" || ext === "xls") {
      const reader = new FileReader();
      reader.onload = (e) => {
        try {
          const wb = XLSX.read(e.target.result, { type: "array" });
          const ws = wb.Sheets[wb.SheetNames[0]];
          const data = XLSX.utils.sheet_to_json(ws, { defval: "" });
          // Normalise headers to lowercase
          const normalised = data.map((r) =>
            Object.fromEntries(Object.entries(r).map(([k, v]) => [k.toLowerCase().trim(), String(v).trim()]))
          );
          resolve(normalised);
        } catch (err) { reject(err); }
      };
      reader.onerror = () => reject(new Error("Failed to read file."));
      reader.readAsArrayBuffer(file);
    } else {
      reject(new Error("Unsupported file. Please upload .csv, .xlsx or .xls"));
    }
  });
}

const initialForm = { campaign_name: "", subject: "", body: "" };

// ── Component ─────────────────────────────────────────────────────────────────

export default function BulkEmailSender({ onSent }) {
  const [form, setForm] = useState(initialForm);

  const [recipients, setRecipients] = useState([]);
  const [tab, setTab] = useState("manual"); // "manual" | "csv" | "file"

  // manual
  const [newName, setNewName] = useState("");
  const [newEmail, setNewEmail] = useState("");

  // paste csv
  const [csvInput, setCsvInput] = useState("");

  // file upload
  const [uploadedFile, setUploadedFile] = useState(null);
  const [fileError, setFileError] = useState("");
  const [dragging, setDragging] = useState(false);
  const fileInputRef = useRef();

  // send state
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  // ── form ──────────────────────────────────────────────────────────────────────

  const handleChange = (e) =>
    setForm((f) => ({ ...f, [e.target.name]: e.target.value }));

  // ── manual ────────────────────────────────────────────────────────────────────

  const addRecipient = () => {
    if (!newName.trim() || !newEmail.trim()) return;
    setRecipients((r) => [...r, { name: newName.trim(), email: newEmail.trim() }]);
    setNewName("");
    setNewEmail("");
  };

  // ── paste csv ─────────────────────────────────────────────────────────────────

  const importCSV = () => {
    const lines = csvInput.trim().split("\n");
    const parsed = lines
      .map((l) => {
        const parts = l.split(",");
        return parts.length >= 2 ? { name: parts[0].trim(), email: parts[1].trim() } : null;
      })
      .filter(Boolean);
    if (!parsed.length) { setError("No valid rows. Format: Name, email@example.com"); return; }
    setRecipients((r) => [...r, ...parsed]);
    setCsvInput("");
    setError("");
  };

  // ── file upload ───────────────────────────────────────────────────────────────

  const handleFile = useCallback(async (file) => {
    setFileError("");
    setUploadedFile(file);

    try {
      const rows = await parseUploadedFile(file);

      if (!rows.length) { setFileError("File is empty."); setUploadedFile(null); return; }

      const hasEmail = rows.every((r) => r.email);
      if (!hasEmail) { setFileError("Column 'email' is required in every row."); setUploadedFile(null); return; }

      const imported = rows.map((r) => ({
        name: r.name || r.first_name || "",
        email: r.email,
      }));

      setRecipients((prev) => {
        const existing = new Set(prev.map((r) => r.email));
        return [...prev, ...imported.filter((r) => !existing.has(r.email))];
      });
    } catch (err) {
      setFileError(err.message);
      setUploadedFile(null);
    }
  }, []);

  const onFileInput = (e) => { if (e.target.files[0]) handleFile(e.target.files[0]); };
  const onDrop = (e) => { e.preventDefault(); setDragging(false); if (e.dataTransfer.files[0]) handleFile(e.dataTransfer.files[0]); };
  const clearFile = (e) => {
    e.stopPropagation();
    setUploadedFile(null);
    setFileError("");
    if (fileInputRef.current) fileInputRef.current.value = "";
  };

  // ── send ──────────────────────────────────────────────────────────────────────

  const handleSend = async () => {
    if (!form.campaign_name || !form.subject || !form.body) {
      setError("Please fill in campaign name, subject and body.");
      return;
    }
    if (!recipients.length) { setError("Add at least one recipient."); return; }
    setError("");
    setLoading(true);

    try {
      const res = await sendCampaign({ ...form, recipients });
      setResult(res);
      setForm(initialForm);
      setRecipients([]);
      setUploadedFile(null);
      if (onSent) onSent();
    } catch (e) {
      setError(e?.response?.data?.detail || e?.response?.data?.message || e.message || "Send failed.");
    } finally {
      setLoading(false);
    }
  };

  const removeRecipient = (i) => setRecipients((r) => r.filter((_, idx) => idx !== i));

  // ── render ────────────────────────────────────────────────────────────────────

  return (
    <div style={st.wrapper}>

      {result && (
        <div style={st.successBanner}>
          ✅ <strong>{result.campaign_name}</strong> — {result.total_recipients} emails queued!
          {result.excel_export && (
            <><br /><span style={{ fontSize: 12, color: "#065f46" }}>Excel: {result.excel_export}</span></>
          )}
          <button style={st.dismissBtn} onClick={() => setResult(null)}>×</button>
        </div>
      )}

      {error && <div style={st.errorBanner}>{error}</div>}

      {/* Campaign Details */}
      <div style={st.grid2}>
        <div style={st.field}>
          <label style={st.label}>Campaign Name *</label>
          <input style={st.input} name="campaign_name" placeholder="e.g. Q2 Outreach" value={form.campaign_name} onChange={handleChange} />
        </div>
        <div style={st.field}>
          <label style={st.label}>Subject *</label>
          <input style={st.input} name="subject" placeholder="Email subject line" value={form.subject} onChange={handleChange} />
        </div>
      </div>

      <div style={st.field}>
        <label style={st.label}>Email Body *</label>
        <textarea
          style={{ ...st.input, height: 110, resize: "vertical" }}
          name="body"
          placeholder={"Hi {name},\n\nYour message here…"}
          value={form.body}
          onChange={handleChange}
        />
        <p style={st.hint}>
          Use <code style={st.code}>{"{name}"}</code> or <code style={st.code}>{"{email}"}</code> for personalisation.
        </p>
      </div>

      {/* Recipients header */}
      <div style={st.recipientHeader}>
        <span style={{ ...st.label, fontSize: 14 }}>
          Recipients <span style={st.badge}>{recipients.length}</span>
        </span>
        <div style={st.tabRow}>
          {[{ id: "manual", label: "✏ Manual" }, { id: "csv", label: "📋 Paste CSV" }, { id: "file", label: "📁 Upload File" }].map(({ id, label }) => (
            <button key={id} style={tab === id ? st.tabActive : st.tab} onClick={() => { setTab(id); setError(""); setFileError(""); }}>
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Manual tab */}
      {tab === "manual" && (
        <div style={st.grid3}>
          <input style={st.input} placeholder="Full Name" value={newName} onChange={(e) => setNewName(e.target.value)} onKeyDown={(e) => e.key === "Enter" && addRecipient()} />
          <input style={st.input} placeholder="email@example.com" value={newEmail} onChange={(e) => setNewEmail(e.target.value)} onKeyDown={(e) => e.key === "Enter" && addRecipient()} />
          <button style={st.addBtn} onClick={addRecipient}>+ Add</button>
        </div>
      )}

      {/* Paste CSV tab */}
      {tab === "csv" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <p style={st.hint}>One row per line: <code style={st.code}>Name, email@example.com</code></p>
          <textarea
            style={{ ...st.input, height: 80, fontFamily: "monospace", fontSize: 12 }}
            placeholder={"John Doe, john@acme.com\nJane Smith, jane@corp.com"}
            value={csvInput}
            onChange={(e) => setCsvInput(e.target.value)}
          />
          <button style={st.addBtn} onClick={importCSV}>Import</button>
        </div>
      )}

      {/* Upload File tab */}
      {tab === "file" && (
        <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
          <p style={st.hint}>
            Upload <strong>.csv</strong>, <strong>.xlsx</strong> or <strong>.xls</strong>.
            Must have an <code style={st.code}>email</code> column. Optional: <code style={st.code}>name</code>.
          </p>

          <div
            style={{ ...st.dropZone, ...(dragging ? st.dropZoneActive : {}), ...(fileError ? st.dropZoneError : {}) }}
            onClick={() => fileInputRef.current.click()}
            onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
            onDragLeave={() => setDragging(false)}
            onDrop={onDrop}
          >
            <input ref={fileInputRef} type="file" accept=".csv,.xlsx,.xls" style={{ display: "none" }} onChange={onFileInput} />

            {uploadedFile && !fileError ? (
              <div style={st.fileInfo}>
                <span style={{ fontSize: 26 }}>📄</span>
                <div style={{ flex: 1, textAlign: "left" }}>
                  <p style={{ margin: 0, fontWeight: 700, fontSize: 13, color: "#1e293b" }}>{uploadedFile.name}</p>
                  <p style={{ margin: 0, fontSize: 12, color: "#10b981" }}>✓ Imported successfully</p>
                </div>
                <button style={st.removeFileBtn} onClick={clearFile}>✕</button>
              </div>
            ) : (
              <div style={st.dropPrompt}>
                <span style={{ fontSize: 28 }}>⬆</span>
                <p style={{ margin: 0, fontSize: 13, color: "#475569" }}>Drop file here or <u>click to browse</u></p>
                <p style={{ margin: 0, fontSize: 11, color: "#94a3b8" }}>CSV · XLSX · XLS</p>
              </div>
            )}
          </div>

          {fileError && <p style={{ fontSize: 13, color: "#B91C1C", margin: 0 }}>⚠ {fileError}</p>}
        </div>
      )}

      {/* Recipient list */}
      {recipients.length > 0 && (
        <div style={st.recipientList}>
          {recipients.map((r, i) => (
            <div key={i} style={st.chip}>
              <span>{r.name ? <><strong>{r.name}</strong> — </> : null}{r.email}</span>
              <button style={st.removeBtn} onClick={() => removeRecipient(i)}>×</button>
            </div>
          ))}
        </div>
      )}

      {/* Send button */}
      <button
        style={{ ...st.sendBtn, opacity: loading || !recipients.length ? 0.65 : 1, cursor: loading || !recipients.length ? "not-allowed" : "pointer" }}
        onClick={handleSend}
        disabled={loading || !recipients.length}
      >
        {loading
          ? <><span style={st.spinner} /> Sending…</>
          : `🚀 Send Campaign to ${recipients.length} Recipient${recipients.length !== 1 ? "s" : ""}`
        }
      </button>

      <style>{`@keyframes spin { from { transform:rotate(0deg) } to { transform:rotate(360deg) } }`}</style>
    </div>
  );
}

// ── Styles ────────────────────────────────────────────────────────────────────

const st = {
  wrapper: { display: "flex", flexDirection: "column", gap: 16 },
  grid2: { display: "grid", gridTemplateColumns: "1fr 1fr", gap: 12 },
  grid3: { display: "grid", gridTemplateColumns: "1fr 1fr auto", gap: 10, alignItems: "end" },
  field: { display: "flex", flexDirection: "column", gap: 4 },
  label: { fontSize: 13, fontWeight: 600, color: "#475569" },
  hint:  { fontSize: 11, color: "#94a3b8", margin: "2px 0 0" },
  code:  { background: "#f1f5f9", padding: "1px 5px", borderRadius: 4, fontFamily: "monospace", fontSize: 11 },
  badge: { display: "inline-block", background: "#4F46E5", color: "#fff", borderRadius: 20, padding: "1px 8px", fontSize: 11, fontWeight: 700, marginLeft: 6, verticalAlign: "middle" },
  input: { padding: "10px 12px", border: "1px solid #e2e8f0", borderRadius: 8, fontSize: 14, outline: "none", width: "100%", boxSizing: "border-box", fontFamily: "inherit", color: "#1e293b", background: "#fff" },
  recipientHeader: { display: "flex", justifyContent: "space-between", alignItems: "center", flexWrap: "wrap", gap: 8 },
  tabRow: { display: "flex", gap: 6 },
  tab:       { padding: "5px 12px", border: "1px solid #e2e8f0", borderRadius: 6, background: "#fff", cursor: "pointer", fontSize: 12, color: "#64748b", fontWeight: 500 },
  tabActive: { padding: "5px 12px", border: "1px solid #4F46E5", borderRadius: 6, background: "#4F46E5", color: "#fff", cursor: "pointer", fontSize: 12, fontWeight: 600 },
  addBtn: { padding: "10px 18px", background: "#6366f1", color: "#fff", border: "none", borderRadius: 8, fontWeight: 600, cursor: "pointer", whiteSpace: "nowrap", fontSize: 13 },
  dropZone:       { border: "2px dashed #cbd5e1", borderRadius: 12, padding: "22px 20px", cursor: "pointer", transition: "all .2s", background: "#f8fafc", textAlign: "center" },
  dropZoneActive: { borderColor: "#4F46E5", background: "#ede9fe" },
  dropZoneError:  { borderColor: "#FCA5A5", background: "#FEF2F2" },
  dropPrompt: { display: "flex", flexDirection: "column", alignItems: "center", gap: 6 },
  fileInfo: { display: "flex", alignItems: "center", gap: 12 },
  removeFileBtn: { background: "none", border: "none", cursor: "pointer", fontSize: 16, color: "#94a3b8", padding: "4px 8px", borderRadius: 6 },
  recipientList: { maxHeight: 160, overflowY: "auto", display: "flex", flexDirection: "column", gap: 5, padding: 4, border: "1px solid #f1f5f9", borderRadius: 8 },
  chip: { display: "flex", justifyContent: "space-between", alignItems: "center", background: "#f1f5f9", borderRadius: 6, padding: "6px 10px", fontSize: 13, color: "#334155" },
  removeBtn: { background: "none", border: "none", color: "#94a3b8", cursor: "pointer", fontSize: 18, lineHeight: 1, padding: "0 4px" },
  sendBtn: { display: "flex", alignItems: "center", justifyContent: "center", gap: 8, padding: "14px", background: "linear-gradient(135deg, #4F46E5, #7C3AED)", color: "#fff", border: "none", borderRadius: 10, fontWeight: 700, fontSize: 15, marginTop: 8, transition: "opacity .2s" },
  spinner: { width: 14, height: 14, borderRadius: "50%", border: "2px solid rgba(255,255,255,.3)", borderTopColor: "#fff", animation: "spin 0.8s linear infinite", display: "inline-block" },
  successBanner: { background: "#d1fae5", border: "1px solid #6ee7b7", borderRadius: 8, padding: "12px 16px", fontSize: 14, color: "#065f46", position: "relative" },
  errorBanner:   { background: "#fee2e2", border: "1px solid #fca5a5", borderRadius: 8, padding: "10px 14px", fontSize: 14, color: "#991b1b" },
  dismissBtn: { position: "absolute", top: 8, right: 12, background: "none", border: "none", fontSize: 20, cursor: "pointer", color: "#065f46" },
};