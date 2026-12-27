import axios from "axios";
const api = axios.create({ baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000", timeout: 20000 });
api.interceptors.request.use((config) => { const token = localStorage.getItem("access_token"); if (token) config.headers.Authorization = `Bearer ${token}`; return config; });
api.interceptors.response.use((r) => r, (error) => { if (error.response?.status === 401) { ["access_token","token_type","user"].forEach(k=>localStorage.removeItem(k)); if (location.pathname !== "/login") location.assign("/login"); } return Promise.reject(error); });
export default api;
