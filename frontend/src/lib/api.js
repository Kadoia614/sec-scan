import axios from "axios";

const API_BASE_URL =
  process.env.REACT_APP_BACKEND_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
  },
});

// Token storage
let token = localStorage.getItem("token") || null;

export function setToken(newToken) {
  token = newToken;
  localStorage.setItem("token", newToken);
}

export function clearToken() {
  token = null;
  localStorage.removeItem("token");
}

export function getToken() {
  return token;
}

// Request interceptor — attach Bearer token
api.interceptors.request.use((config) => {
  if (token) {
    config.headers["Authorization"] = `Bearer ${token}`;
  }
  return config;
});

// Response interceptor — save renewed token from responses
api.interceptors.response.use(
  (response) => {
    // If the server returns a fresh token in the response, store it
    if (response.data?.token && response.config.url?.includes("/api/auth/refresh/")) {
      setToken(response.data.token);
    }
    return response;
  },
  (error) => {
    // On 401, clear token and redirect to login
    if (
      error.response?.status === 401 &&
      !error.config.url?.includes("/api/auth/")
    ) {
      clearToken();
      window.location.href = "/login";
    }
    return Promise.reject(error);
  }
);

export default api;
