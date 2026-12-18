import axios from "axios";

export const apiClient = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1",
  timeout: 30000,
  headers: {
    "Content-Type": "application/json",
  },
});

export const recoveryClient = axios.create({
  baseURL: process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api/v1",
  timeout: 90000,
  headers: {
    "Content-Type": "application/json",
  },
});

export const USE_MOCKS = process.env.NEXT_PUBLIC_USE_MOCKS !== "false";
