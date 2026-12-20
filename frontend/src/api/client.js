import axios from "axios";

function normalizeApiBaseUrl(rawUrl) {
  const fallback = "http://localhost:8000/api/v1";
  const cleaned = String(rawUrl || fallback).trim().replace(/\/+$/, "");
  if (!cleaned) return fallback;
  return cleaned.endsWith("/api/v1") ? cleaned : `${cleaned}/api/v1`;
}

const WORKSPACE_STORAGE_KEY = "wintercore_workspace_id";

function generateWorkspaceId() {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `ws_${Date.now().toString(36)}_${Math.random().toString(36).slice(2, 10)}`;
}

/**
 * Returns this browser's persistent workspace ID (non-auth UX isolation).
 * Returns null during SSR so server-side renders never throw on localStorage.
 */
export function getWorkspaceId() {
  if (typeof window === "undefined") return null;
  try {
    let id = window.localStorage.getItem(WORKSPACE_STORAGE_KEY);
    if (!id || !/^[A-Za-z0-9_-]{1,64}$/.test(id) || id === "__public__") {
      id = generateWorkspaceId();
      window.localStorage.setItem(WORKSPACE_STORAGE_KEY, id);
    }
    return id;
  } catch {
    return null;
  }
}

export const API_BASE_URL = normalizeApiBaseUrl(process.env.NEXT_PUBLIC_API_BASE_URL);

export const USE_MOCKS =
  String(process.env.NEXT_PUBLIC_USE_MOCKS ?? "true").trim().toLowerCase() !== "false";

function attachWorkspaceHeader(config) {
  const workspaceId = getWorkspaceId();
  if (workspaceId) {
    config.headers = config.headers || {};
    config.headers["X-Workspace-ID"] = workspaceId;
  }
  return config;
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

export const recoveryClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 90000,
  headers: {
    "Content-Type": "application/json",
  },
});

apiClient.interceptors.request.use(attachWorkspaceHeader);
recoveryClient.interceptors.request.use(attachWorkspaceHeader);
