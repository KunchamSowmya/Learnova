
import api from "./api";

export const loginUser = async (email, password) => {
  const response = await api.post("/auth/login", {
    email,
    password,
  });

  const { access_token, token_type, user } = response.data;

  localStorage.setItem("access_token", access_token);
  localStorage.setItem("token_type", token_type);
  localStorage.setItem("user", JSON.stringify(user));

  return user;
};

export const registerUser = async (userData) => {
  const response = await api.post("/auth/register", userData);

  const { access_token, token_type, user } = response.data;

  localStorage.setItem("access_token", access_token);
  localStorage.setItem("token_type", token_type);
  localStorage.setItem("user", JSON.stringify(user));

  return user;
};

export const logoutUser = () => {
  localStorage.removeItem("access_token");
  localStorage.removeItem("token_type");
  localStorage.removeItem("user");
};

export const getCurrentUser = () => {
  const user = localStorage.getItem("user");

  return user ? JSON.parse(user) : null;
};
