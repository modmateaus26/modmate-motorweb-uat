"use client";

import Link from "next/link";
import { BuildSummary } from "@/components/build-summary";
import { PartCard } from "@/components/part-card";
import { useBuild } from "@/components/build-provider";
import { getVehicleById } from "@/lib/data/vehicles";

export default function GaragePage() {
  const { selected, vehicleId, ready } = useBuild();
  const vehicle = vehicleId ? getVehicleById(vehicleId) : undefined;

  return (
    <div className="bg-paper text-ink">
      <div className="border-b border-ink/10 bg-ink text-white">
        <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
          <p className="text-[0.7rem] font-bold uppercase tracking-[0.1em] text-lime">
            My garage
          </p>
          <h1 className="mt-2 font-display text-4xl">Saved build</h1>
          <p className="mt-3 text-silver/80">
            {vehicle
              ? `${vehicle.make} ${vehicle.model} ${vehicle.generation}`
              : "No vehicle selected yet — pick a car from the planner."}
          </p>
          <p className="mt-2 text-sm text-silver/60">
            Builds are saved on this device. Open live chat to refine a custom project plan.
          </p>
        </div>
      </div>

      <div className="mx-auto max-w-6xl space-y-8 px-4 py-8 sm:px-6">
        <BuildSummary />

        {!ready ? (
          <p className="text-ink/60">Loading garage…</p>
        ) : selected.length === 0 ? (
          <div className="rounded-[3px] border border-dashed border-ink/20 bg-white p-10 text-center">
            <p className="font-display text-2xl">No parts in this build yet</p>
            <p className="mt-2 text-ink/60">
              Add OEM parts and upgrades from a vehicle page or the catalog.
            </p>
            <div className="mt-5 flex flex-wrap justify-center gap-3">
              <Link
                href="/#finder"
                className="rounded-[3px] bg-lime px-4 py-2 text-sm font-bold text-ink"
              >
                Choose a car
              </Link>
              <Link
                href="/catalog"
                className="rounded-[3px] border border-ink/15 bg-white px-4 py-2 text-sm font-bold"
              >
                Browse catalog
              </Link>
            </div>
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {selected.map((part) => (
              <PartCard key={part.id} part={part} />
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
