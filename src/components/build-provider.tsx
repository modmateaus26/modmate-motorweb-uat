"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  useSyncExternalStore,
} from "react";
import { parts as allParts } from "@/lib/data/parts";
import type { Part } from "@/lib/types";

type BuildState = {
  vehicleId: string | null;
  partIds: string[];
};

type BuildContextValue = {
  vehicleId: string | null;
  selected: Part[];
  ready: boolean;
  setVehicleId: (id: string | null) => void;
  togglePart: (partId: string) => void;
  isSelected: (partId: string) => boolean;
  clearParts: () => void;
};

const STORAGE_KEY = "shopthebuild-garage-v1";
const empty: BuildState = { vehicleId: null, partIds: [] };

function readStore(): BuildState {
  if (typeof window === "undefined") return empty;
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return empty;
    const parsed = JSON.parse(raw) as BuildState;
    return {
      vehicleId: parsed.vehicleId ?? null,
      partIds: Array.isArray(parsed.partIds) ? parsed.partIds : [],
    };
  } catch {
    return empty;
  }
}

let memory = empty;
const listeners = new Set<() => void>();

function emit() {
  listeners.forEach((l) => l());
}

function writeStore(next: BuildState) {
  memory = next;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(next));
  } catch {
    /* ignore quota */
  }
  emit();
}

function subscribe(cb: () => void) {
  listeners.add(cb);
  return () => listeners.delete(cb);
}

function getSnapshot() {
  return memory;
}

function getServerSnapshot() {
  return empty;
}

const BuildContext = createContext<BuildContextValue | null>(null);

export function BuildProvider({ children }: { children: React.ReactNode }) {
  const [hydrated, setHydrated] = useState(false);
  const state = useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);

  useEffect(() => {
    memory = readStore();
    emit();
    setHydrated(true);
  }, []);

  const setVehicleId = useCallback((id: string | null) => {
    const current = readStore();
    writeStore({
      vehicleId: id,
      partIds: id === current.vehicleId ? current.partIds : [],
    });
  }, []);

  const togglePart = useCallback((partId: string) => {
    const current = readStore();
    const exists = current.partIds.includes(partId);
    writeStore({
      ...current,
      partIds: exists
        ? current.partIds.filter((id) => id !== partId)
        : [...current.partIds, partId],
    });
  }, []);

  const clearParts = useCallback(() => {
    const current = readStore();
    writeStore({ ...current, partIds: [] });
  }, []);

  const selected = useMemo(
    () => allParts.filter((p) => state.partIds.includes(p.id)),
    [state.partIds]
  );

  const isSelected = useCallback(
    (partId: string) => state.partIds.includes(partId),
    [state.partIds]
  );

  const value = useMemo(
    () => ({
      vehicleId: state.vehicleId,
      selected,
      ready: hydrated,
      setVehicleId,
      togglePart,
      isSelected,
      clearParts,
    }),
    [state.vehicleId, selected, hydrated, setVehicleId, togglePart, isSelected, clearParts]
  );

  return <BuildContext.Provider value={value}>{children}</BuildContext.Provider>;
}

export function useBuild() {
  const ctx = useContext(BuildContext);
  if (!ctx) throw new Error("useBuild must be used within BuildProvider");
  return ctx;
}
