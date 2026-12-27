import { createContext, useContext, useMemo, useState } from "react";
import { loginUser, logoutUser, getCurrentUser } from "../services/authService";
const AuthContext = createContext(null);
export function AuthProvider({ children }) {
  const [user, setUser] = useState(getCurrentUser);
  const login = async (email,password) => { const u=await loginUser(email,password); setUser(u); return u; };
  const logout = () => { logoutUser(); setUser(null); };
  const value=useMemo(()=>({user,login,logout}),[user]);
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
export function useAuth(){ const value=useContext(AuthContext); if(!value) throw new Error("useAuth must be used inside AuthProvider"); return value; }
