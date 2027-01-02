"""Published ShopTheBuild Australia products and their checkout prices in AUD cents."""

STORE_ID = '19311814'
TOKEN_ENV = 'PRINTFUL_STB_API_TOKEN'

# External variant IDs come from the published product in this store.
# The tee's 2XL and 3XL variants are currently unavailable.
PRODUCTS = {
    'stb-tee': {
        'name': 'STB Premium Tee',
        'product_id': 515209409,
        'variants': {
            'XS': ('6b388468315259', 5500),
            'S': ('6b388468315276', 5500),
            'M': ('6b388468315297', 5500),
            'L': ('6b3884683152a8', 5500),
            'XL': ('6b3884683152c7', 5500),
        },
    },
    'stb-hoodie': {
        'name': 'The Build Never Ends Dual-Sleeve Hoodie',
        'product_id': 515202134,
        'variants': {
            'S': ('6b387fdd621dd6', 8250),
            'M': ('6b387fdd621df7', 8250),
            'L': ('6b387fdd621e17', 8250),
            'XL': ('6b387fdd621e29', 8250),
            '2XL': ('6b387fdd621e37', 8550),
            '3XL': ('6b387fdd621e41', 8850),
            '4XL': ('6b387fdd621e51', 9150),
            '5XL': ('6b387fdd621e64', 9450),
        },
    },
    'stb-leggings': {
        'name': 'STB Racing Stripe Yoga Leggings',
        'product_id': 515196893,
        'variants': {
            'XS': ('6b38789b82fb42', 6150),
            'S': ('6b38789b82fb88', 6150),
            'M': ('6b38789b82fbb7', 6150),
            'L': ('6b38789b82fbd3', 6150),
            'XL': ('6b38789b82fbf1', 6150),
        },
    },
    'stb-dad-cap': {
        'name': 'STB Dad Cap',
        'product_id': 515198153,
        'variants': {'one-size': ('6b387a737d3f97', 3800)},
    },
    'stb-bucket-hat': {
        'name': 'STB Bucket Hat',
        'product_id': 515203087,
        'variants': {'one-size': ('6b3881024c6055', 4150)},
    },
    'stb-beanie': {
        'name': 'STB Cuffed Beanie',
        'product_id': 515209896,
        'variants': {'one-size': ('6b3884a9bb4755', 3400)},
    },
}

EXTERNAL_VARIANT_IDS = frozenset(
    external_id
    for product in PRODUCTS.values()
    for external_id, _ in product['variants'].values()
)
