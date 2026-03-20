import React, { useEffect, useState, useCallback, useRef } from "react";
import {
  Send,
  MailOpen,
  MessageSquare,
  LayoutDashboard,
  Inbox,
  Users,
  RefreshCw,
} from "lucide-react";
import BulkEmailSender from "../components/BulkEmailSender";
import AnalyticsChart from "../components/AnalyticsChart";
import InboxViewer from "../components/InboxViewer";
import RecipientTracker from "../components/RecipientTracker";
import { fetchStats } from "../services/api";

const NAV_ITEMS = [
  { id: "overview", label: "Overview", icon: LayoutDashboard },
  { id: "campaign", label: "New Campaign", icon: Send },
  { id: "inbox", label: "Inbox", icon: Inbox },
  { id: "recipients", label: "Recipients", icon: Users },
];

const DEFAULT_STATS = {
  sent: 0,
  opened: 0,
  replied: 0,
  followups_sent: 0,
  incoming: 0,
  auto_replied: 0,
  open_rate: 0,
  reply_rate: 0,
};

const normalizeStats = (data = {}) => {
  const merged = { ...DEFAULT_STATS, ...data };
  return {
    sent: Number(merged.sent) || 0,
    opened: Number(merged.opened) || 0,
    replied: Number(merged.replied) || 0,
    followups_sent: Number(merged.followups_sent) || 0,
    incoming: Number(merged.incoming) || 0,
    auto_replied: Number(merged.auto_replied) || 0,
    open_rate: Number(merged.open_rate) || 0,
    reply_rate: Number(merged.reply_rate) || 0,
  };
};

export default function Dashboard() {
  const [stats, setStats] = useState(DEFAULT_STATS);
  const [activeTab, setActiveTab] = useState("overview");
  const [lastUpdated, setLastUpdated] = useState(null);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState(null);
  const [consecutiveFailures, setConsecutiveFailures] = useState(0);

  // ✅ Must be declared BEFORE loadStats (used inside the callback)
  const failuresRef = useRef(0);

  const loadStats = useCallback(() => {
    setRefreshing(true);
    fetchStats()
      .then((data) => {
        setStats(normalizeStats(data)); // ✅ normalizeStats now actually used
        setLastUpdated(new Date());
        setError(null);
        failuresRef.current = 0;
        setConsecutiveFailures(0);
      })
      .catch((e) => {
        const msg =
          e.code === "ECONNABORTED" || e.message.includes("timeout")
            ? "Backend timed out — is the server running?"
            : e.response
            ? `Server error ${e.response.status}`
            : "Cannot reach backend";
        setError(msg);
        failuresRef.current += 1;
        setConsecutiveFailures(failuresRef.current);
      })
      .finally(() => setRefreshing(false));
  }, []);

  // ✅ Single, correct useEffect — stable dep, ref used inside interval
  useEffect(() => {
    loadStats();
    const t = setInterval(() => {
      if (failuresRef.current >= 3) return;
      loadStats();
    }, 60_000);
    return () => clearInterval(t);
  }, [loadStats]);

  return (
    <div style={styles.shell}>
      {/* ── Sidebar ── */}
      <aside style={styles.sidebar}>
        <div style={styles.logo}>
          <LayoutDashboard size={22} color="#4F46E5" />
          <span style={styles.logoText}>AI Mail Agent</span>
        </div>
        <nav style={styles.nav}>
          {NAV_ITEMS.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              type="button"
              style={activeTab === id ? styles.navItemActive : styles.navItem}
              onClick={() => setActiveTab(id)}
            >
              <Icon size={17} />
              {label}
            </button>
          ))}
        </nav>
        <div style={styles.sidebarFooter}>
          <div style={styles.footerStat}>
            <span style={styles.footerLabel}>Open Rate</span>
            <span style={{ ...styles.footerValue, color: "#10B981" }}>
              {stats.open_rate}%
            </span>
          </div>
          <div style={styles.footerStat}>
            <span style={styles.footerLabel}>Reply Rate</span>
            <span style={{ ...styles.footerValue, color: "#F59E0B" }}>
              {stats.reply_rate}%
            </span>
          </div>
        </div>
      </aside>

      {/* ── Main ── */}
      <main style={styles.main}>
        {/* Error Banner */}
        {error && (
          <div style={styles.errorBanner}>
            ⚠ {error}
            {consecutiveFailures >= 3 && " · Auto-refresh paused."}
            <button
              type="button"
              style={styles.retryBtn}
              onClick={() => {
                failuresRef.current = 0;
                setConsecutiveFailures(0);
                loadStats();
              }}
            >
              Retry
            </button>
          </div>
        )}

        {/* Top bar */}
        <div style={styles.topBar}>
          <div>
            <h1 style={styles.pageTitle}>
              {NAV_ITEMS.find((n) => n.id === activeTab)?.label}
            </h1>
            {lastUpdated && (
              <p style={styles.updated}>
                Last updated {lastUpdated.toLocaleTimeString()}
              </p>
            )}
          </div>
          <button
            type="button"
            style={styles.refreshBtn}
            onClick={loadStats}
            disabled={refreshing}
            aria-label="Refresh stats"
          >
            <RefreshCw
              size={14}
              style={{
                animation: refreshing ? "spin 1s linear infinite" : "none",
              }}
            />
            Refresh
          </button>
        </div>

        {/* ── Overview Tab ── */}
        {activeTab === "overview" && (
          <>
            <div style={styles.statsGrid}>
              <StatCard
                title="Emails Sent"
                value={stats.sent}
                icon={<Send size={20} />}
                color="#4F46E5"
                sub={`${stats.followups_sent} follow-ups`}
              />
              <StatCard
                title="Emails Opened"
                value={stats.opened}
                icon={<MailOpen size={20} />}
                color="#10B981"
                sub={`${stats.open_rate}% open rate`}
              />
              <StatCard
                title="Replies Received"
                value={stats.replied}
                icon={<MessageSquare size={20} />}
                color="#F59E0B"
                sub={`${stats.reply_rate}% reply rate`}
              />
              <StatCard
                title="Auto-Replied"
                value={stats.auto_replied}
                icon={<Inbox size={20} />}
                color="#8B5CF6"
                sub={`of ${stats.incoming} incoming`}
              />
            </div>

            <div style={styles.twoCol}>
              <Section title="📊 Performance by Campaign">
                <AnalyticsChart />
              </Section>
              <Section title="🚀 Send New Campaign">
                <BulkEmailSender onSent={loadStats} />
              </Section>
            </div>
          </>
        )}

        {/* ── Campaign Tab ── */}
        {activeTab === "campaign" && (
          <Section title="🚀 Send New Campaign">
            <BulkEmailSender
              onSent={() => {
                loadStats();
                setActiveTab("recipients");
              }}
            />
          </Section>
        )}

        {/* ── Inbox Tab ── */}
        {activeTab === "inbox" && (
          <Section title="📨 Incoming Emails & AI Replies">
            <InboxViewer />
          </Section>
        )}

        {/* ── Recipients Tab ── */}
        {activeTab === "recipients" && (
          <Section title="👥 Campaign Recipients & Status">
            <RecipientTracker />
          </Section>
        )}
      </main>

      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
        * { box-sizing: border-box; }
        body { margin: 0; font-family: 'Inter', 'Segoe UI', sans-serif; }
      `}</style>
    </div>
  );
}

const Section = ({ title, children }) => (
  <div style={styles.section}>
    <h3 style={styles.sectionTitle}>{title}</h3>
    {children}
  </div>
);

const StatCard = ({ title, value, icon, color, sub }) => (
  <div style={styles.card}>
    <div style={styles.cardTop}>
      <div style={{ ...styles.iconBox, background: `${color}18`, color }}>
        {icon}
      </div>
      <span style={{ fontSize: 11, color: "#94a3b8" }}>{sub}</span>
    </div>
    <p style={styles.cardLabel}>{title}</p>
    <h2 style={styles.cardValue}>{(Number(value) || 0).toLocaleString()}</h2>
  </div>
);

const styles = {
  shell: {
    display: "flex",
    minHeight: "100vh",
    background: "#f8fafc",
    fontFamily: "'Inter','Segoe UI',sans-serif",
  },
  sidebar: {
    width: 220,
    background: "#fff",
    borderRight: "1px solid #e2e8f0",
    display: "flex",
    flexDirection: "column",
    padding: "24px 0",
    position: "sticky",
    top: 0,
    height: "100vh",
  },
  logo: {
    display: "flex",
    alignItems: "center",
    gap: 10,
    padding: "0 20px 24px",
    borderBottom: "1px solid #f1f5f9",
  },
  logoText: { fontWeight: 800, fontSize: 16, color: "#1e293b" },
  nav: {
    display: "flex",
    flexDirection: "column",
    gap: 4,
    padding: "16px 12px",
    flex: 1,
  },
  navItem: {
    display: "flex",
    alignItems: "center",
    gap: 10,
    padding: "10px 14px",
    border: "none",
    background: "none",
    borderRadius: 8,
    cursor: "pointer",
    fontSize: 14,
    color: "#64748b",
    fontWeight: 500,
    textAlign: "left",
  },
  navItemActive: {
    display: "flex",
    alignItems: "center",
    gap: 10,
    padding: "10px 14px",
    border: "none",
    background: "#ede9fe",
    borderRadius: 8,
    cursor: "pointer",
    fontSize: 14,
    color: "#4F46E5",
    fontWeight: 700,
    textAlign: "left",
  },
  sidebarFooter: {
    padding: "16px 20px",
    borderTop: "1px solid #f1f5f9",
    display: "flex",
    flexDirection: "column",
    gap: 8,
  },
  footerStat: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
  },
  footerLabel: { fontSize: 12, color: "#94a3b8" },
  footerValue: { fontSize: 14, fontWeight: 700 },
  main: {
    flex: 1,
    padding: "32px 40px",
    maxWidth: 1200,
    overflowY: "auto",
  },
  errorBanner: {
    background: "#FEF2F2",
    border: "1px solid #FCA5A5",
    borderRadius: 10,
    padding: "12px 16px",
    marginBottom: 20,
    fontSize: 13,
    color: "#B91C1C",
    display: "flex",
    alignItems: "center",
    gap: 12,
  },
  retryBtn: {
    marginLeft: "auto",
    padding: "4px 12px",
    border: "1px solid #FCA5A5",
    borderRadius: 6,
    background: "#fff",
    color: "#B91C1C",
    cursor: "pointer",
    fontSize: 12,
    fontWeight: 600,
  },
  topBar: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "flex-start",
    marginBottom: 28,
  },
  pageTitle: { fontSize: 26, fontWeight: 800, color: "#0f172a", margin: 0 },
  updated: { fontSize: 12, color: "#94a3b8", marginTop: 4 },
  refreshBtn: {
    display: "flex",
    alignItems: "center",
    gap: 6,
    padding: "8px 16px",
    border: "1px solid #e2e8f0",
    borderRadius: 8,
    background: "#fff",
    cursor: "pointer",
    fontSize: 13,
    fontWeight: 500,
    color: "#475569",
  },
  statsGrid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
    gap: 20,
    marginBottom: 28,
  },
  card: {
    background: "#fff",
    borderRadius: 14,
    padding: 20,
    boxShadow: "0 1px 3px rgba(0,0,0,0.06), 0 4px 12px rgba(0,0,0,0.04)",
    border: "1px solid #f1f5f9",
  },
  cardTop: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 14,
  },
  iconBox: { padding: 8, borderRadius: 10, display: "flex" },
  cardLabel: { fontSize: 13, fontWeight: 600, color: "#64748b", margin: "0 0 4px" },
  cardValue: { fontSize: 30, fontWeight: 800, color: "#0f172a", margin: 0 },
  twoCol: {
    display: "grid",
    gridTemplateColumns: "3fr 2fr",
    gap: 24,
    alignItems: "start",
  },
  section: {
    background: "#fff",
    borderRadius: 14,
    padding: 24,
    boxShadow: "0 1px 3px rgba(0,0,0,0.06)",
    border: "1px solid #f1f5f9",
  },
  sectionTitle: {
    fontSize: 16,
    fontWeight: 700,
    color: "#1e293b",
    margin: "0 0 20px",
    paddingBottom: 12,
    borderBottom: "1px solid #f1f5f9",
  },
};