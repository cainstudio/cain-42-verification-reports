# Ironclad Reproducibility

- Two clean builds in separate temp dirs produce byte-identical archives (fixed timestamps, sorted paths,
  normalized permissions, manifest excludes itself — no circular self-hash).
- `reproduce.py` validates the manifest, rejects unsafe/duplicate paths and unexpected files, and
  detects tampering (nonzero exit).
- Release-only suite discloses skips for absent engine source; it never reports them as passed.
