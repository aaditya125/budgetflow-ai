import React, { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "../services/api";
import type { AppSettings, CurrencyCode, DataMode } from "../types/api";

interface AppContextValue {
  settings: AppSettings | null;
  mode: DataMode;
  currency: CurrencyCode;
  backendOnline: boolean;
  loading: boolean;
  refreshSettings: () => Promise<void>;
  setMode: (mode: DataMode) => Promise<void>;
  setCurrency: (currency: CurrencyCode) => Promise<void>;
  bumpVersion: () => void;
  dataVersion: number;
}

const AppContext = createContext<AppContextValue | null>(null);

export const AppProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [settings, setSettings] = useState<AppSettings | null>(null);
  const [backendOnline, setBackendOnline] = useState(true);
  const [loading, setLoading] = useState(true);
  const [dataVersion, setDataVersion] = useState(0);

  const refreshSettings = useCallback(async () => {
    try {
      const [health, appSettings] = await Promise.all([api.health(), api.getSettings()]);
      setBackendOnline(health.status === "ok");
      setSettings(appSettings);
    } catch {
      setBackendOnline(false);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshSettings();
  }, [refreshSettings]);

  const setMode = useCallback(async (nextMode: DataMode) => {
    const updated = await api.updateSettings({ demo_mode: nextMode === "demo" });
    setSettings(updated);
    setDataVersion((v) => v + 1);
  }, []);

  const setCurrency = useCallback(async (nextCurrency: CurrencyCode) => {
    const updated = await api.updateSettings({ display_currency: nextCurrency });
    setSettings(updated);
    setDataVersion((v) => v + 1);
  }, []);

  const bumpVersion = useCallback(() => setDataVersion((v) => v + 1), []);

  const mode: DataMode = settings?.demo_mode === false ? "real" : "demo";
  const currency: CurrencyCode = settings?.display_currency ?? "INR";

  return (
    <AppContext.Provider
      value={{
        settings,
        mode,
        currency,
        backendOnline,
        loading,
        refreshSettings,
        setMode,
        setCurrency,
        bumpVersion,
        dataVersion,
      }}
    >
      {children}
    </AppContext.Provider>
  );
};

export function useAppContext(): AppContextValue {
  const ctx = useContext(AppContext);
  if (!ctx) {
    throw new Error("useAppContext must be used inside AppProvider");
  }
  return ctx;
}
