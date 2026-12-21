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
| bundle-size | 212 KB | must not grow | `npm run size` | 2026-11-02 |
| type-errors | 3 | must not grow | `` `npm bin`/tsc --noEmit \| grep -c error `` | 2026-12-01 |

## Last Updated

- Date: 2026-11-02
