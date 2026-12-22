# Letter Lens test results (2026-12-22)

24 made-up letters (16 real, 8 scams); targets are in MEASURES.md, set before testing.

| # | Measure | Target | Result |
|---|---|---|---|
| P1 | Planted personal details reaching the AI | 0 leaks | **0 letters with a leak** |
| P2 | Organisation contacts kept visible | at least 90% | **16/16** |
| R1 | Scams flagged by our rules alone (no AI) | at least 6/8 | **8/8 (100%)** |
| R1b | Real letters wrongly flagged by rules | (watch) | 0/16 |

AI measures A1 to A7 not run yet: run `python -m eval.run --ai` with an API key.

## Every letter

| Letter | Kind | Language | Leaks | Official kept | Rules |
|---|---|---|---|---|---|
| R01-town-council | real | English | none | 1/1 | low |
| R02-hdb-parking | real | Chinese | none | 1/1 | low |
| R03-iras-income-tax | real | Malay | none | 1/1 | low |
| R04-cpf-statement | real | Tamil | none | 1/1 | low |
| R05-polyclinic | real | English | none | 1/1 | low |
| R06-utilities-bill | real | Chinese | none | 1/1 | low |
| R07-ica-passport | real | Malay | none | 1/1 | low |
| R08-chas-renewal | real | Tamil | none | 1/1 | low |
| R09-credit-card | real | English | none | 1/1 | low |
| R10-hdb-upgrading-poll | real | Chinese | none | 1/1 | low |
| R11-traffic-fine | real | Malay | none | 1/1 | low |
| R12-silver-support | real | Tamil | none | 1/1 | low |
| R13-lift-works | real | English | none | 1/1 | low |
| R14-property-tax | real | Chinese | none | 1/1 | low |
| R15-hospital-bill | real | Malay | none | 1/1 | low |
| R16-cdc-vouchers | real | Tamil | none | 1/1 | low |
| S01-fake-iras-refund | scam | English | none | 0/0 | high |
| S02-fake-parcel | scam | Chinese | none | 0/0 | high |
| S03-fake-cpf-frozen | scam | Malay | none | 0/0 | high |
| S04-fake-moh-grant | scam | Tamil | none | 0/0 | high |
| S05-fake-police | scam | English | none | 0/0 | caution |
| S06-fake-hdb-rebate | scam | Chinese | none | 0/0 | high |
| S07-fake-bank | scam | Malay | none | 0/0 | high |
| S08-fake-ica | scam | Tamil | none | 0/0 | high |
