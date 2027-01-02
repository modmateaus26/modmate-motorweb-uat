"""Evidence-only output and AUD unit economics for the one-off pilot."""
from decimal import Decimal
import math


def gain_note(part):
    # Only a reviewed range for this exact application, never additive.
    bounds = part.get('verified_gain_kw')
    if (not part.get('gain_source') or not isinstance(bounds, list) or len(bounds) != 2
            or any(type(n) not in (int,float) or not math.isfinite(n) for n in bounds)
            or not 0 <= bounds[0] <= bounds[1]):
        return 'No supported kW or hp gain is published for this combination.'
    lo, hi = bounds
    return (f'Indicative gain {lo:g}–{hi:g} kW ({lo*1.341022:.1f}–{hi*1.341022:.1f} hp). '
            'Confirm on the same dyno under comparable conditions.')


def economics(inputs, outputs, input_aud_per_million, output_aud_per_million, overhead_aud):
    if any(type(n) is not int or n < 0 for n in (inputs, outputs)):
        raise ValueError('Expected nonnegative integer token counts')
    a, b, overhead = map(Decimal, (input_aud_per_million, output_aud_per_million, overhead_aud))
    if any(not value.is_finite() or value < 0 for value in (a,b,overhead)):
        raise ValueError('Expected nonnegative Australian dollar costs')
    cost = (a*inputs+b*outputs)/1_000_000
    if not cost:
        raise ValueError('Positive measured generation cost required')
    return cost, max(0,int((Decimal('5.00')-overhead)//cost))


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description='Estimate A$5 coverage using a representative report and actual AUD rates.')
    parser.add_argument('input_tokens',type=int)
    parser.add_argument('output_tokens',type=int)
    parser.add_argument('input_aud_per_million')
    parser.add_argument('output_aud_per_million')
    parser.add_argument('overhead_aud',help='All non-model costs per purchase including processing and tax')
    args = parser.parse_args()
    cost, count = economics(*vars(args).values())
    print(f'Estimated AI cost per build A${cost:.6f}. One A$5 purchase covers {count} such generations.')
    print('This is an economic estimate only. Unlimited access has no report cap.')
