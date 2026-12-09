import Link from "next/link";
import { workshops } from "@/lib/data/workshops";

export const metadata = {
  title: "Workshops",
  description: "Australian workshops for tuning, brakes, fabrication and diesel builds.",
};

export default function WorkshopsPage() {
  return (
    <div className="bg-paper text-ink">
      <div className="border-b border-ink/10 bg-ink text-white">
        <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
          <p className="text-[0.7rem] font-bold uppercase tracking-[0.1em] text-lime">
            Workshop directory
          </p>
          <h1 className="mt-2 font-display text-4xl sm:text-5xl">Find a local specialist</h1>
          <p className="mt-4 max-w-2xl text-silver/80">
            Approved listings appear after ShopTheBuild reviews an application. Some entries below
            are sample placeholders while the directory fills out.
          </p>
        </div>
      </div>
      <div className="mx-auto grid max-w-6xl gap-4 px-4 py-10 sm:px-6 md:grid-cols-3">
        {workshops.map((w) => (
          <div key={w.id} className="rounded-[3px] border border-ink/10 bg-white p-5">
            <p className="text-[0.7rem] font-bold uppercase tracking-[0.08em] text-lime-deep">
              {w.plan} · {w.specialty}
            </p>
            <h2 className="mt-2 font-display text-2xl">{w.name}</h2>
            <p className="mt-1 text-sm font-semibold text-ink/55">
              {w.suburb}, {w.state}
            </p>
            <p className="mt-3 text-sm text-ink/70">{w.blurb}</p>
            {w.website && (
              <a
                href={w.website}
                target="_blank"
                rel="noreferrer"
                className="mt-4 inline-block text-sm font-bold text-lime-deep hover:underline"
              >
                Website ↗
              </a>
            )}
          </div>
        ))}
      </div>
      <div className="border-t border-ink/10 bg-white">
        <div className="mx-auto max-w-6xl px-4 py-10 sm:px-6">
          <h2 className="font-display text-2xl">List your workshop</h2>
          <p className="mt-2 max-w-2xl text-ink/70">
            Founding offer: first five approved workshops can secure Featured for $49/month for
            six months. Email{" "}
            <a className="font-semibold text-lime-deep" href="mailto:hello@shopthebuild.com.au">
              hello@shopthebuild.com.au
            </a>{" "}
            to apply.
          </p>
          <Link href="/#contact" className="mt-4 inline-block text-sm font-bold">
            Contact ShopTheBuild →
          </Link>
        </div>
      </div>
    </div>
  );
}
