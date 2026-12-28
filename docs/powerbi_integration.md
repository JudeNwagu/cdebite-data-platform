# CDEBite - Power BI Integration

## Overview

Microsoft Power BI Desktop extends the CDEBite data platform with visual management reporting using curated Snowflake business marts.

## Connection Configuration

| Component | Configuration |
| --- | --- |
| Reporting tool | Microsoft Power BI Desktop |
| Warehouse | CDEBITE_WH |
| Database | CDEBITE_DB |
| Schema | MARTS |
| Service user | CDEBITE_BI_SVC |
| Access role | CDEBITE_ANALYST_ROLE |
| Authentication | RSA key-pair |
| Connection mode | Import |

## Security

The dedicated BI service identity is managed through Terraform and uses a read-only analyst role.

A 2048-bit RSA key pair supports authentication. The encrypted private key and passphrase are maintained outside the Git repository.

The BI public key was rotated through Terraform with one resource updated in place and no resources created or destroyed.

Python connector authentication, public key fingerprint matching and Power BI data import were successfully demonstrated.

## Business Marts

| Table | Rows | Columns | Grain |
| --- | ---: | ---: | --- |
| MART_FINANCE_DAILY | 31 | 20 | Daily |
| MART_OPERATIONS_DAILY_CITY | 124 | 22 | Daily per restaurant city |
| MART_MARKETING_CAMPAIGN_PERFORMANCE | 5 | 27 | Campaign |

Power Query was used to inspect all 69 columns across the three business marts.

The report contains 23 DAX measures organised within a dedicated CDEBite Measures table. The marts remain independent to preserve their analytical grains.

## Executive and Financial Performance

![Executive and Finance](powerbi/executive_finance.png)

Key indicators:

- Total orders: 15,500.
- Delivery completion rate: 80.01%.
- Estimated platform revenue: EUR 228,025.26.
- Estimated base courier cost: EUR 291,888.00.
- Estimated revenue-cost gap: EUR -63,862.74.

The estimated revenue-cost gap does not represent net profit.

## Operational Performance

![Operations](powerbi/operations.png)

Key indicators:

- Cancellation rate: 7.08%.
- Average delivery time: 47.86 minutes.
- Deliveries exceeding 60 minutes: 15.55%.

Porto has the highest average delivery time and delayed delivery rate among the four cities.

The 60-minute threshold is an analytical benchmark, not a confirmed contractual SLA.

## Marketing and Campaign Performance

![Marketing](powerbi/marketing.png)

Key indicators:

- Promoted orders: 4,283.
- Delivered promoted orders: 3,403.
- Completion rate: 79.45%.
- Potential eligibility anomaly rate: 45.88%.

Potential eligibility anomalies require business validation. Restaurant city is a geographical proxy and does not establish confirmed promotion violations.

## Dashboard Design

The report uses a consistent corporate teal theme, KPI cards, comparative charts, trend analysis and report-specific slicers.

Reusable theme: [Power BI Theme](powerbi_theme.json).

## Verification

| Check | Status |
| --- | --- |
| RSA key-pair authentication | Passed |
| Analyst service identity | Passed |
| Power BI connection | Passed |
| Three business mart imports | Passed |
| Column schema inspection | Completed |
| Three report pages | Built |
| Core KPI reconciliation | Consistent with warehouse analysis |
| Exact marketing discount reconciliation | Passed - EUR 26,292.46 |
| Repeat refresh | Pending confirmation |
| Slicer interaction testing | Pending confirmation |

## Limitations

- Import mode maintains a local copy of warehouse data.
- Subsequent warehouse changes require a Power BI refresh.
- Power BI Service publication and scheduled refresh are not implemented.
- Financial estimates are not audited profitability figures.
- Campaign analysis does not establish causal marketing ROI.
- Public distribution of the PBIX file requires a data disclosure review.

## Conclusion

The integration extends the automated CDEBite data engineering platform to visual management reporting across financial, operational and marketing business functions.
