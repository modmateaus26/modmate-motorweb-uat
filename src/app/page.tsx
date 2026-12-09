import Link from "next/link";
import { VehicleFinder } from "@/components/vehicle-finder";
import { guides } from "@/lib/data/guides";
import { catalogStats, parts } from "@/lib/data/parts";
import { vehicles } from "@/lib/data/vehicles";
import { workshops } from "@/lib/data/workshops";

export default function HomePage() {
  const stats = catalogStats();
  const featuredParts = parts.filter((p) => p.kind === "upgrade" && p.checkedFitment).slice(0, 3);
  const featuredVehicles = vehicles.filter((v) => v.featured);

  return (
    <>
      <section className="hero-glow relative overflow-hidden">
        <div className="watermark" aria-hidden>
          SHOPTHEBUILD
        </div>
        <div className="relative mx-auto grid max-w-6xl gap-10 px-4 py-14 sm:px-6 lg:grid-cols-[1.05fr_0.95fr] lg:items-center lg:py-20">
          <div className="animate-rise">
            <p className="inline-flex rounded-[3px] border border-lime/50 px-3 py-1 text-[0.7rem] font-bold uppercase tracking-[0.1em] text-lime">
              Australian car mod planner
            </p>
            <h1 className="mt-5 font-display text-[clamp(2.35rem,5vw,4.35rem)] leading-[0.96] text-white">
              Your car.
              <br />
              <span className="text-lime">Your build.</span>
            </h1>
            <p className="mt-5 max-w-xl text-base leading-relaxed text-silver sm:text-lg">
              Full OEM coverage for your car, performance upgrades, and live chat to plan a custom
              project build before you spend.
            </p>
            <div className="mt-8 grid max-w-lg grid-cols-3 gap-3">
              {[
                [String(stats.oem), "OEM parts"],
                [String(stats.upgrades), "Upgrades"],
                ["Live", "Build chat"],
              ].map(([value, label]) => (
                <div
                  key={label}
                  className="border-l-2 border-orange pl-3"
                >
                  <p className="font-display text-xl text-white sm:text-2xl">{value}</p>
                  <p className="mt-1 text-[0.7rem] font-semibold uppercase tracking-[0.06em] text-silver/75">
                    {label}
                  </p>
                </div>
              ))}
            </div>
            <ul className="mt-6 space-y-2 text-sm text-silver">
              {["OEM systems + upgrades", "Live project advisor chat", "Road-use reminders"].map((item) => (
                <li key={item} className="flex items-center gap-2">
                  <span className="text-lime">✓</span> {item}
                </li>
              ))}
            </ul>
          </div>
          <div id="finder" className="animate-rise-delay scroll-mt-28">
            <VehicleFinder />
          </div>
        </div>
      </section>

      <section className="bg-paper text-ink">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <p className="text-[0.7rem] font-bold uppercase tracking-[0.1em] text-lime-deep">
            Start with a sound plan
          </p>
          <h2 className="mt-2 font-display text-3xl leading-none sm:text-4xl">
            Build guides for popular Australian cars
          </h2>
          <p className="mt-3 max-w-2xl text-ink/70">
            Read the reasoning before choosing parts. These guides explain what to check, what
            each upgrade changes and where a workshop quote matters.
          </p>
          <div className="mt-8 grid gap-4 md:grid-cols-3">
            {guides.map((guide, index) => (
              <Link
                key={guide.id}
                href={`/guides/${guide.slug}`}
                className="group rounded-[3px] border border-ink/10 bg-white p-5 transition-transform hover:-translate-y-0.5 hover:border-lime-deep/40"
                style={{ animationDelay: `${index * 80}ms` }}
              >
                <p className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-lime-deep">
                  {guide.vehicleLabel} · {guide.years}
                </p>
                <h3 className="mt-3 font-display text-xl leading-tight group-hover:text-lime-deep">
                  {guide.title}
                </h3>
                <p className="mt-2 text-sm text-ink/65">{guide.subtitle}</p>
                <span className="mt-4 inline-block text-sm font-bold text-ink">
                  Read guide ↗
                </span>
              </Link>
            ))}
          </div>
        </div>
      </section>

      <section className="border-y border-border bg-ink">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div>
              <p className="text-[0.7rem] font-bold uppercase tracking-[0.1em] text-lime">
                Parts catalog
              </p>
              <h2 className="mt-2 font-display text-3xl text-white sm:text-4xl">
                OEM systems for your car — plus the upgrade path
              </h2>
              <p className="mt-3 max-w-2xl text-silver/80">
                Every major OEM system is listed for each platform, alongside performance upgrades.
                Add parts to your garage, then ask live chat how to sequence a custom project.
              </p>
            </div>
            <Link
              href="/catalog"
              className="inline-flex h-11 items-center rounded-[3px] bg-lime px-4 text-sm font-bold text-ink hover:bg-lime-deep"
            >
              Open full catalog →
            </Link>
          </div>
          <div className="mt-8 grid gap-4 md:grid-cols-3">
            {featuredParts.map((part) => (
              <Link
                key={part.id}
                href={`/catalog/${part.slug}`}
                className="rounded-[3px] border border-border bg-panel p-5 transition-colors hover:border-lime/40"
              >
                <p className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-lime">
                  {part.brand} · {part.category}
                </p>
                <h3 className="mt-2 font-display text-xl text-white">{part.name}</h3>
                <p className="mt-2 line-clamp-2 text-sm text-silver/75">{part.summary}</p>
              </Link>
            ))}
          </div>
          <div className="mt-10">
            <p className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-silver/70">
              Popular platforms
            </p>
            <div className="mt-3 flex flex-wrap gap-2">
              {featuredVehicles.map((v) => (
                <Link
                  key={v.id}
                  href={`/cars/${v.slug}`}
                  className="rounded-[3px] border border-border bg-panel-2 px-3 py-2 text-sm font-semibold text-silver hover:border-lime/40 hover:text-lime"
                >
                  {v.make} {v.model} {v.generation}
                </Link>
              ))}
            </div>
          </div>
        </div>
      </section>

      <section id="workshops" className="scroll-mt-24 bg-paper text-ink">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <p className="text-[0.7rem] font-bold uppercase tracking-[0.1em] text-lime-deep">
            Local specialists
          </p>
          <h2 className="mt-2 font-display text-3xl sm:text-4xl">Find a workshop</h2>
          <p className="mt-3 max-w-2xl text-ink/70">
            Browse workshops that have applied and been approved. Check experience with your
            vehicle and get a written quote before booking.
          </p>
          <div className="mt-8 grid gap-4 md:grid-cols-3">
            {workshops.map((w) => (
              <div key={w.id} className="rounded-[3px] border border-ink/10 bg-white p-5">
                <p className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-lime-deep">
                  {w.plan} · {w.specialty}
                </p>
                <h3 className="mt-2 font-display text-xl">{w.name}</h3>
                <p className="mt-1 text-sm font-semibold text-ink/55">
                  {w.suburb}, {w.state}
                </p>
                <p className="mt-3 text-sm text-ink/70">{w.blurb}</p>
              </div>
            ))}
          </div>
          <Link
            href="/workshops"
            className="mt-6 inline-flex text-sm font-bold text-ink underline-offset-4 hover:underline"
          >
            View workshop directory →
          </Link>
        </div>
      </section>

      <section className="bg-ink">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <h2 className="font-display text-3xl text-white sm:text-4xl">
            Power is only useful when the whole car works.
          </h2>
          <div className="mt-8 grid gap-6 md:grid-cols-3">
            {[
              ["01", "Start healthy", "Service, scan and inspect the car. A tune cannot repair a mechanical fault."],
              ["02", "Build in order", "Tyres, brakes and cooling belong in the plan — not at the end of it."],
              ["03", "Use a specialist", "Choose a reputable Australian workshop familiar with your exact engine and gearbox."],
            ].map(([num, title, body]) => (
              <div key={num} className="border-t border-lime/40 pt-4">
                <p className="font-display text-lime">{num}</p>
                <h3 className="mt-2 font-display text-xl text-white">{title}</h3>
                <p className="mt-2 text-sm text-silver/80">{body}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section id="contact" className="scroll-mt-24 border-t border-border bg-panel">
        <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6">
          <h2 className="font-display text-3xl text-white">Send a message to ShopTheBuild</h2>
          <p className="mt-3 max-w-2xl text-silver/80">
            Questions from drivers, workshop enquiries, or a reply to an invitation — email{" "}
            <a className="text-lime hover:underline" href="mailto:hello@shopthebuild.com.au">
              hello@shopthebuild.com.au
            </a>
            .
          </p>
          <a
            href="mailto:hello@shopthebuild.com.au?subject=ShopTheBuild%20enquiry"
            className="mt-6 inline-flex h-11 items-center rounded-[3px] bg-orange px-5 text-sm font-bold text-white hover:bg-orange/90"
          >
            Email ShopTheBuild
          </a>
        </div>
      </section>
    </>
  );
}
