import type { Part, PartCategory, PartKind, Stage } from "@/lib/types";
import { generateOemParts } from "@/lib/data/generate-oem";
import { upgradeParts } from "@/lib/data/upgrades";
import { getVehicleById, vehicles } from "@/lib/data/vehicles";

export const parts: Part[] = [...generateOemParts(vehicles), ...upgradeParts];

export const categories = [
  ...new Set(parts.map((p) => p.category)),
].sort() as PartCategory[];

export const systems = [...new Set(parts.map((p) => p.system))].sort();

export const stages = [
  ...new Set(parts.map((p) => p.stage)),
] as Stage[];

export function getPartBySlug(slug: string) {
  return parts.find((p) => p.slug === slug);
}

export function getPartsForVehicle(vehicleId: string, kind?: PartKind) {
  return parts
    .filter((p) => p.vehicleIds.includes(vehicleId) && (!kind || p.kind === kind))
    .sort((a, b) => {
      if (a.kind !== b.kind) return a.kind === "oem" ? -1 : 1;
      return (
        a.system.localeCompare(b.system) ||
        a.installOrder - b.installOrder ||
        a.name.localeCompare(b.name)
      );
    });
}

export function groupPartsBySystem(list: Part[]) {
  const map = new Map<string, Part[]>();
  for (const part of list) {
    const key = part.system;
    const bucket = map.get(key) ?? [];
    bucket.push(part);
    map.set(key, bucket);
  }
  return [...map.entries()].sort(([a], [b]) => a.localeCompare(b));
}

export function searchParts(opts: {
  q?: string;
  category?: string;
  stage?: string;
  vehicleId?: string;
  kind?: string;
  system?: string;
  checkedOnly?: boolean;
}) {
  const q = opts.q?.trim().toLowerCase() ?? "";
  return parts.filter((p) => {
    if (opts.category && opts.category !== "all" && p.category !== opts.category) {
      return false;
    }
    if (opts.stage && opts.stage !== "all" && p.stage !== opts.stage) {
      return false;
    }
    if (opts.kind && opts.kind !== "all" && p.kind !== opts.kind) {
      return false;
    }
    if (opts.system && opts.system !== "all" && p.system !== opts.system) {
      return false;
    }
    if (opts.vehicleId && opts.vehicleId !== "all" && !p.vehicleIds.includes(opts.vehicleId)) {
      return false;
    }
    if (opts.checkedOnly && !p.checkedFitment) {
      return false;
    }
    if (!q) return true;
    const hay = `${p.name} ${p.brand} ${p.category} ${p.summary} ${p.oemNumber ?? ""} ${p.system} ${p.specs.join(" ")}`.toLowerCase();
    return hay.includes(q);
  });
}

export function midpoint(min: number, max: number) {
  return Math.round((min + max) / 2);
}

export function formatAud(n: number) {
  return new Intl.NumberFormat("en-AU", {
    style: "currency",
    currency: "AUD",
    maximumFractionDigits: 0,
  }).format(n);
}

export function vehicleLabelsForPart(part: Part) {
  return part.vehicleIds
    .map((id) => getVehicleById(id))
    .filter(Boolean)
    .map((v) => `${v!.make} ${v!.model} ${v!.generation}`);
}

export function catalogStats() {
  const oem = parts.filter((p) => p.kind === "oem").length;
  const upgrades = parts.filter((p) => p.kind === "upgrade").length;
  return {
    total: parts.length,
    oem,
    upgrades,
    vehicles: vehicles.length,
    systems: systems.length,
  };
}
