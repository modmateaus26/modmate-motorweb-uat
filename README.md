# ShopTheBuild

Australian car mod planner and parts catalog for [shopthebuild.com.au](https://www.shopthebuild.com.au).

## What it does

- Look up a vehicle (sample plates or make/model)
- Browse **OEM parts** across every major system for that car
- Browse **performance upgrades** with AUD ranges and install order
- Save a garage build on-device
- **Live project advisor chat** for custom build advice

## Run locally

```bash
npm install
npm run dev -- --hostname 127.0.0.1 --port 43127
```

Open [http://127.0.0.1:43127](http://127.0.0.1:43127).

### Sample plates

| Plate  | State | Vehicle              |
|--------|-------|----------------------|
| ABC123 | VIC   | Honda Civic Type R FK8 |
| S3DEMO | NSW   | Audi S3 8V           |
| VFSS16 | QLD   | Holden VF SS         |
| HILUX9 | WA    | Toyota Hilux GUN126  |

## Live chat

`POST /api/chat` powers the floating advisor.

- Without `OPENAI_API_KEY`, a catalogue-aware local advisor answers using OEM + upgrade data.
- With `OPENAI_API_KEY` set (optional `OPENAI_MODEL`, default `gpt-4o-mini`), replies use OpenAI and fall back to the local advisor if the API fails.

## Stack

Next.js, TypeScript, Tailwind CSS, shadcn/ui.

## Notes

OEM part numbers in this repo are **synthetic demo identifiers** for catalogue structure. Wire a live EPC / TecDoc / dealer feed for production VIN-exact numbering. Plate lookup is sample-only until MotorWeb (or similar) is connected.
