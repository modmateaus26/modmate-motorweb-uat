import type { Workshop } from "@/lib/types";

export const workshops: Workshop[] = [
  {
    id: "999brakes",
    name: "999Brakes by 999Automotive",
    suburb: "Lidcombe",
    state: "NSW",
    specialty: "Brakes",
    plan: "Basic",
    blurb:
      "Brake upgrades, pads, rotors and performance braking setups for street and track builds.",
    phone: "info@999brakes.com",
    website: "https://www.999brakes.com.au",
  },
  {
    id: "sample-tune-lab",
    name: "Sample Dyno Lab",
    suburb: "Campbellfield",
    state: "VIC",
    specialty: "Tuning",
    plan: "Featured",
    blurb:
      "Sample listing — ECU calibration, logging and supporting bolt-on packages for turbo and NA platforms.",
  },
  {
    id: "sample-4wd",
    name: "Sample 4WD Fabrication",
    suburb: "Archerfield",
    state: "QLD",
    specialty: "4WD / diesel",
    plan: "Basic",
    blurb:
      "Sample listing — diesel remaps, intercoolers and towing-focused supporting upgrades.",
  },
];
