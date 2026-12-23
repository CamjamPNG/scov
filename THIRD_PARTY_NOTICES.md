# Third-Party Notices

This file records upstream projects, licenses, and attribution for code and assets distributed with Scov. It currently covers planned upstream dependencies only; no third-party code is bundled in this repository yet.

## Helium

- Project: Helium — https://github.com/imputnet/helium/
- Role: primary upstream. Scov is intended to be a fork/derivative of Helium.
- License: GNU General Public License v3.0 (GPL-3.0)
- Candidate baseline: release 0.23.4, commit `e90dedf85ec38c4fdf6baf7374faedf627c8c736` (not yet fetched or verified)
- Attribution and license text must be preserved in source and redistributed builds.

## Chromium

- Project: The Chromium Projects — https://www.chromium.org/
- Role: browser engine underlying Helium and Scov.
- License: BSD-style licenses plus third-party licenses listed by the Chromium project. Full upstream notice files must accompany any redistributed build.

## Referenced projects (not bundled)

- Zen Browser — https://github.com/zen-browser/desktop — referenced for interface inspiration (Little Zen, Glance). No Zen code is bundled.

## Planned additions

Any new dependency, patch source, font, icon set, or asset added to Scov must be listed here with its source, version/commit, license, and required attribution before distribution. Components that cannot be redistributed (for example proprietary codecs or DRM modules) must be documented as not included.

## Scov license

Scov itself is distributed under GPL-3.0. See [LICENSE](LICENSE).
