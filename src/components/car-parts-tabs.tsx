"use client";

import { useMemo, useState } from "react";
import Link from "next/link";
import { PartCard } from "@/components/part-card";
import { groupPartsBySystem } from "@/lib/data/parts";
import type { Part } from "@/lib/types";

type Props = {
  vehicleSlug: string;
  vehicleId: string;
  oem: Part[];
  upgrades: Part[];
};

export function CarPartsTabs({ vehicleSlug, vehicleId, oem, upgrades }: Props) {
  const [tab, setTab] = useState<"oem" | "upgrades">("oem");
  const active = tab === "upgrades" ? upgrades : oem;
  const grouped = useMemo(() => groupPartsBySystem(active), [active]);

  return (
    <div className="space-y-8">
      <div className="flex flex-wrap gap-2">
        <button
          type="button"
          onClick={() => setTab("oem")}
          className={`rounded-[3px] px-4 py-2 text-sm font-bold uppercase tracking-[0.06em] ${
            tab === "oem" ? "bg-lime text-ink" : "border border-ink/10 bg-white text-ink/70"
          }`}
        >
          OEM parts ({oem.length})
        </button>
        <button
          type="button"
          onClick={() => setTab("upgrades")}
          className={`rounded-[3px] px-4 py-2 text-sm font-bold uppercase tracking-[0.06em] ${
            tab === "upgrades" ? "bg-lime text-ink" : "border border-ink/10 bg-white text-ink/70"
          }`}
        >
          Upgrades ({upgrades.length})
        </button>
        <Link
          href={`/catalog?vehicle=${vehicleId}`}
          className="rounded-[3px] border border-ink/10 bg-white px-4 py-2 text-sm font-bold uppercase tracking-[0.06em] text-ink/70"
        >
          Full catalog view
        </Link>
      </div>

      <p className="text-sm text-ink/60">
        {tab === "upgrades"
          ? "Performance and supporting upgrades for this platform. Use live chat to sequence a custom project."
          : "Full OEM system coverage for this vehicle — service, engine, brakes, body, HVAC and more."}
      </p>

      <div className="space-y-10">
        {grouped.map(([system, list]) => (
          <section key={`${vehicleSlug}-${system}`}>
            <h2 className="font-display text-2xl text-ink">{system}</h2>
            <div className="mt-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              {list.map((part) => (
                <PartCard key={part.id} part={part} />
              ))}
            </div>
          </section>
        ))}
      </div>
    </div>
  );
}
