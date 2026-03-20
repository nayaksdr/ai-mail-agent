/**
 * api.js
 * Path: frontend/src/services/api.js
 */

import axios from "axios";

const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || "http://localhost:8000",
  timeout: 15000,
  headers: { "Content-Type": "application/json" },
});

// ── Request interceptor ────────────────────────────────────────────────────────
api.interceptors.request.use((config) => {
  if (!config.timeout) config.timeout = 15000;
  const token = localStorage.getItem("auth_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

// ── Response interceptor ───────────────────────────────────────────────────────
// Retry ONCE on network/timeout errors (no HTTP response received).
api.interceptors.response.use(null, async (error) => {
  const isRetryable = !error.response && !error.config?._retried;
  if (isRetryable) {
    error.config._retried = true;
    return api(error.config);
  }

  if (error.response) {
    error.message =
      error.response.data?.detail ||
      error.response.data?.message ||
      `Server error ${error.response.status}`;
  } else if (error.code === "ECONNABORTED" || error.message.includes("timeout")) {
    error.message = "Request timed out — is the backend running?";
  } else {
    error.message = "Cannot reach backend";
  }

  return Promise.reject(error);
});

// ── Stats ──────────────────────────────────────────────────────────────────────
export const fetchStats = () =>
  api.get("/stats").then((r) => r.data);

export const fetchCampaignStats = () =>
  api.get("/stats/campaigns").then((r) => r.data);

export const fetchDailyStats = (days = 7) =>
  api.get(`/stats/daily?days=${days}`).then((r) => r.data);

// ── Campaigns ──────────────────────────────────────────────────────────────────
export const fetchCampaigns = () =>
  api.get("/campaigns/").then((r) => r.data);

export const fetchCampaignRecipients = (id) =>
  api.get(`/campaigns/${id}/recipients`).then((r) => r.data);

/**
 * sendCampaign — POST /campaigns/send
 *
 * Payload:
 * {
 *   campaign_name : string,
 *   subject       : string,
 *   body          : string,
 *   recipients    : Array<{ name: string, email: string }>,
 * }
 *
 * Backend response:
 * {
 *   campaign_name    : string,
 *   total_recipients : number,
 *   excel_export     : string | null,
 *   message          : string,
 * }
 */
export const sendCampaign = (payload) =>
  api.post("/campaigns/send", payload).then((r) => r.data);

// ── Emails ─────────────────────────────────────────────────────────────────────
export const fetchSentEmails = (skip = 0, limit = 50) =>
  api.get(`/emails/sent?skip=${skip}&limit=${limit}`).then((r) => r.data);

export const fetchInbox = (skip = 0, limit = 50) =>
  api.get(`/emails/inbox?skip=${skip}&limit=${limit}`).then((r) => r.data);

export default api;