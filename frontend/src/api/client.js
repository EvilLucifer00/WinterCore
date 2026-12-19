import axios from "axios";

function normalizeApiBaseUrl(rawUrl) {
  const fallback = "http://localhost:8000/api/v1";
  const cleaned = String(rawUrl || fallback).trim().replace(/\/+$/, "");
  if (!cleaned) return fallback;
  return cleaned.endsWith("/api/v1") ? cleaned : `${cleaned}/api/v1`;
}

export const API_BASE_URL = normalizeApiBaseUrl(process.env.NEXT_PUBLIC_API_BASE_URL);

export const USE_MOCKS =
  String(process.env.NEXT_PUBLIC_USE_MOCKS ?? "true").trim().toLowerCase() !== "false";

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
