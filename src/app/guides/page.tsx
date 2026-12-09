import Link from "next/link";
import { guides } from "@/lib/data/guides";

export const metadata = {
  title: "Build guides",
  description: "Practical upgrade reasoning for popular Australian performance cars.",
};

export default function GuidesPage() {
  return (
    <div className="bg-paper text-ink">
      <div className="border-b border-ink/10 bg-ink text-white">
        <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
          <p className="text-[0.7rem] font-bold uppercase tracking-[0.1em] text-lime">
            Build guides
          </p>
          <h1 className="mt-2 font-display text-4xl sm:text-5xl">
            Read the plan before you buy parts
          </h1>
        </div>
      </div>
      <div className="mx-auto grid max-w-6xl gap-4 px-4 py-10 sm:px-6 md:grid-cols-3">
        {guides.map((guide) => (
          <Link
            key={guide.id}
            href={`/guides/${guide.slug}`}
            className="rounded-[3px] border border-ink/10 bg-white p-5 transition-transform hover:-translate-y-0.5"
          >
            <p className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-lime-deep">
              {guide.vehicleLabel} · {guide.years}
            </p>
            <h2 className="mt-3 font-display text-2xl leading-tight">{guide.title}</h2>
            <p className="mt-2 text-sm text-ink/65">{guide.subtitle}</p>
          </Link>
        ))}
      </div>
    </div>
  );
}
