import Link from "next/link";
import { notFound } from "next/navigation";
import { getGuideBySlug, guides } from "@/lib/data/guides";

type Props = { params: Promise<{ slug: string }> };

export async function generateStaticParams() {
  return guides.map((g) => ({ slug: g.slug }));
}

export async function generateMetadata({ params }: Props) {
  const { slug } = await params;
  const guide = getGuideBySlug(slug);
  if (!guide) return { title: "Guide" };
  return { title: guide.title, description: guide.summary };
}

export default async function GuideDetailPage({ params }: Props) {
  const { slug } = await params;
  const guide = getGuideBySlug(slug);
  if (!guide) notFound();

  return (
    <div className="bg-paper text-ink">
      <div className="border-b border-ink/10 bg-ink text-white">
        <div className="mx-auto max-w-3xl px-4 py-12 sm:px-6">
          <Link href="/guides" className="text-sm font-bold text-lime hover:underline">
            ← Guides
          </Link>
          <p className="mt-4 text-[0.7rem] font-bold uppercase tracking-[0.1em] text-lime">
            {guide.vehicleLabel} · {guide.years}
          </p>
          <h1 className="mt-2 font-display text-4xl leading-none sm:text-5xl">{guide.title}</h1>
          <p className="mt-4 text-silver">{guide.subtitle}</p>
        </div>
      </div>
      <article className="mx-auto max-w-3xl space-y-8 px-4 py-10 sm:px-6">
        <p className="text-lg leading-relaxed text-ink/80">{guide.summary}</p>
        {guide.sections.map((section) => (
          <section key={section.heading}>
            <h2 className="font-display text-2xl">{section.heading}</h2>
            <p className="mt-3 leading-relaxed text-ink/75">{section.body}</p>
          </section>
        ))}
        <div className="rounded-[3px] border border-lime/30 bg-white p-5">
          <p className="font-semibold">Ready to turn this into a parts list?</p>
          <p className="mt-2 text-sm text-ink/65">
            Open the catalog for this platform or ask the live project advisor for a custom
            sequence.
          </p>
          <Link href="/#finder" className="mt-4 inline-block text-sm font-bold text-lime-deep">
            Look up your car →
          </Link>
        </div>
      </article>
    </div>
  );
}
