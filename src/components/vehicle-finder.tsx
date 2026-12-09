"use client";

import { useMemo, useState, useTransition } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { getMakes, getModelsForMake, vehicles } from "@/lib/data/vehicles";
import { lookupSamplePlate, states } from "@/lib/data/plates";
import { useBuild } from "@/components/build-provider";
import { cn } from "@/lib/utils";

export function VehicleFinder() {
  const router = useRouter();
  const { setVehicleId } = useBuild();
  const [tab, setTab] = useState<"plate" | "manual">("plate");
  const [state, setState] = useState<string>("VIC");
  const [plate, setPlate] = useState("");
  const [make, setMake] = useState(vehicles[0]?.make ?? "");
  const [vehicleId, setLocalVehicleId] = useState(vehicles[0]?.id ?? "");
  const [error, setError] = useState<string | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [pending, startTransition] = useTransition();

  const makes = useMemo(() => getMakes(), []);
  const models = useMemo(() => getModelsForMake(make), [make]);

  function goToVehicle(id: string) {
    setVehicleId(id);
    const vehicle = vehicles.find((v) => v.id === id);
    if (!vehicle) return;
    startTransition(() => {
      router.push(`/cars/${vehicle.slug}`);
    });
  }

  function onPlateLookup(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setHint(null);
    const match = lookupSamplePlate(plate, state);
    if (!match) {
      setError(
        "No sample match for that plate. Try ABC123 (VIC), S3DEMO (NSW), VFSS16 (QLD), HILUX9 (WA), or switch to Make & model."
      );
      return;
    }
    setHint(match.description);
    goToVehicle(match.vehicleId);
  }

  function onManual(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!vehicleId) {
      setError("Choose a make and model.");
      return;
    }
    goToVehicle(vehicleId);
  }

  return (
    <div className="rounded-[3px] bg-paper p-5 text-ink shadow-[0_24px_60px_rgba(0,0,0,0.45)] sm:p-6">
      <div className="flex items-start gap-3">
        <div className="flex size-10 shrink-0 items-center justify-center rounded-[3px] bg-ink font-display text-sm text-lime">
          01
        </div>
        <div>
          <h2 className="font-display text-xl leading-none text-ink sm:text-2xl">
            Look up your plate
          </h2>
          <p className="mt-2 text-sm text-ink/70">
            Enter your registration and state, then choose your car. You can still pick a make
            and model.
          </p>
        </div>
      </div>

      <div className="mt-5 grid grid-cols-2 rounded-[3px] bg-paper-inset p-1">
        {(
          [
            ["plate", "Plate"],
            ["manual", "Make & model"],
          ] as const
        ).map(([id, label]) => (
          <button
            key={id}
            type="button"
            onClick={() => {
              setTab(id);
              setError(null);
              setHint(null);
            }}
            className={cn(
              "rounded-[3px] px-3 py-2 text-xs font-bold uppercase tracking-[0.08em] transition-colors",
              tab === id ? "bg-lime text-ink" : "text-ink/60 hover:text-ink"
            )}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === "plate" ? (
        <form onSubmit={onPlateLookup} className="mt-5 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-ink/60">
                State
              </Label>
              <Select value={state} onValueChange={(v) => v && setState(v)}>
                <SelectTrigger className="h-11 w-full rounded-[3px] border-ink/15 bg-white text-ink">
                  <SelectValue>{(v) => (v as string) || "State"}</SelectValue>
                </SelectTrigger>
                <SelectContent>
                  {states.map((s) => (
                    <SelectItem key={s} value={s}>
                      {s}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-ink/60">
                Registration or VIN
              </Label>
              <Input
                value={plate}
                onChange={(e) => setPlate(e.target.value.toUpperCase())}
                placeholder="ABC123"
                className="h-11 rounded-[3px] border-ink/15 bg-white uppercase text-ink"
                maxLength={17}
              />
            </div>
          </div>
          <Button
            type="submit"
            disabled={pending}
            className="h-12 w-full rounded-[3px] bg-orange text-base font-bold text-white hover:bg-orange/90"
          >
            {pending ? "Looking up…" : "Look up vehicle"}
          </Button>
          <p className="text-xs text-ink/55">
            Sample plates for this build: ABC123 (VIC), S3DEMO (NSW), VFSS16 (QLD), HILUX9 (WA).
            Live MotorWeb lookup can be wired later.
          </p>
        </form>
      ) : (
        <form onSubmit={onManual} className="mt-5 space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <Label className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-ink/60">
                Make
              </Label>
              <Select
                value={make}
                onValueChange={(v) => {
                  if (!v) return;
                  setMake(v);
                  const next = getModelsForMake(v)[0];
                  setLocalVehicleId(next?.id ?? "");
                }}
              >
                <SelectTrigger className="h-11 w-full rounded-[3px] border-ink/15 bg-white text-ink">
                  <SelectValue>{(v) => (v as string) || "Make"}</SelectValue>
                </SelectTrigger>
                <SelectContent>
                  {makes.map((m) => (
                    <SelectItem key={m} value={m}>
                      {m}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
            <div className="space-y-1.5">
              <Label className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-ink/60">
                Model / generation
              </Label>
              <Select value={vehicleId} onValueChange={(v) => v && setLocalVehicleId(v)}>
                <SelectTrigger className="h-11 w-full min-w-0 rounded-[3px] border-ink/15 bg-white text-ink">
                  <SelectValue>
                    {(v) => {
                      const match = models.find((m) => m.id === v);
                      return match
                        ? `${match.model} ${match.generation} · ${match.years}`
                        : "Model";
                    }}
                  </SelectValue>
                </SelectTrigger>
                <SelectContent className="min-w-[var(--anchor-width)]">
                  {models.map((v) => (
                    <SelectItem key={v.id} value={v.id}>
                      {v.model} {v.generation} · {v.years}
                    </SelectItem>
                  ))}
                </SelectContent>
              </Select>
            </div>
          </div>
          <Button
            type="submit"
            disabled={pending}
            className="h-12 w-full rounded-[3px] bg-lime text-base font-bold text-ink hover:bg-lime-deep"
          >
            {pending ? "Loading…" : "Show my mods →"}
          </Button>
          <p className="text-xs text-ink/55">
            Australian-market guide. Factory output can vary by build date and trim; confirm your
            VIN and engine before buying parts.
          </p>
        </form>
      )}

      {hint && (
        <p className="mt-3 rounded-[3px] border border-lime-deep/30 bg-lime/20 px-3 py-2 text-sm text-ink">
          Matched: {hint}
        </p>
      )}
      {error && (
        <p className="mt-3 rounded-[3px] border border-destructive/40 bg-destructive/10 px-3 py-2 text-sm text-destructive">
          {error}
        </p>
      )}
    </div>
  );
}
