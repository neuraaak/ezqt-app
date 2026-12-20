# Translation dependency policy

## Retained dependencies

`langdetect>=1.0.9,<2` and `defusedxml>=0.7.1,<0.8` remain supported runtime
dependencies. Their last stable releases date from 2021; release age alone is
not a reason to remove working functionality or weaken XML parsing. Do not
upgrade to prereleases automatically.

Weekly Dependabot checks in `.github/dependabot.yml` monitor releases. CI runs
`pip-audit` for known Python dependency advisories. The full Python 3.13–3.15
matrix exercises real, deterministic language detection and checks that XML
entities are rejected without overwriting catalogs. Import failure still uses
the existing language-detection fallback.

Re-evaluate this decision when a dependency fails on a supported Python,
receives a relevant security advisory, or a maintained replacement meets our
accuracy, offline operation, licensing and distribution requirements. A change
to the XML parser must retain entity protections; never replace it with an
unhardened stdlib parser. Any advisory exception needs an impact assessment and
an explicit removal condition.

## Candidate review: lect 0.4.1

Reviewed on 2026-12-20 in response to the
[maintainer's comment on issue #11](https://github.com/neuraaak/ezqt-app/issues/11#issuecomment-7792714081).
The candidate is **not adopted as a default dependency** by this change.

### Maintainer and provenance

The commenter uses the public account
[LiJiaHua1024](https://github.com/LiJiaHua1024), which owns the
[lect repository](https://github.com/LiJiaHua1024/lect). The published package
identifies the same handle as its author and points to that repository. These
public records support the attribution of the recommendation to the package's
maintainer; they do not establish an independently verified real-world identity
or any maintainer permissions in ezqt-app.

[PyPI 0.4.1 metadata](https://pypi.org/pypi/lect/0.4.1/json) reports Python >=3.10,
no Python runtime dependencies, and beta status. The wheel metadata and source
declare `MIT OR Apache-2.0` and include both licenses. PyPI lists five releases
from 0.1.0 through 0.4.1; the reviewed release was uploaded on 2026-12-15.

The Linux x86_64 ABI3 wheel and source distribution were downloaded without
installation. Their bytes matched the SHA-256 digests published by PyPI:

| Artifact | SHA-256 |
| --- | --- |
| `lect-0.4.1-cp310-abi3-manylinux2014_x86_64.manylinux_2_17_x86_64.whl` | `e15759d6bff7750a9e9255772be7d90d16b64683e311cf6535428800d7021b49` |
| `lect-0.4.1.tar.gz` | `8d531abbce5b1dd81b73718958a7166b01da166c0d57f82a4d4d71423114a5d9` |

PyPI's provenance endpoints return attestations identifying repository
`LiJiaHua1024/lect` and workflow `release.yml`. This review read that provenance
metadata; it did not independently verify the Sigstore certificate chain.
The Python resolver in the wheel matches the resolver in the sdist.

### Security and integration findings

- `pip-audit` reported no known advisories for the pinned Python package
  `lect==0.4.1` at review time. It does not audit the embedded Rust dependency
  graph or prove the absence of vulnerabilities.
- The reviewed runtime Python sources contain local inference and model
  downloading; no text-upload endpoint, shell execution or pickle-based model
  loading was identified in those paths. This is a scoped inspection, not a
  guarantee about every native code path or distributed binary.
- Official downloads check a fixed SHA-256 digest by default and replace their
  destination atomically. Models are about 33 MB (default) or 30 MB (fast),
  separate from the wheel. The default first-use download introduces network,
  storage and startup-latency requirements that our current detector avoids.
- In the **released** `src/lect/detector.py`, `resolve_model_path()` returns an
  existing explicit path, `LECT_MODEL_PATH`, package/repository model, current
  directory `models/` entry, or cache entry without checking its digest. Only
  a newly requested download goes through the verified downloader. A controlled
  check of the reviewed resolver confirmed that an arbitrary existing cache
  file is returned. The native extension was not loaded for this check.
- The downloader has a socket timeout but does not enforce the advertised model
  size or an overall byte limit. Its temporary name is per process, so concurrent
  downloads within one process also merit hardening before general adoption.
- The engine uses Rust/PyO3, memory mapping and native SIMD `unsafe` blocks. The
  loader checks tensor offsets and alignment; this review did not establish the
  complete safety of model dimensions and all native inference paths. `unsafe`
  itself is not evidence of malicious code or a demonstrated vulnerability.

Relevant source: [resolver](https://github.com/LiJiaHua1024/lect/blob/v0.4.1/src/lect/detector.py),
[downloader](https://github.com/LiJiaHua1024/lect/blob/v0.4.1/src/lect/download.py),
[native loader](https://github.com/LiJiaHua1024/lect/blob/v0.4.1/crates/lect/src/bundle.rs),
[release workflow](https://github.com/LiJiaHua1024/lect/blob/v0.4.1/.github/workflows/release.yml).

### Adoption conditions

The inspected paths show no evidence sufficient to label the package malicious,
but the available review does not justify calling it unconditionally safe.
Keep `langdetect` while its compatibility tests pass. Before considering lect:

1. Pin and review the wheel and native dependency graph for each target platform.
2. Provision an approved model with an independently checked digest; use an
   explicit absolute path, `auto_download=False`, and a trusted read-only location.
   Do not rely on ambient current-directory or existing-cache discovery.
3. Run offline accuracy and startup/resource tests on representative short UI
   strings; benchmark claims in the comment have not been independently reproduced.
4. Review model-boundary validation and resource limits, and add tests for model
   integrity, concurrent loading and supported Python/platform combinations.
