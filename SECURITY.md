# Security Policy

## Reporting a vulnerability

Do not open a public issue for security vulnerabilities.

- Preferred: open a private [GitHub security advisory](https://github.com/CamjamPNG/scov/security/advisories/new) for this repository.
- Include reproduction steps, affected build/artifact, and impact.

Scov has no released builds yet. This policy will be updated with a response-time commitment and supported-version table once releases exist.

## Supported versions

| Version | Supported |
| --- | --- |
| None released | — |

## Security commitments

Derived from the Scov specification:

- Preserve Chromium sandboxing, site isolation, certificate validation, and safe browsing protections where supported.
- Do not use unsafe launch flags or disable security features for benchmark scores.
- Never disable Windows security protections.
- Track security patches from Helium and Chromium upstream; never ship a stale Chromium build as a daily driver.
- Verify upstream update endpoints and trust boundaries before the derivative build uses them. An upstream Helium updater must never be allowed to replace Scov with Helium.
- If Scov has no signed update infrastructure, automatic updates stay disabled and releases document the manual, verified update process.
- Keep dependencies and third-party code disclosed in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
- Report background network destinations and consent settings publicly.

## Build integrity

- Builds are unsigned unless release notes state otherwise.
- No proprietary DRM or codec components are redistributed unless rights allow it.
- Release artifacts will list upstream revision, artifact hashes, and verification steps once the build pipeline exists.
