# Catalog Coverage

Source: `artifacts/monetization/CAIN42_MEGA_MONETIZATION_CATALOG.json`
(sha256 `872429046135a0a8828e80b1c73bd6974b0f25b7c2fe925c2c3f1511e339678b`).

- Records: **8324** · unique way_id: **8324** · duplicate ids: **0**
- By source type: {'invention': 7018, 'product': 525, 'hosted-service': 315, 'product-line': 216, 'catalog-core': 52, 'catalog-console': 32, 'catalog-gates': 38, 'catalog-apps': 42, 'catalog-developer': 36, 'catalog-channels': 36, 'moat': 14}
- By status class: {'candidate-pre-prior-art': 1490, 'engineering-innovation': 4364, 'implementation': 1164, 'live': 201, 'business plan': 69, 'PRODUCTION': 85, 'LIVE': 5, 'UNIT_TESTED': 21, 'TECHNICAL FOUNDATION (not deployed)': 66, 'PRODUCT SPECIFICATION (not deployed, no customers)': 84, 'TESTED library': 60, 'ARCHITECTURE / TESTED library (not deployed)': 144, 'TECHNICAL FOUNDATION (not a product, not deployed)': 72, 'PROPOSED/NOT DEPLOYED': 6, 'hosted': 282, 'starter': 33, '': 164, 'canonical-moat': 14}
- Marked `tested` in the status field: **7018** (self-declared, not verified here)
- Partitioned into 8 deterministic shards; each shard's count and SHA-256 are in
  `registry/catalog_index.json`.

**Coverage gate: PARTIAL.** Records are enumerated and hashed, but mapping each record to a
working implementation/test was not performed; presence is not proof of a product.
