# Extraction: 01_company_and_channel_overview.pdf

Overview of Pfizer India's General Medicines domestic trade channel, portfolio, supply chain architecture, data dictionary, project charter, and CFO requirements for Project Sankalp.

## Rules

| Statement | Owner | Page | Quote |
|---|---|---|---|
| Hospital/institutional sales, tenders, vaccines, and export products are strictly excluded from Project Sankalp scope. | Anita Desai, Head, Commercial Excellence | p.1 | "Hospital/institutional, tenders, vaccines and exports excluded." |
| Data analysis files use internal SKU codes (PFL1001 to PFL1603) and generic descriptions without brand names. | Anita Desai, Head, Commercial Excellence | p.1 | "Generic descriptions and internal SKU codes (PFL1001 to PFL1603) only." |
| CFAs operate under service agreement SC-AGR-CF-003, and stock remains Pfizer property until invoiced. | Kavita Rao, Head SC | p.2 | "CFA operates on a service model per SC-AGR-CF-003. Stock remains on Pfizer books till invoicing." |
| Trade returns are governed by CO-POL-014 Section 5 and settled via Credit Notes against original supply invoices. | Neha Bansal, Controller | p.2 | "Returns governed by CO-POL-014 Section 5. Settlement by CN against the original supply." |
| Scheduled drug formulations follow annual WPI-linked ceiling revisions every 1st of April per DPCO 2013 paragraph 16. | Neha Bansal, Controller | p.2 | "Scheduled formulations follow the annual WPI-linked ceiling revision on 1 April (DPCO 2013, para 16)." |
| All valuation for Project Sankalp must use PTS and MRP values from sku_master.csv without substitution. | Anita Desai, Head, Commercial Excellence | p.3 | "All valuation for Project Sankalp uses these PTS and MRP values. Do not substitute published ceiling prices or third-party price lists, even where they differ." |
| In primary_sales.csv, line items split across multiple batches repeat ordered_qty on the first row only. | Anita Desai, Head, Commercial Excellence | p.3 | "A sales-order line split across batches repeats, with ordered_qty on the first row only." |
| A blank batch entry with zero quantity in cnf_stock_snapshot.csv indicates a stock-out condition for that SKU at the CFA. | Anita Desai, Head, Commercial Excellence | p.3 | "Blank batch with zero quantity: SKU out of stock at the CFA." |
| Project Sankalp team operates on read-only data extracts with no write-back privileges to ERP. | Anita Desai, Head, Commercial Excellence | p.4 | "Read-only on extracts; no ERP write-back." |
| Operational authority for CN, write-offs, IDT, and scheme approvals remains with existing functional owners. | Anita Desai, Head, Commercial Excellence | p.4 | "CN, write-offs, IDT/return-to-CDC, and scheme approvals stay with current owners; the pilot recommends or drafts." |
| Every figure presented by Project Sankalp must be traceable to underlying source records. | Anita Desai, Head, Commercial Excellence | p.4 | "Every figure shown must trace to source records." |
| Project Sankalp analysis must strictly omit any patient or healthcare practitioner (HCP) data. | Anita Desai, Head, Commercial Excellence | p.4 | "No patient data, no HCP data." |

## Beliefs

| Statement | Owner | Page | Quote |
|---|---|---|---|
| Rohan Mehta (CFO) believes that simultaneous stock shortages in the North and product destruction elsewhere indicate forecasting error. | Rohan Mehta, CFO | p.5 | "If we are short and long at the same time, our forecast is wrong." |
| Rohan Mehta mandates an operational AI forecasting tool in place before the Q4 scheme cycle begins in January. | Rohan Mehta, CFO | p.5 | "I want an AI forecasting tool in place before the Q4 scheme cycle starts in January." |

## Facts

| Statement | Owner | Page | Quote |
|---|---|---|---|
| Project Sankalp was mandated by the CFO office due to deteriorating NE/expiry returns and fill rates to stockists over the last eight quarters. | Anita Desai, Head, Commercial Excellence | p.1 | "CFO office has mandated Project Sankalp on two KPIs that have deteriorated over the last eight quarters: NE/expiry returns from trade and fill rate to stockists." |
| Pfizer operates 3 manufacturing plants in India: Goa, Visakhapatnam, and an Ahmedabad JV with Zydus. | Anita Desai, Head, Commercial Excellence | p.1 | "Pfizer manufacturing plants in India 3 (Goa, Visakhapatnam, Ahmedabad JV with Zydus)" |
| Pfizer utilizes 18 contract manufacturing (loan-licence) partner sites in India. | Anita Desai, Head, Commercial Excellence | p.1 | "Contract manufacturing (loan-licence) partner sites 18" |
| Pfizer's domestic portfolio consists of approximately 50 products and 300 SKUs. | Anita Desai, Head, Commercial Excellence | p.1 | "Products / SKUs ~50 / ~300" |
| Pfizer executes approximately 40,000 distribution transactions monthly across 500,000 points of sale. | Anita Desai, Head, Commercial Excellence | p.1 | "Distribution ~40,000 distribution transactions a month; 500,000 points of sale" |
| In December 2025, four brands were transitioned to Cipla for marketing and distribution under an initial five-year agreement. | Anita Desai, Head, Commercial Excellence | p.1 | "Portfolio change Dec 2025: four brands moved to Cipla for marketing and distribution, initial five-year term" |
| The General Medicines Primary Care scope includes 36 SKUs across seven therapy areas sold via retail Rx. | Anita Desai, Head, Commercial Excellence | p.1 | "36 SKUs, seven therapy areas, Rx through retail." |
| Anti-infectives TA includes 8 SKUs with 18 to 36 months shelf life and monsoon seasonality from July to September. | Anita Desai, Head, Commercial Excellence | p.1 | "Anti-infectives 8 18 to 36 m Monsoon, Jul to Sep" |
| Respiratory TA includes 4 SKUs with 18 to 24 months shelf life and winter seasonality from November to February. | Anita Desai, Head, Commercial Excellence | p.1 | "Respiratory 4 18 to 24 m Winter, Nov to Feb" |
| Secondary sales visibility for General Medicines is nil due to no SSS and discontinuation of the 2023 DMS pilot. | Anita Desai, Head, Commercial Excellence | p.2 | "Secondary visibility for GM is nil. No SSS; DMS pilot (2023) discontinued." |
| Rohan Mehta (CFO) is executive sponsor responsible for returns provisions and write-off approvals. | Rohan Mehta, CFO | p.2 | "Rohan Mehta, CFO Sponsor; returns provision; write-off approvals" |
| Neha Bansal (Controller) owns credit notes, claims accounting, and trade scheme accruals. | Neha Bansal, Controller | p.2 | "Neha Bansal, Controller CN, claims accounting, scheme accruals" |
| Arjun Sethi (NSM) owns primary sales targets, trade schemes, and stockist relationship management. | Arjun Sethi, NSM | p.2 | "Sales, Primary Care Arjun Sethi, NSM Primary targets, trade schemes, stockist relations" |
| Kavita Rao (Head SC) oversees supply planning, CDC, CFA replenishment, and CFA vendor contracts. | Kavita Rao, Head SC | p.2 | "Supply Chain Kavita Rao, Head SC Planning, CDC, CFA replenishment, CFA contracts" |
| Vaishali Kapoor (Lead Demand Planning) owns national forecasts and stock allocation plans. | Vaishali Kapoor, Lead Demand Planning | p.2 | "Demand Planning Vaishali Kapoor, Lead National forecast, allocation plan" |
| CFA Warehouse Management Systems are independently owned by CFAs without direct access for Pfizer. | Kavita Rao, Head SC | p.3 | "CFA WMS Bins, pick, putaway CFA-owned; no Pfizer access" |
| Trade claims register tracks NE/expiry, BED, and short-supply claims in Excel monthly before SAP FI posting. | Neha Bansal, Controller | p.3 | "Claims register NE/expiry, BED, short-supply claims Excel, consolidated monthly; CN posted in SAP FI and reported to IRP" |
| Batch master data covers batches manufactured from October 2023 onwards, with all expiry dates set to month-end. | Anita Desai, Head, Commercial Excellence | p.3 | "Expiry is month-end. Covers batches manufactured from Oct 2023." |
| The appointed_on field was not migrated for stockists active prior to April 2024. | Anita Desai, Head, Commercial Excellence | p.3 | "appointed_on is not migrated for stockists active before Apr 2024." |
| General Medicines expiry returns grew from under 1% of primary sales two years ago to about 3% in the recent half. | Rohan Mehta, CFO | p.5 | "Expiry returns in GM were under 1% of primary two years ago and are about 3% this half." |

## Questions

| Statement | Owner | Page | Quote |
|---|---|---|---|
| Why was the 2023 DMS pilot discontinued if secondary sales visibility for General Medicines is entirely absent? | Project Sankalp Team | p.2 | "Secondary visibility for GM is nil. No SSS; DMS pilot (2023) discontinued." |
| Why was the appointed_on date omitted during ERP data migration for stockists appointed before April 2024? | Project Sankalp Team | p.3 | "appointed_on is not migrated for stockists active before Apr 2024." |
| Are regional allocation policies or inter-depot transfer restrictions contributing to simultaneous North shortages and regional destructions alongside forecasting error? | Project Sankalp Team | p.5 | "In the same period fill rate fell, and the North is short on SKUs we are destroying elsewhere." |

## Terms

| Statement | Owner | Page | Quote |
|---|---|---|---|
| CDC stands for Central Distribution Centre located at Bhiwandi. | Kavita Rao, Head SC | p.2 | "CDC Bhiwandi --monthly allocation, STN--> CFA (6)" |
| AWACS provides IPM-level secondary market data, but not broken down by individual stockist. | Anita Desai, Head, Commercial Excellence | p.2 | "AWACS gives IPM-level secondary only, not by stockist." |
| PTS stands for Price to Stockist and MRP stands for Maximum Retail Price. | Anita Desai, Head, Commercial Excellence | p.3 | "All valuation for Project Sankalp uses these PTS and MRP values." |
