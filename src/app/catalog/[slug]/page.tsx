import Link from "next/link";
import { notFound } from "next/navigation";
import { PartCard } from "@/components/part-card";
import {
  formatAud,
  getPartBySlug,
  getPartsForVehicle,
  parts,
  vehicleLabelsForPart,
} from "@/lib/data/parts";
import { getVehicleById } from "@/lib/data/vehicles";

type Props = {
  params: Promise<{ slug: string }>;
};

export async function generateStaticParams() {
  return parts.map((p) => ({ slug: p.slug }));
}

export async function generateMetadata({ params }: Props) {
  const { slug } = await params;
  const part = getPartBySlug(slug);
  if (!part) return { title: "Part" };
  return {
    title: `${part.brand} ${part.name}`,
    description: part.summary,
  };
}

export default async function PartDetailPage({ params }: Props) {
  const { slug } = await params;
  const part = getPartBySlug(slug);
  if (!part) notFound();

  const relatedVehicleId = part.vehicleIds[0];
  const related = relatedVehicleId
    ? getPartsForVehicle(relatedVehicleId, part.kind)
        .filter((p) => p.id !== part.id && p.category === part.category)
        .slice(0, 3)
    : [];

  return (
    <div className="bg-paper text-ink">
      <div className="border-b border-ink/10 bg-ink text-white">
        <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
          <Link href="/catalog" className="text-sm font-bold text-lime hover:underline">
            ← Catalog
          </Link>
          <p className="mt-4 text-[0.7rem] font-bold uppercase tracking-[0.1em] text-lime">
            {part.kind === "oem" ? "OEM part" : "Upgrade"} · {part.system}
          </p>
          <h1 className="mt-2 font-display text-4xl leading-none sm:text-5xl">{part.name}</h1>
          <p className="mt-3 text-lg text-silver">
            {part.brand}
            {part.oemNumber ? ` · ${part.oemNumber}` : ""}
          </p>
        </div>
      </div>

      <div className="mx-auto grid max-w-6xl gap-8 px-4 py-10 lg:grid-cols-[1fr_340px] sm:px-6">
        <div className="space-y-6">
          <p className="text-base leading-relaxed text-ink/80">{part.summary}</p>
          <p className="text-sm text-ink/65">{part.fitmentNote}</p>
          <dl className="grid gap-3 sm:grid-cols-2">
            {[
              ["Category", part.category],
              ["Stage", part.stage],
              ["Typical effect", part.typicalEffect],
              [
                "Estimated gain",
                part.gainHpMax > 0
                  ? `+${part.gainHpMin}–${part.gainHpMax} hp`
                  : "No direct HP gain",
              ],
              [
                "Parts only",
                `${formatAud(part.partsPriceMin)}–${formatAud(part.partsPriceMax)}`,
              ],
              [
                "Typical fitted",
                `${formatAud(part.fittedPriceMin)}–${formatAud(part.fittedPriceMax)}`,
              ],
            ].map(([k, v]) => (
              <div key={k} className="rounded-[3px] border border-ink/10 bg-white p-4">
                <dt className="text-[0.65rem] font-bold uppercase tracking-[0.06em] text-ink/45">
                  {k}
                </dt>
                <dd className="mt-1 font-semibold">{v}</dd>
              </div>
            ))}
          </dl>
          <div>
            <p className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-ink/45">
              Fits
            </p>
            <ul className="mt-2 space-y-1">
              {vehicleLabelsForPart(part).map((label, i) => {
                const v = getVehicleById(part.vehicleIds[i]!);
                return (
                  <li key={label}>
                    {v ? (
                      <Link href={`/cars/${v.slug}`} className="font-semibold text-lime-deep hover:underline">
                        {label}
                      </Link>
                    ) : (
                      label
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        </div>
        <div>
          <PartCard part={part} />
        </div>
      </div>

      {related.length > 0 && (
        <div className="border-t border-ink/10 bg-white">
          <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
            <h2 className="font-display text-2xl">Related in {part.category}</h2>
            <div className="mt-6 grid gap-4 md:grid-cols-3">
              {related.map((p) => (
                <PartCard key={p.id} part={p} compact />
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
