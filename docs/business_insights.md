
# CDEBite Business Insights and Management Recommendations

## 1. Overview

CDEBite is a food delivery platform serving Lisbon, Porto, Braga
and Coimbra in Portugal.

The data platform integrates PostgreSQL transactional data,
application events and driver GPS data from AWS S3, and
supplementary business data from Google Sheets.

This report demonstrates how the integrated data platform
supports financial, operational and marketing decisions.

- Reporting period: 1–31 October 2026
- Analysis execution date: 22 December 2026
- Reporting currency: EUR
- Reporting interface: Snowflake Snowsight
- Reporting schema: CDEBITE_DB.MARTS
- Reproduction queries: [business_analysis.sql](business_analysis.sql)

The findings are based on the deployed business marts and
successfully executed Snowflake analytical queries.

## 2. Executive Summary

| Key performance indicator | Result |
| --- | ---: |
| Total orders | 15,500 |
| Completed deliveries | 12,402 |
| Order completion rate | 80.01% |
| Cancelled orders | 1,098 |
| Cancellation rate | 7.08% |
| Incomplete orders | 2,000 |
| Incomplete order rate | 12.90% |
| Successful customer payments | EUR 1,104,276.18 |
| Delivered order value | EUR 947,295.75 |
| Estimated gross platform revenue | EUR 228,025.26 |
| Estimated base courier costs | EUR 291,888.00 |
| Estimated revenue less base courier costs | EUR -63,862.74 |
| Orders using promotions | 4,283 |
| Potential promotional eligibility anomalies | 1,965 |

Three principal business findings emerge:

1. Estimated platform revenue does not cover estimated base
   courier labour costs.
2. Lisbon demonstrates the strongest overall operational
   performance, while Porto has the highest delayed delivery rate.
3. Geographically targeted promotional campaigns exhibit
   substantial potential eligibility anomalies.

## 3. Financial Performance

Source: MART_FINANCE_DAILY

### 3.1 Financial indicators

| Metric | Result |
| --- | ---: |
| Successful customer payments | EUR 1,104,276.18 |
| Approved refunds | EUR 13,592.46 |
| Pending refunds | EUR 13,540.63 |
| Payments less approved refunds | EUR 1,090,683.72 |
| Delivered order value | EUR 947,295.75 |
| Estimated gross restaurant commission | EUR 184,758.18 |
| Delivered delivery fees | EUR 43,267.08 |
| Estimated gross platform revenue | EUR 228,025.26 |
| Courier shift hours | 20,868 |
| Estimated base courier costs | EUR 291,888.00 |
| Estimated revenue less base courier costs | EUR -63,862.74 |
| Estimated revenue per completed delivery | EUR 18.39 |
| Estimated base courier cost per delivery | EUR 23.54 |
| Estimated courier cost coverage | 78.12% |

### 3.2 Interpretation

Estimated gross platform revenue consists of estimated
restaurant commissions and delivered delivery fees.

The estimated base courier cost exceeds estimated platform
revenue by EUR 63,862.74.

For every EUR 1 of estimated base courier costs, the platform
generates approximately EUR 0.78 in estimated gross revenue.

The estimated shortfall is approximately EUR 5.15 per completed
delivery.

Successful customer payments represent transaction value
and must not be interpreted as platform revenue.

### 3.3 Recommendations

- Review courier staffing and scheduling against order demand.
- Investigate opportunities to improve courier utilisation.
- Evaluate restaurant commission arrangements and delivery fees.
- Review pending refunds and their potential financial exposure.
- Monitor revenue and estimated courier cost per delivery.

### 3.4 Financial limitations

The estimated revenue less base courier costs is not net profit
or an audited accounting loss.

The model does not include every operating expense, revenue
stream, incentive payment, tax or accounting adjustment.

Courier costs are estimated from recorded shift durations and
base hourly rates rather than verified payroll transactions.

Financial activity is grouped using order and shift dates.
The finance mart is not a cash-flow statement.

## 4. Operational Performance

Source: MART_OPERATIONS_DAILY_CITY

### 4.1 City performance

| Restaurant city | Orders | Delivered | Cancelled | Incomplete |
| --- | ---: | ---: | ---: | ---: |
| Lisbon | 4,609 | 3,715 | 309 | 585 |
| Porto | 4,338 | 3,451 | 309 | 578 |
| Braga | 4,073 | 3,250 | 309 | 514 |
| Coimbra | 2,480 | 1,986 | 171 | 323 |
| Total | 15,500 | 12,402 | 1,098 | 2,000 |

| City | Completion rate | Cancellation rate | Incomplete rate | Average delivery minutes | Over 60 minutes |
| --- | ---: | ---: | ---: | ---: | ---: |
| Lisbon | 80.60% | 6.70% | 12.69% | 46.66 | 12.89% |
| Porto | 79.55% | 7.12% | 13.32% | 48.76 | 17.76% |
| Braga | 79.79% | 7.59% | 12.62% | 48.06 | 15.94% |
| Coimbra | 80.08% | 6.90% | 13.02% | 48.22 | 16.01% |

### 4.2 Delivery delays

| City | Deliveries exceeding 60 minutes |
| --- | ---: |
| Lisbon | 479 |
| Porto | 613 |
| Braga | 518 |
| Coimbra | 318 |
| Total | 1,928 |

Approximately 15.55% of completed deliveries exceeded
60 minutes.

### 4.3 Interpretation

Lisbon has the highest order volume, highest completion rate,
shortest average delivery duration and lowest delayed
delivery rate.

Porto has the longest average delivery duration, highest
delayed delivery rate and highest incomplete order rate.

Braga has the highest cancellation rate.

The 2,000 incomplete orders require investigation to determine
whether they represent unresolved transactions or orders
that had not reached a final status when captured.

### 4.4 Recommendations

- Prioritise Porto for delivery efficiency investigation.
- Analyse restaurant preparation, courier assignment and
  delivery-stage delays.
- Investigate cancellation drivers in Braga.
- Use Lisbon as an internal operational benchmark.
- Establish monitoring for incomplete orders and ageing.
- Evaluate courier scheduling against city-level demand.

### 4.5 Operational limitations

Restaurant city is used as a geographical proxy and does not
necessarily represent the customer's delivery destination.

The 60-minute threshold is a proposed analytical benchmark,
not a confirmed company service-level agreement.

City-level rates are calculated from aggregate counts.
Average delivery duration is weighted using measured delivery
counts rather than averaging daily averages.

Incomplete order statuses do not establish the cause of
non-completion.

## 5. Marketing Performance

Source: MART_MARKETING_CAMPAIGN_PERFORMANCE

### 5.1 Campaign utilisation

| Promo code | Target city | Promoted orders | Delivered orders | Completion rate | Total order discounts (EUR) |
| --- | --- | ---: | ---: | ---: | ---: |
| VIP25 | ALL | 895 | 710 | 79.33% | 5,502.93 |
| WEEKEND5 | Lisbon | 878 | 695 | 79.16% | 5,351.02 |
| SAVE20 | Lisbon | 855 | 677 | 79.18% | 5,245.81 |
| LUNCH10 | Coimbra | 849 | 671 | 79.03% | 5,235.48 |
| WELCOME15 | ALL | 806 | 650 | 80.65% | 4,957.22 |
| Total | | 4,283 | 3,403 | | 26,282.46 |

Promoted orders represent approximately 27.63% of all orders.

VIP25 has the highest promotional order volume.

WELCOME15 has the highest completion rate among the five
campaigns.

### 5.2 Potential eligibility anomalies

| Promo code | Below minimum subtotal | Restaurant city mismatch | Distinct flagged orders | Potential anomaly rate |
| --- | ---: | ---: | ---: | ---: |
| VIP25 | 22 | 0 | 22 | 2.46% |
| WEEKEND5 | 30 | 594 | 601 | 68.45% |
| SAVE20 | 26 | 581 | 591 | 69.12% |
| LUNCH10 | 23 | 726 | 727 | 85.63% |
| WELCOME15 | 24 | 0 | 24 | 2.98% |
| Total | 125 | 1,901 | 1,965 | 45.88% |

No promoted orders were identified outside their campaign
effective dates.

Anomaly categories overlap. Distinct flagged orders must not
be calculated by simply adding the individual anomaly counts.

### 5.3 Interpretation

The geographically targeted campaigns exhibit substantially
higher potential eligibility anomaly rates than the campaigns
targeting all cities.

LUNCH10 has the highest potential anomaly rate at 85.63%.

Restaurant city mismatches account for most potential
eligibility issues.

### 5.4 Recommendations

- Confirm the intended geographical eligibility rules.
- Determine whether eligibility depends on restaurant,
  customer or delivery destination.
- Investigate LUNCH10, SAVE20 and WEEKEND5.
- Review minimum order subtotal validation.
- Implement monitoring for confirmed promotional violations.
- Evaluate campaign effectiveness using additional cost,
  conversion and attribution data.

### 5.5 Marketing limitations

Potential eligibility anomalies are not confirmed violations,
fraud or financial losses.

Restaurant city is a proxy for geographical eligibility.

Campaign utilisation and completion rates do not establish
causal marketing effectiveness or return on investment.

Total order discounts include discounts associated with
promoted orders regardless of their final order status.

## 6. Prioritised Management Action Plan

| Priority | Recommended action | Suggested owner | Monitoring KPI |
| --- | --- | --- | --- |
| High | Review courier staffing and unit economics | Finance and Operations | Revenue-to-courier-cost coverage |
| High | Investigate Porto delivery delays | Operations | Deliveries exceeding 60 minutes |
| High | Validate promotional eligibility controls | Marketing and Engineering | Confirmed eligibility violation rate |
| Medium | Investigate incomplete orders | Operations and Support | Unresolved order rate |
| Medium | Review pending refunds | Finance and Support | Pending refund value |
| Medium | Investigate Braga cancellations | Operations | Cancellation rate |

The priorities and suggested owners are analytical
recommendations rather than established company policies.

## 7. Business Value of the Data Platform

The integrated data platform enables analysis that would
otherwise require combining independent operational systems
and supplementary business records.

| Integrated datasets | Business value |
| --- | --- |
| Orders and payments | Transaction and completion performance |
| Orders and commission contracts | Estimated restaurant commission revenue |
| Orders and courier shifts | Estimated labour costs and unit economics |
| Orders and refunds | Refund exposure and transaction adjustments |
| Orders and marketing campaigns | Promotional performance and eligibility monitoring |
| Application events and GPS pings | Foundation for behavioural and logistics analytics |

The reporting layer provides reusable, tested datasets for
management analysis and future business intelligence tools.

## 8. Reproducibility and Reporting Scope

The analytical queries are maintained in
[business_analysis.sql](business_analysis.sql).

The queries use the dedicated analyst role and the three
deployed business marts:

- MART_FINANCE_DAILY
- MART_OPERATIONS_DAILY_CITY
- MART_MARKETING_CAMPAIGN_PERFORMANCE

The results documented here represent the October 2026
dataset available on 22 December 2026.

The queries operate on the current contents of the business
marts. Results may change when additional data is ingested
or existing source records are updated.

Power BI integration was deferred. The reported findings
were obtained directly from Snowflake SQL.

## 9. Conclusion

The CDEBite data platform transforms fragmented source data
into structured and tested analytical datasets.

The October 2026 analysis identifies opportunities to
investigate courier cost efficiency, improve operational
performance and strengthen promotional eligibility controls.

These findings provide a foundation for management decisions
while acknowledging the limitations of the available data
and analytical assumptions.
