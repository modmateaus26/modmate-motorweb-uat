"use client";

import Link from "next/link";
import { Button } from "@/components/ui/button";
import { useBuild } from "@/components/build-provider";
import { estimateBuild } from "@/lib/build-math";
import { formatAud } from "@/lib/data/parts";

export function BuildSummary() {
  const { selected, clearParts, ready } = useBuild();
  const stats = estimateBuild(selected);

  if (!ready) {
    return (
      <div className="rounded-[3px] border border-border bg-panel p-5 text-silver">
        Loading garage…
      </div>
    );
  }

  return (
    <div className="rounded-[3px] border border-border bg-panel p-5 shadow-lg">
      <div className="flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-lime">
            Performance planner
          </p>
          <h2 className="mt-1 font-display text-2xl text-white">Your build</h2>
        </div>
        <div className="flex gap-2">
          <Button
            type="button"
            variant="outline"
            onClick={clearParts}
            disabled={selected.length === 0}
            className="rounded-[3px] border-border text-silver"
          >
            Clear
          </Button>
          <Link
            href="/garage"
            className="inline-flex h-8 items-center justify-center rounded-[3px] bg-lime px-3 text-sm font-bold text-ink hover:bg-lime-deep"
          >
            Open garage
          </Link>
        </div>
      </div>

      <div className="mt-5 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        {[
          ["Selected upgrades", String(stats.count)],
          ["Parts estimate", formatAud(stats.partsEstimate)],
          ["Fitted estimate", formatAud(stats.fittedEstimate)],
          ["Indicative gain", stats.gainLabel],
        ].map(([label, value]) => (
          <div key={label} className="rounded-[3px] bg-[#1A1C1F] p-3">
            <p className="text-[0.65rem] font-bold uppercase tracking-[0.06em] text-silver/70">
              {label}
            </p>
            <p className="mt-1 text-lg font-bold text-white">{value}</p>
          </div>
        ))}
      </div>

      <div className="mt-5">
        <p className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-silver/70">
          Recommended install order
        </p>
        {stats.installOrder.length === 0 ? (
          <p className="mt-2 text-sm text-silver/80">
            Add upgrades below to create a recommended install order.
          </p>
        ) : (
          <ol className="mt-3 space-y-2">
            {stats.installOrder.map((part, index) => (
              <li
                key={part.id}
                className="flex items-start gap-3 rounded-[3px] border border-border/80 bg-panel-2 px-3 py-2 text-sm"
              >
                <span className="font-display text-lime">{index + 1}</span>
                <span>
                  <span className="font-semibold text-white">{part.name}</span>
                  <span className="text-silver/70"> · {part.brand}</span>
                </span>
              </li>
            ))}
          </ol>
        )}
      </div>

      <p className="mt-4 text-xs leading-relaxed text-silver/65">
        Horsepower guide: gains from multiple parts overlap and must not be added together. The
        planner shows one indicative range from the strongest selected power upgrade. Prices are
        AUD midpoints of typical retail ranges.
      </p>
    </div>
  );
}
