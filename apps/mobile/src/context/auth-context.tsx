import type { LoginRequest, RegisterRequest, User } from "@smartstudy/shared-types";
import React, { createContext, useCallback, useContext, useEffect, useState } from "react";

import { mobileAuthApi, registerMobileSessionExpiredHandler } from "@/lib/api-client";
import { clearAllTokens, getRefreshToken } from "@/lib/token-storage";

interface AuthContextValue {
  user: User | null;
  isRestoring: boolean;
  sessionNotice: string | null;
  clearSessionNotice: () => void;
  signIn: (payload: LoginRequest) => Promise<User>;
  signUp: (payload: RegisterRequest) => Promise<User>;
  signOut: () => Promise<void>;
  refreshUser: () => Promise<void>;
  setUserState: (user: User | null) => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [isRestoring, setIsRestoring] = useState(true);
  const [sessionNotice, setSessionNotice] = useState<string | null>(null);

  useEffect(() => {
    registerMobileSessionExpiredHandler((reason) => {
      setUser(null);
      if (reason) setSessionNotice(reason);
    });
  }, []);

  useEffect(() => {
    let mounted = true;
    const restore = async () => {
      try {
        const savedRefresh = await getRefreshToken();
        if (!savedRefresh) {
          if (mounted) setUser(null);
          return;
        }
        const refreshed = await mobileAuthApi.refreshFromStore();
        if (mounted) setUser(refreshed.user);
      } catch {
        await clearAllTokens();
        if (mounted) setUser(null);
      } finally {
        if (mounted) setIsRestoring(false);
      }
    };
    void restore();
    return () => {
      mounted = false;
    };
  }, []);

  const signIn = useCallback(async (payload: LoginRequest): Promise<User> => {
    setSessionNotice(null);
    const resp = await mobileAuthApi.login(payload);
    setUser(resp.user);
    return resp.user;
  }, []);

  const signUp = useCallback(async (payload: RegisterRequest): Promise<User> => {
    setSessionNotice(null);
    const resp = await mobileAuthApi.register(payload);
    setUser(resp.user);
    return resp.user;
  }, []);

  const signOut = useCallback(async () => {
    await mobileAuthApi.logout();
    setUser(null);
  }, []);

  const refreshUser = useCallback(async () => {
    const fresh = await mobileAuthApi.me();
    setUser(fresh);
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        isRestoring,
        sessionNotice,
        clearSessionNotice: () => setSessionNotice(null),
        signIn,
        signUp,
        signOut,
        refreshUser,
        setUserState: setUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
