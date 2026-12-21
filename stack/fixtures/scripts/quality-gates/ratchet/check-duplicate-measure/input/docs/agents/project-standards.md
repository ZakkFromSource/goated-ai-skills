# Project Standards

## Commands And Checks

| Command | Purpose | Enforcement | Circularity | Source |
| --- | --- | --- | --- | --- |
| `npm test` | Unit tests | tooling-enforced | suite | `package.json` |

## Ratchets

| Measure | Recorded value | Direction | Command | Recorded on |
| --- | --- | --- | --- | --- |
| `coverage` | 81.5% | must not fall | `npm run coverage` | 2026-11-02 |
| lint-warnings | 12 | must not grow | `npm run lint` | 2026-11-02 |
| `lint-warnings` | 20 | must not grow | `npm run lint:all` | 2026-10-01 |
| bundle-size | 212 KB | must not grow | `npm run size` | 2026-11-02 |

## Last Updated

- Date: 2026-11-02
