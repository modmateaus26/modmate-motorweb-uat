"use client";

import { useEffect, useState, useTransition } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { Input } from "@/components/ui/input";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { Label } from "@/components/ui/label";
import type { PartCategory, Stage, Vehicle } from "@/lib/types";

type Props = {
  categories: PartCategory[];
  stages: Stage[];
  vehicles: Vehicle[];
  systems: string[];
};

export function CatalogFilters({ categories, stages, vehicles, systems }: Props) {
  const router = useRouter();
  const params = useSearchParams();
  const [pending, startTransition] = useTransition();
  const [q, setQ] = useState(params.get("q") ?? "");

  useEffect(() => {
    setQ(params.get("q") ?? "");
  }, [params]);

  function push(nextParams: URLSearchParams) {
    const qs = nextParams.toString();
    startTransition(() => {
      router.push(qs ? `/catalog?${qs}` : "/catalog");
    });
  }

  function update(key: string, value: string) {
    const next = new URLSearchParams(params.toString());
    if (!value || value === "all") next.delete(key);
    else next.set(key, value);
    push(next);
  }

  useEffect(() => {
    const handle = window.setTimeout(() => {
      const current = params.get("q") ?? "";
      if (q === current) return;
      const next = new URLSearchParams(params.toString());
      if (!q.trim()) next.delete("q");
      else next.set("q", q.trim());
      push(next);
    }, 300);
    return () => window.clearTimeout(handle);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [q]);

  const kind = params.get("kind") ?? "all";
  const system = params.get("system") ?? "all";
  const category = params.get("category") ?? "all";
  const vehicle = params.get("vehicle") ?? "all";
  const stage = params.get("stage") ?? "all";

  const kindLabel: Record<string, string> = {
    all: "OEM + upgrades",
    oem: "OEM only",
    upgrade: "Upgrades only",
  };

  return (
    <div
      className={`grid gap-3 rounded-[3px] border border-border bg-panel p-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6 ${pending ? "opacity-70" : ""}`}
    >
      <div className="space-y-1.5 sm:col-span-2 xl:col-span-2">
        <Label className="text-[0.65rem] font-bold uppercase tracking-[0.08em] text-silver/70">
          Search
        </Label>
        <Input
          value={q}
          onChange={(e) => setQ(e.target.value)}
          placeholder="OEM number, brand, part…"
          className="h-10 rounded-[3px] bg-ink"
        />
      </div>
      <div className="space-y-1.5">
        <Label className="text-[0.65rem] font-bold uppercase tracking-[0.08em] text-silver/70">
          Kind
        </Label>
        <Select value={kind} onValueChange={(v) => update("kind", v ?? "all")}>
          <SelectTrigger className="h-10 w-full rounded-[3px] bg-ink">
            <SelectValue>{(v) => kindLabel[String(v)] ?? "OEM + upgrades"}</SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">OEM + upgrades</SelectItem>
            <SelectItem value="oem">OEM only</SelectItem>
            <SelectItem value="upgrade">Upgrades only</SelectItem>
          </SelectContent>
        </Select>
      </div>
      <div className="space-y-1.5">
        <Label className="text-[0.65rem] font-bold uppercase tracking-[0.08em] text-silver/70">
          System
        </Label>
        <Select value={system} onValueChange={(v) => update("system", v ?? "all")}>
          <SelectTrigger className="h-10 w-full rounded-[3px] bg-ink">
            <SelectValue>
              {(v) => (v && v !== "all" ? String(v) : "All systems")}
            </SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All systems</SelectItem>
            {systems.map((s) => (
              <SelectItem key={s} value={s}>
                {s}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="space-y-1.5">
        <Label className="text-[0.65rem] font-bold uppercase tracking-[0.08em] text-silver/70">
          Category
        </Label>
        <Select value={category} onValueChange={(v) => update("category", v ?? "all")}>
          <SelectTrigger className="h-10 w-full rounded-[3px] bg-ink">
            <SelectValue>
              {(v) => (v && v !== "all" ? String(v) : "All categories")}
            </SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All categories</SelectItem>
            {categories.map((c) => (
              <SelectItem key={c} value={c}>
                {c}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="space-y-1.5">
        <Label className="text-[0.65rem] font-bold uppercase tracking-[0.08em] text-silver/70">
          Vehicle
        </Label>
        <Select value={vehicle} onValueChange={(v) => update("vehicle", v ?? "all")}>
          <SelectTrigger className="h-10 w-full rounded-[3px] bg-ink">
            <SelectValue>
              {(v) => {
                if (!v || v === "all") return "All vehicles";
                const match = vehicles.find((item) => item.id === v);
                return match
                  ? `${match.make} ${match.model} ${match.generation}`
                  : "Vehicle";
              }}
            </SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All vehicles</SelectItem>
            {vehicles.map((v) => (
              <SelectItem key={v.id} value={v.id}>
                {v.make} {v.model} {v.generation}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
      <div className="space-y-1.5 sm:col-span-2 xl:col-span-6">
        <Label className="text-[0.65rem] font-bold uppercase tracking-[0.08em] text-silver/70">
          Stage
        </Label>
        <Select value={stage} onValueChange={(v) => update("stage", v ?? "all")}>
          <SelectTrigger className="h-10 w-full max-w-xs rounded-[3px] bg-ink">
            <SelectValue>
              {(v) => (v && v !== "all" ? String(v) : "All stages")}
            </SelectValue>
          </SelectTrigger>
          <SelectContent>
            <SelectItem value="all">All stages</SelectItem>
            {stages.map((s) => (
              <SelectItem key={s} value={s}>
                {s}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>
    </div>
  );
}
