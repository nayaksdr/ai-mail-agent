import React, { useEffect, useState } from "react";
import {
  BarChart, Bar, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from "recharts";
import { fetchCampaignStats, fetchDailyStats } from "../services/api";

export default function AnalyticsChart() {
  const [campaignData, setCampaignData] = useState([]);
  const [dailyData, setDailyData] = useState([]);
  const [view, setView] = useState("campaign");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  useEffect(() => {
    Promise.allSettled([fetchCampaignStats(), fetchDailyStats(7)])
      .then(([camp, daily]) => {
        if (camp.status === "fulfilled") setCampaignData(camp.value);
        if (daily.status === "fulfilled") setDailyData(daily.value);

        // Show warning if either partially failed
        if (camp.status === "rejected" || daily.status === "rejected") {
          setError("Some chart data failed to load — showing partial results.");
        }
      })
      .catch(() => setError("Failed to load chart data. Is the server running?"))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div style={styles.loading}>Loading chart…</div>;

  return (
    <div>
      {error && <div style={styles.errorBanner}>⚠ {error}</div>}

      <div style={styles.toggleRow}>
        <button
          style={view === "campaign" ? styles.btnActive : styles.btn}
          onClick={() => setView("campaign")}
        >
          By Campaign
        </button>
        <button
          style={view === "daily" ? styles.btnActive : styles.btn}
          onClick={() => setView("daily")}
        >
          Last 7 Days
        </button>
      </div>

      {view === "campaign" ? (
        campaignData.length === 0 ? (
          <div style={styles.empty}>No campaigns yet. Send your first one! 🚀</div>
        ) : (
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={campaignData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="campaign" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip contentStyle={{ borderRadius: 8, border: "1px solid #e2e8f0" }} />
              <Legend />
              <Bar dataKey="sent" name="Sent" fill="#4F46E5" radius={[4, 4, 0, 0]} />
              <Bar dataKey="opened" name="Opened" fill="#10B981" radius={[4, 4, 0, 0]} />
              <Bar dataKey="replied" name="Replied" fill="#F59E0B" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        )
      ) : (
        dailyData.length === 0 ? (
          <div style={styles.empty}>No daily data available.</div>
        ) : (
          <ResponsiveContainer width="100%" height={280}>
            <LineChart data={dailyData} margin={{ top: 8, right: 16, left: 0, bottom: 8 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#f1f5f9" />
              <XAxis dataKey="date" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip contentStyle={{ borderRadius: 8, border: "1px solid #e2e8f0" }} />
              <Legend />
              <Line type="monotone" dataKey="sent" name="Sent" stroke="#4F46E5" strokeWidth={2} dot={{ r: 4 }} />
              <Line type="monotone" dataKey="opened" name="Opened" stroke="#10B981" strokeWidth={2} dot={{ r: 4 }} />
              <Line type="monotone" dataKey="replied" name="Replied" stroke="#F59E0B" strokeWidth={2} dot={{ r: 4 }} />
            </LineChart>
          </ResponsiveContainer>
        )
      )}
    </div>
  );
}

const styles = {
  toggleRow: { display: "flex", gap: 8, marginBottom: 16 },
  btn: {
    padding: "6px 16px", border: "1px solid #e2e8f0", borderRadius: 8,
    background: "#fff", cursor: "pointer", fontSize: 13, fontWeight: 500,
  },
  btnActive: {
    padding: "6px 16px", border: "1px solid #4F46E5", borderRadius: 8,
    background: "#4F46E5", color: "#fff", cursor: "pointer", fontSize: 13, fontWeight: 600,
  },
  loading: { padding: 40, textAlign: "center", color: "#94a3b8" },
  empty: { padding: 48, textAlign: "center", color: "#94a3b8", fontSize: 15 },
  errorBanner: {
    background: "#FEF2F2", border: "1px solid #FCA5A5", borderRadius: 8,
    padding: "10px 14px", fontSize: 13, color: "#B91C1C", marginBottom: 12,
  },
};