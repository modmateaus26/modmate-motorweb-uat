import type { Vehicle } from "@/lib/types";

export const vehicles: Vehicle[] = [
  {
    id: "honda-civic-type-r-fk8",
    slug: "honda-civic-type-r-fk8",
    make: "Honda",
    model: "Civic Type R",
    generation: "FK8",
    years: "2017–2021",
    yearFrom: 2017,
    yearTo: 2021,
    engine: "2.0L turbo petrol",
    engineCode: "K20C1",
    body: "Hatchback",
    factoryKw: 228,
    factoryHp: 306,
    sensibleFirstStep: "Health check + Stage 1 tune",
    earlyPotentialPct: "10–25%",
    advice:
      "Turbo Hondas reward cooling, fuel and tyre upgrades before chasing a big turbo. Confirm the factory turbo health and clutch life before a Stage 2 tune.",
    featured: true,
    oemBrand: "Honda",
  },
  {
    id: "audi-s3-8v",
    slug: "audi-s3-8v",
    make: "Audi",
    model: "S3",
    generation: "8V",
    years: "2017–2020",
    yearFrom: 2017,
    yearTo: 2020,
    engine: "2.0L turbo petrol",
    engineCode: "CYFB / DNUC",
    body: "Sedan",
    factoryKw: 213,
    factoryHp: 286,
    sensibleFirstStep: "Service, scan, then Stage 1 calibration",
    earlyPotentialPct: "15–30%",
    advice:
      "Make the most of a stock S3 with a balanced tune, heat management and drivetrain checks. Confirm DSG service history before adding torque.",
    featured: true,
    oemBrand: "Audi / Volkswagen Group",
  },
  {
    id: "holden-vf-ss",
    slug: "holden-vf-ss",
    make: "Holden",
    model: "Commodore SS",
    generation: "VF",
    years: "2013–2017",
    yearFrom: 2013,
    yearTo: 2017,
    engine: "6.2L V8 petrol",
    engineCode: "LS3",
    body: "Sedan",
    factoryKw: 270,
    factoryHp: 362,
    sensibleFirstStep: "Tyres, brakes, then intake/exhaust + calibration",
    earlyPotentialPct: "8–20%",
    advice:
      "A sensible V8 upgrade order starts with tyres and brakes, then intake, exhaust and calibration. Confirm camshaft and oiling condition before asking for more rpm.",
    featured: true,
    oemBrand: "Holden / GM",
  },
  {
    id: "toyota-hilux-gun126",
    slug: "toyota-hilux-gun126",
    make: "Toyota",
    model: "Hilux SR",
    generation: "GUN126R",
    years: "2015–2020",
    yearFrom: 2015,
    yearTo: 2020,
    engine: "2.8L 4-cyl diesel",
    engineCode: "1GD-FTV",
    body: "Dual-cab ute",
    factoryKw: 130,
    factoryHp: 174,
    sensibleFirstStep: "Health check, tyres, then remap",
    earlyPotentialPct: "10–20%",
    advice:
      "Diesel utes respond well to careful remaps and cooling upgrades. Confirm DPF/EGR health and tyre load ratings before adding torque for towing.",
    oemBrand: "Toyota",
  },
  {
    id: "subaru-wrx-va",
    slug: "subaru-wrx-va",
    make: "Subaru",
    model: "WRX",
    generation: "VA",
    years: "2014–2021",
    yearFrom: 2014,
    yearTo: 2021,
    engine: "2.0L turbo petrol",
    engineCode: "FA20DIT",
    body: "Sedan",
    factoryKw: 197,
    factoryHp: 264,
    sensibleFirstStep: "Intake, intercooler path, then Stage 1 tune",
    earlyPotentialPct: "12–25%",
    advice:
      "Protect the FA20 with fuel quality, oiling and heat management. Pair any tune with supporting cooling and confirm AOS condition.",
    oemBrand: "Subaru",
  },
  {
    id: "ford-mustang-s550",
    slug: "ford-mustang-s550",
    make: "Ford",
    model: "Mustang GT",
    generation: "S550",
    years: "2015–2023",
    yearFrom: 2015,
    yearTo: 2023,
    engine: "5.0L V8 petrol",
    engineCode: "Coyote",
    body: "Coupe",
    factoryKw: 339,
    factoryHp: 455,
    sensibleFirstStep: "Intake/exhaust + calibration on quality fuel",
    earlyPotentialPct: "8–18%",
    advice:
      "Coyote Mustangs reward a clean intake/exhaust path and a conservative calibration. Confirm cooling and tyre compound before track days.",
    oemBrand: "Ford",
  },
];

export function getVehicleById(id: string) {
  return vehicles.find((v) => v.id === id);
}

export function getVehicleBySlug(slug: string) {
  return vehicles.find((v) => v.slug === slug);
}

export function getMakes() {
  return [...new Set(vehicles.map((v) => v.make))].sort();
}

export function getModelsForMake(make: string) {
  return vehicles.filter((v) => v.make === make);
}
