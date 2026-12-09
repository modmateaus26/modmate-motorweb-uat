import type { PlateLookupResult } from "@/lib/types";

/** Sample plate → vehicle map for local demos. Live MotorWeb lookup is not wired here. */
export const samplePlates: PlateLookupResult[] = [
  {
    plate: "ABC123",
    state: "VIC",
    description: "HONDA Civic Type R FK8 · 2.0L turbo · 2018",
    vehicleId: "honda-civic-type-r-fk8",
  },
  {
    plate: "S3DEMO",
    state: "NSW",
    description: "AUDI S3 8V · 2.0L turbo · 2019",
    vehicleId: "audi-s3-8v",
  },
  {
    plate: "VFSS16",
    state: "QLD",
    description: "HOLDEN Commodore SS VF · 6.2L V8 · 2016",
    vehicleId: "holden-vf-ss",
  },
  {
    plate: "HILUX9",
    state: "WA",
    description: "TOYOTA Hilux SR GUN126R · 2.8L diesel · 2019",
    vehicleId: "toyota-hilux-gun126",
  },
];

export function lookupSamplePlate(plate: string, state: string) {
  const normalised = plate.trim().toUpperCase().replace(/\s+/g, "");
  return samplePlates.find(
    (p) => p.plate === normalised && p.state === state.toUpperCase()
  );
}

export const states = ["VIC", "NSW", "QLD", "SA", "WA", "TAS", "ACT", "NT"] as const;
