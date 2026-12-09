import Link from "next/link";
import { notFound } from "next/navigation";
import { BuildSummary } from "@/components/build-summary";
import { CarPartsTabs } from "@/components/car-parts-tabs";
import { SyncVehicle } from "@/components/sync-vehicle";
import { getPartsForVehicle } from "@/lib/data/parts";
import { getVehicleBySlug, vehicles } from "@/lib/data/vehicles";

type Props = {
  params: Promise<{ slug: string }>;
};

export async function generateStaticParams() {
  return vehicles.map((v) => ({ slug: v.slug }));
}

export async function generateMetadata({ params }: Props) {
  const { slug } = await params;
  const vehicle = getVehicleBySlug(slug);
  if (!vehicle) return { title: "Vehicle" };
  return {
    title: `${vehicle.make} ${vehicle.model} ${vehicle.generation}`,
    description: `OEM parts and upgrades for ${vehicle.make} ${vehicle.model} ${vehicle.generation}.`,
  };
}

export default async function CarPage({ params }: Props) {
  const { slug } = await params;
  const vehicle = getVehicleBySlug(slug);
  if (!vehicle) notFound();

  const oem = getPartsForVehicle(vehicle.id, "oem");
  const upgrades = getPartsForVehicle(vehicle.id, "upgrade");

  return (
    <div className="bg-paper text-ink">
      <SyncVehicle vehicleId={vehicle.id} />
      <div className="border-b border-ink/10 bg-ink text-white">
        <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
          <Link href="/#finder" className="text-sm font-bold text-lime hover:underline">
            ← Change car
          </Link>
          <h1 className="mt-4 font-display text-4xl leading-none sm:text-5xl">
            {vehicle.years} {vehicle.make} {vehicle.model} {vehicle.generation}
          </h1>
          <p className="mt-3 text-silver">
            {vehicle.engine} · {vehicle.engineCode} · {vehicle.body}
          </p>
          <div className="mt-6 grid gap-3 sm:grid-cols-3">
            <div className="rounded-[3px] bg-panel p-4">
              <p className="text-[0.65rem] font-bold uppercase tracking-[0.06em] text-silver/70">
                Factory output
              </p>
              <p className="mt-1 font-display text-2xl text-white">
                {vehicle.factoryKw} kW / {vehicle.factoryHp} hp
              </p>
            </div>
            <div className="rounded-[3px] bg-panel p-4">
              <p className="text-[0.65rem] font-bold uppercase tracking-[0.06em] text-silver/70">
                Sensible first step
              </p>
              <p className="mt-1 font-semibold text-white">{vehicle.sensibleFirstStep}</p>
            </div>
            <div className="rounded-[3px] bg-panel p-4">
              <p className="text-[0.65rem] font-bold uppercase tracking-[0.06em] text-silver/70">
                Catalogue
              </p>
              <p className="mt-1 font-semibold text-white">
                {oem.length} OEM · {upgrades.length} upgrades
              </p>
            </div>
          </div>
          <p className="mt-5 max-w-3xl text-sm leading-relaxed text-silver/80">{vehicle.advice}</p>
        </div>
      </div>

      <div className="mx-auto max-w-6xl space-y-8 px-4 py-8 sm:px-6">
        <BuildSummary />
        <CarPartsTabs
          vehicleSlug={vehicle.slug}
          vehicleId={vehicle.id}
          oem={oem}
          upgrades={upgrades}
        />
      </div>
    </div>
  );
}
