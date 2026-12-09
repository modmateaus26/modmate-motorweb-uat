import Link from "next/link";

export function SiteFooter() {
  return (
    <footer className="border-t border-border bg-ink">
      <div className="mx-auto flex max-w-6xl flex-col gap-6 px-4 py-10 sm:px-6 md:flex-row md:items-start md:justify-between">
        <div>
          <p className="font-display text-lg text-white">
            <span className="text-lime">//</span> ShopTheBuild
          </p>
          <p className="mt-2 max-w-sm text-sm text-silver/80">
            Australian-market build planner and parts catalog. Indicative prices and gains —
            confirm VIN, fitment and road-use rules before ordering.
          </p>
        </div>
        <div className="flex flex-wrap gap-x-6 gap-y-2 text-sm font-semibold uppercase tracking-[0.06em] text-silver">
          <Link href="/catalog" className="hover:text-lime">
            Catalog
          </Link>
          <Link href="/guides" className="hover:text-lime">
            Guides
          </Link>
          <Link href="/workshops" className="hover:text-lime">
            Workshops
          </Link>
          <a href="mailto:hello@shopthebuild.com.au" className="hover:text-lime">
            hello@shopthebuild.com.au
          </a>
        </div>
      </div>
      <div className="border-t border-border/70">
        <p className="mx-auto max-w-6xl px-4 py-4 text-xs text-silver/60 sm:px-6">
          Sample catalog data for this upgrade build. Not affiliated with part makers shown.
          Modified does not automatically mean road legal.
        </p>
      </div>
    </footer>
  );
}
