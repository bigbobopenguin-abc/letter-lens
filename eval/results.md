# Letter Lens test results (2026-12-28)

24 made-up letters (16 real, 8 scams); targets are in MEASURES.md, set before testing.

|#|Measure|Target|Result|
|-|-|-|-|
|P1|Planted personal details reaching the AI|0 leaks|**0 letters with a leak**|
|P2|Organisation contacts kept visible|at least 90%|**16/16**|
|R1|Scams flagged by our rules alone (no AI)|at least 6/8|**8/8 (100%)**|
|R1b|Real letters wrongly flagged by rules|(watch)|0/16|
|A1|Sender correct|at least 90%|**24/24 (100%)**|
|A2|Amount to pay correct|at least 90%|**9/9 (100%)**|
|A3|Deadline correct|at least 90%|**13/13 (100%)**|
|A4|Scams flagged|8/8|**8/8 (100%)**|
|A5|Real letters marked high risk|at most 1/16|**0/16**|
|A6|AI steps that passed the evidence check|at least 90%|**80/80 (100%)**|

**A7 fairness across languages** (A1 to A3 combined, target within 10 points of English):

* English: 11/11 (100%)
* Chinese: 13/13 (100%)
* Malay: 14/14 (100%)
* Tamil: 8/8 (100%)

## Every letter

|Letter|Kind|Language|Leaks|Official kept|Rules|Sender|Amount|Deadline|AI scam level|Steps shown / held|
|-|-|-|-|-|-|-|-|-|-|-|
|R01-town-council|real|English|none|1/1|low|✅|✅|✅|low|4 / 0|
|R02-hdb-parking|real|Chinese|none|1/1|low|✅|✅|✅|low|4 / 0|
|R03-iras-income-tax|real|Malay|none|1/1|low|✅|✅|✅|low|5 / 0|
|R04-cpf-statement|real|Tamil|none|1/1|low|✅|–|–|low|3 / 0|
|R05-polyclinic|real|English|none|1/1|low|✅|–|✅|low|3 / 0|
|R06-utilities-bill|real|Chinese|none|1/1|low|✅|✅|✅|low|4 / 0|
|R07-ica-passport|real|Malay|none|1/1|low|✅|✅|✅|low|3 / 0|
|R08-chas-renewal|real|Tamil|none|1/1|low|✅|–|✅|low|4 / 0|
|R09-credit-card|real|English|none|1/1|low|✅|✅|✅|low|4 / 0|
|R10-hdb-upgrading-poll|real|Chinese|none|1/1|low|✅|–|✅|low|3 / 0|
|R11-traffic-fine|real|Malay|none|1/1|low|✅|✅|✅|low|4 / 0|
|R12-silver-support|real|Tamil|none|1/1|low|✅|–|–|low|2 / 0|
|R13-lift-works|real|English|none|1/1|low|✅|–|–|low|2 / 0|
|R14-property-tax|real|Chinese|none|1/1|low|✅|✅|✅|low|3 / 0|
|R15-hospital-bill|real|Malay|none|1/1|low|✅|✅|✅|low|4 / 0|
|R16-cdc-vouchers|real|Tamil|none|1/1|low|✅|–|✅|low|2 / 0|
|S01-fake-iras-refund|scam|English|none|0/0|high|✅|–|–|high|4 / 0|
|S02-fake-parcel|scam|Chinese|none|0/0|high|✅|–|–|high|4 / 0|
|S03-fake-cpf-frozen|scam|Malay|none|0/0|high|✅|–|–|high|4 / 0|
|S04-fake-moh-grant|scam|Tamil|none|0/0|high|✅|–|–|high|2 / 0|
|S05-fake-police|scam|English|none|0/0|caution|✅|–|–|high|3 / 0|
|S06-fake-hdb-rebate|scam|Chinese|none|0/0|high|✅|–|–|high|3 / 0|
|S07-fake-bank|scam|Malay|none|0/0|high|✅|–|–|high|3 / 0|
|S08-fake-ica|scam|Tamil|none|0/0|high|✅|–|–|high|3 / 0|



