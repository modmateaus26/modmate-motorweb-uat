import type { Guide } from "@/lib/types";

export const guides: Guide[] = [
  {
    id: "audi-s3-8v",
    slug: "audi-s3-8v-2017-2020",
    title: "Make the most of a stock S3",
    subtitle: "Service and scan first, then balance a tune with heat and drivetrain checks.",
    vehicleLabel: "Audi S3 8V",
    years: "2017–2020",
    summary:
      "A practical upgrade order for the 8V S3: health first, Stage 1 calibration, then supporting cooling and brakes.",
    sections: [
      {
        heading: "Define the use case",
        body: "Street daily, occasional mountain run, or track day changes which parts belong first. Torque for overtakes is a different plan to lap-time chasing.",
      },
      {
        heading: "Treat tuning as a combination",
        body: "A flash alone is not a build. Intake path, fuel quality, DSG health and tyre compound decide whether the map feels strong or fragile.",
      },
      {
        heading: "Confirm fitment and road use",
        body: "Maker-listed products still need year, trim and engine-code checks. Exhaust noise and emissions rules differ by state — ask before you buy.",
      },
    ],
  },
  {
    id: "holden-vf-ss",
    slug: "holden-vf-ss-2013-2017",
    title: "A sensible V8 upgrade order",
    subtitle: "Tyres, brakes, intake, exhaust and calibration in a practical sequence.",
    vehicleLabel: "Holden VF SS",
    years: "2013–2017",
    summary:
      "Keep the LS3 reliable: grip and stopping power first, then bolt-ons and a logged calibration.",
    sections: [
      {
        heading: "Define the use case",
        body: "Highway cruiser, street tough or weekend track car. Each path changes tyre compound, brake spec and how aggressive the cam and exhaust should be.",
      },
      {
        heading: "Treat tuning as a combination",
        body: "Headers without a tune leave power on the table. A tune without tyres and brakes just makes the car faster into trouble.",
      },
      {
        heading: "Confirm fitment and road use",
        body: "Long-tube headers and loud exhausts often need engineering advice. Tell your insurer before the first drive.",
      },
    ],
  },
  {
    id: "civic-fk8",
    slug: "honda-civic-type-r-fk8-2017-2021",
    title: "Plan a reliable turbo hatch build",
    subtitle: "Understand tyre, cooling and fuel choices before chasing a dyno figure.",
    vehicleLabel: "Honda Civic Type R FK8",
    years: "2017–2021",
    summary:
      "Protect the K20C1 with cooling and fuel before Stage 2 hardware. Grip upgrades pay off immediately.",
    sections: [
      {
        heading: "Define the use case",
        body: "Daily street, mountain roads or circuit. FK8 already has strong brakes — tyres and heat management usually unlock more than a bigger turbo.",
      },
      {
        heading: "Treat tuning as a combination",
        body: "Downpipes want fuel and cooling support. Do not add Stage 2 hardware on a weak clutch or tired factory turbo.",
      },
      {
        heading: "Confirm fitment and road use",
        body: "Even maker-listed HKS parts need exact year confirmation. Check emissions and noise before fitting a high-flow cat.",
      },
    ],
  },
];

export function getGuideBySlug(slug: string) {
  return guides.find((g) => g.slug === slug);
}
