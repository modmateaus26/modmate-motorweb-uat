import { Suspense } from "react";
import { CatalogFilters } from "@/components/catalog-filters";
import { PartCard } from "@/components/part-card";
import {
  catalogStats,
  categories,
  searchParts,
  stages,
  systems,
} from "@/lib/data/parts";
import { vehicles } from "@/lib/data/vehicles";

type Props = {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
};

export const metadata = {
  title: "Parts catalog",
  description:
    "OEM parts and performance upgrades for Australian project vehicles — filter by car, system and stage.",
};

export default async function CatalogPage({ searchParams }: Props) {
  const sp = await searchParams;
  const q = typeof sp.q === "string" ? sp.q : undefined;
  const category = typeof sp.category === "string" ? sp.category : undefined;
  const stage = typeof sp.stage === "string" ? sp.stage : undefined;
  const vehicle = typeof sp.vehicle === "string" ? sp.vehicle : undefined;
  const kind = typeof sp.kind === "string" ? sp.kind : undefined;
  const system = typeof sp.system === "string" ? sp.system : undefined;

  const results = searchParts({
    q,
    category,
    stage,
    vehicleId: vehicle,
    kind,
    system,
  }).sort((a, b) => {
    if (a.kind !== b.kind) return a.kind === "oem" ? -1 : 1;
    return a.name.localeCompare(b.name);
  });

  const stats = catalogStats();

  return (
    <div className="bg-paper text-ink">
      <div className="border-b border-ink/10 bg-ink text-white">
        <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
          <p className="text-[0.7rem] font-bold uppercase tracking-[0.1em] text-lime">
            Parts catalog
          </p>
          <h1 className="mt-2 font-display text-4xl leading-none sm:text-5xl">
            Every OEM system. Every upgrade path.
          </h1>
          <p className="mt-4 max-w-2xl text-silver/85">
            Browse genuine-style OEM coverage for your vehicle plus performance upgrades. Add
            parts to your build, then ask the live advisor for a custom project plan.
          </p>
          <div className="mt-6 flex flex-wrap gap-4 text-sm">
            <span className="rounded-[3px] border border-border bg-panel px-3 py-1.5">
              <strong className="text-lime">{stats.oem}</strong> OEM parts
            </span>
            <span className="rounded-[3px] border border-border bg-panel px-3 py-1.5">
              <strong className="text-lime">{stats.upgrades}</strong> upgrades
            </span>
            <span className="rounded-[3px] border border-border bg-panel px-3 py-1.5">
              <strong className="text-lime">{stats.systems}</strong> systems
            </span>
          </div>
        </div>
      </div>

      <div className="mx-auto max-w-6xl space-y-6 px-4 py-8 sm:px-6">
        <Suspense fallback={<div className="h-28 rounded-[3px] bg-ink/5" />}>
          <CatalogFilters
            categories={categories}
            stages={stages}
            vehicles={vehicles}
            systems={systems}
          />
        </Suspense>

        <p className="text-sm font-semibold text-ink/60">
          Showing {results.length} part{results.length === 1 ? "" : "s"}
          {kind === "oem" ? " · OEM only" : kind === "upgrade" ? " · upgrades only" : ""}
        </p>

        {results.length === 0 ? (
          <div className="rounded-[3px] border border-dashed border-ink/20 bg-white p-10 text-center">
            <p className="font-display text-2xl">No parts matched</p>
            <p className="mt-2 text-ink/60">
              Clear filters or try another vehicle / system. Live chat can still advise a custom
              plan.
            </p>
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {results.map((part) => (
              <PartCard key={part.id} part={part} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
