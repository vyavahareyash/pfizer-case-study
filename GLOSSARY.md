# Pharmaceutical Trade & Supply Chain Domain Glossary

Essential domain terminology, commercial calculations, regulatory codes, and supply chain concepts for the Pfizer domestic channel pilot. Designed for AI engineers and developers building deterministic validation rules and agent workflows.

---

## Domain Bounded Contexts

- **Claims & Returns Validation Context (Core Pilot Context)**: Ingestion of stockist return claims, deterministic reconciliation against primary sales and batch master, policy rule enforcement (windows, RSL, quantity caps), and automated decision generation (`APPROVE`, `REJECT`, `NEEDS_PERSON`).
- **Commercial Finance Context**: Owns the gross-to-net (GTN) pricing waterfall, margin ladder (PTS, PTR, MRP), commercial trade terms, cash discounts, quarter-end scheme caps (3%), and SAP financial credit note postings.
- **CFA Logistics & Warehousing Context**: Manages regional depot operations, CDC stock transfers (STO/STN), inward goods receipt (GRN), FEFO picking, 60% dispatch RSL enforcement, transit discrepancy claims, and quarantine handling.
- **Statutory & Regulatory Governance Context**: Enforces NPPA/DPCO ceiling prices, Form 20B/21B wholesale licence validity, Schedule H1 antibiotic records, and SPCB-witnessed physical batch incinerations.

---

## 1. Commercial Pricing & Trade Margins

**PTS (Price to Stockist)**:
The base taxable price at which the pharmaceutical manufacturer invoices stockists via the CFA. It serves as the valuation baseline for all tax invoices, credit notes, and trade schemes in this project.
_Avoid_: Distributor price, wholesale price, invoice rate

**PTR (Price to Retailer)**:
The benchmark price at which a stockist sells goods to a retail chemist, yielding a standard 20% chemist margin calculated back from MRP excluding GST.
_Avoid_: Chemist price, trade price

**MRP (Maximum Retail Price)**:
The statutory maximum price printed on medicine packs payable by the consumer, inclusive of all taxes.
_Avoid_: Retail price, list price, sticker price

**Margin Ladder**:
The standard statutory pricing chain in Indian pharma: MRP net of GST = MRP / (1 + GST), PTR = MRP net of GST / 1.20, and PTS = PTR / 1.10.
_Avoid_: Discount formula, markup tier

**FOC (Free of Cost)**:
Bonus product packs supplied to a stockist without charge under approved trade schemes (e.g., 10 + 1 free). Billed at zero taxable value on tax invoices, but accounted as trade expenditure at PTS.
_Avoid_: Freebies, bonus stock, samples

**CD (Cash Discount)**:
A 1% reduction on taxable invoice value granted to stockists who settle dues within 7 days, settled via a financial credit note.
_Avoid_: Early bird discount, prompt payment bonus

**CN (Credit Note)**:
A formal, tax-registered financial document issued by the company to credit a stockist's ledger for returns, price adjustments, or trade scheme bonuses.
_Avoid_: Refund, credit memo, voucher

**GTN (Gross-to-Net)**:
The financial spread between gross invoicing and net recognized revenue after subtracting trade discounts, scheme FOC, expiry returns, and damages.
_Avoid_: Revenue leakage, net deduction

**PDC (Post-Dated Cheque)**:
A negotiable financial instrument bearing a future maturity date formerly common in trade credit. Strictly prohibited under company trade policy.
_Avoid_: Deferred cheque, forward cheque

**DSO (Days Sales Outstanding)**:
The average number of days required for the company to collect trade receivables from stockists after invoice issuance.
_Avoid_: Collection days, debtor velocity

---

## 2. Supply Chain, Logistics & Warehousing

**CFA (Carrying and Forwarding Agent)**:
A third-party logistics and warehousing provider operating under a service contract to store inventory, pick, pack, and invoice local stockists on the manufacturer's behalf.
_Avoid_: Depot, C&F agent, warehouse vendor, 3PL

**CDC (Central Distribution Centre)**:
The central distribution hub in Bhiwandi that aggregates batch releases from manufacturing plants and manages monthly replenishment shipments to regional CFAs.
_Avoid_: Central godown, mother warehouse

**Stockist**:
A licensed wholesale distributor who purchases commercial quantities of pharmaceuticals from CFAs and redistributes them to retail chemists, dispensaries, and hospitals.
_Avoid_: Wholesaler, dealer, distributor

**Chemist / POS (Point of Sale)**:
A licensed retail pharmacy or druggist that dispenses prescription and OTC drugs directly to patients.
_Avoid_: Pharmacy, medical store, retail outlet

**Primary Sales**:
Commercial sales transactions between the manufacturer (via CFA) and authorized stockists, visible in company ERP data (`primary_sales.csv`).
_Avoid_: Direct sales, factory sales

**Secondary Sales**:
Resale transactions from stockists to retail chemists and hospitals, entirely invisible to the manufacturer in this portfolio due to the absence of a live distributor management system.
_Avoid_: Indirect sales, retail off-take

**FEFO (First-Expiry, First-Out)**:
A mandatory warehouse picking rule dictating that batches with the earliest expiry dates must be picked and dispatched first, regardless of arrival date.
_Avoid_: FIFO, sequence picking

**RSL (Residual Shelf Life)**:
The percentage or duration of total product shelf life remaining when a batch is invoiced to a customer. Policy requires at least 60% RSL at stockist dispatch, and CFAs cannot ship stock with under 60 days remaining.
_Avoid_: Remaining expiry, shelf margin

**GRN (Goods Receipt Note)**:
An official warehouse entry record confirming carton count, physical condition, and batch verification upon receiving stock from CDC or contract sites.
_Avoid_: Inward receipt, dock slip

**STO / STN (Stock Transfer Order / Stock Transfer Note)**:
An internal ERP order and transport challan authorizing inter-facility stock movement between the central distribution center and regional CFAs.
_Avoid_: Transfer manifest, stock move

**IDT (Inter-Depot Transfer)**:
The direct transfer of stock between two regional CFAs without routing back through the central distribution center. Prohibited under standard operating procedures without formal Head of Supply Chain sign-off.
_Avoid_: Lateral transfer, peer transfer

**PGI (Post Goods Issue)**:
An SAP ERP milestone confirming that goods have physically cleared the dispatch dock, relieving inventory and generating billing documents.
_Avoid_: Dispatch post, shipping confirmation

**POD (Proof of Delivery)**:
Signed and stamped documentation from the receiving stockist confirming physical delivery by the transport carrier.
_Avoid_: Delivery receipt, acknowledgement slip

**LR (Lorry Receipt)**:
A legal consignment note issued by a freight carrier confirming custody and transit details for goods moved by road.
_Avoid_: Consignment note, transport receipt, waybill

**SLOB (Slow Moving and Obsolete)**:
Inventory held in warehouses at high risk of expiry or obsolescence due to low velocity relative to remaining shelf life.
_Avoid_: Dead stock, dormant inventory

**OTIF (On-Time In-Full)**:
A supply chain service delivery metric measuring the proportion of orders delivered on schedule and with 100% item fulfillment.
_Avoid_: Fulfillment rate, DIFOT

**Fill Rate**:
The percentage of ordered SKU quantities actually invoiced and dispatched by the CFA against incoming stockist purchase orders.
_Avoid_: Order completeness, service level

**LL (Loan-Licence)**:
A statutory contract manufacturing arrangement under Form 28A where third-party partner facilities formulate and package medicines using the manufacturer's approved master formula.
_Avoid_: Third-party manufacturing, contract site, toll manufacturing

**CoA (Certificate of Analysis)**:
An authenticated technical compliance release issued by Quality Assurance certifying that a manufactured formulation batch meets all chemical, physical, and pharmacopoeial specifications before shipment to the CDC.
_Avoid_: Test certificate, release note, lab report

**WMS (Warehouse Management System)**:
Local facility execution software deployed at CFA depots to govern physical bin allocation, putaway, and pick-and-pack workflows, functioning independently of the central ERP.
_Avoid_: Depot software, inventory system, bin tracker

---

## 3. Claims, Returns & Destructions

### Claim Lifecycle States

**SUBMITTED**:
The initial claim state where an unstructured email or tabular debit note from a stockist enters the system awaiting ingestion and parsing.
_Avoid_: Received, logged, new claim

**VALIDATING**:
The intermediate evaluation state where deterministic rules in `agent/rules.py` verify batch authenticity, sales invoice history, return eligibility windows, and quantity thresholds.
_Avoid_: Processing, checking, auditing

**APPROVED**:
The terminal positive decision state reached when a claim satisfies all policy rules and batch/quantity checks, clearing it for automated credit note issuance.
_Avoid_: Accepted, cleared, passed

**REJECTED**:
The terminal negative decision state reached when a claim violates non-negotiable policy constraints (e.g. >90 days post-expiry, quantity exceeds primary invoice, unapproved saleable return).
_Avoid_: Denied, declined, cancelled

**ESCALATED (Needs a Person)**:
The exception state where a claim cannot be verified deterministically due to missing primary sales records, ambiguous batch numbers, or disputed discrepancies, requiring human investigator intervention per Rule 2.
_Avoid_: Pending review, manual hold, flagged

**CREDIT_NOTE_ISSUED**:
The final financial closure state where a formal, tax-registered credit note has been generated and posted to the stockist's ledger in SAP FI.
_Avoid_: Paid, refunded, settled

### Return Types & Claim Concepts

**NE (Near Expiry) Returns**:
Unsold commercial stock returned by a stockist within 90 days prior to the batch expiry date.
_Avoid_: Impending expiry, short-dated return

**Expired Returns**:
Stock returned by a stockist within the mandatory 90-day window following the printed batch expiry date. Claims submitted over 90 days post-expiry are permanently ineligible.
_Avoid_: Outdated stock, past-expiry return

**BED (Breakage, Expiry, Damage)**:
A collective industry category denoting non-saleable returns originating from transit damage, product expiry, or physical breakage.
_Avoid_: Damage goods, bad stock

**SR (Saleable Returns)**:
Sound, undamaged commercial goods returned by stockists due to over-ordering or slow rotation. Strictly barred under trade policy.
_Avoid_: Commercial return, stock reversal

**Short Supply**:
A discrepancy claim submitted within 7 days of invoice where physical packs delivered were fewer than invoiced packs.
_Avoid_: Under-delivery, missing cartons

**Breakage in Transit**:
A claim for transit-damaged goods documented within 7 days of delivery, supported by an endorsed carrier LR copy.
_Avoid_: Shipping damage, transport break

**Quarantine Area**:
A physically isolated, locked warehouse bay dedicated to storing rejected, damaged, or expired stock awaiting regulatory audit and incineration.
_Avoid_: Holding pen, reject corner

**SPCB Incineration**:
Statutory physical destruction of expired pharmaceuticals conducted through State Pollution Control Board-approved disposal vendors under formal joint witness.
_Avoid_: Scrapping, dumping, warehouse disposal

---

## 4. Sales Schemes & Field Operations

**QS (Quarter-End Scheme)**:
A volume-based promotional offer rolled out during the final 7–10 days of a fiscal quarter providing free goods (e.g., 10 + 1 or 10 + 2 free) on qualifying minimum orders.
_Avoid_: Closing push, quarterly discount

**MOQ (Minimum Order Quantity)**:
The purchase threshold required to unlock scheme benefits, policy-mandated at 1.5 times the stockist's 3-month trailing average purchase.
_Avoid_: Qualifying order, minimum slab

**POB (Personal Order Booking)**:
Retail orders gathered in person by medical representatives from retail chemists and channeled to stockists for fulfillment.
_Avoid_: Field order, booking slip

**Rx (Prescription Support)**:
Doctor prescription demand driving retail sales for medical products, as monitored through field detailing visits.
_Avoid_: Script count, doctor demand

**Channel Stuffing (Trade Loading)**:
The practice of pushing surplus product inventory into distributor warehouses at quarter-end via aggressive schemes to hit revenue targets, commonly leading to elevated future expiry returns.
_Avoid_: Pipeline stuffing, trade dumping, inventory dumping

**GM (General Medicines)**:
The primary care pharmaceutical portfolio distributed through the domestic trade channel (Rx via retail chemists), comprising 36 SKUs across seven therapy areas in this project. Excludes institutional/hospital tenders, vaccines, and exports.
_Avoid_: Primary care division, general division, mass market portfolio

**TA (Therapy Area)**:
A clinical disease category or medical specialization grouping pharmaceutical formulations (e.g., Anti-infectives, Cardio-metabolic, Gastro, Respiratory).
_Avoid_: Drug category, product vertical, therapeutic segment

**DMS (Distributor Management System)**:
A software application deployed at stockist premises to track inventory holdings, purchase orders, and secondary sales to retailers (pilot discontinued in 2023 for the GM portfolio).
_Avoid_: Distributor software, billing system, stockist ERP

**SSS (Secondary Sales Statement / System)**:
Periodic automated transaction feeds or reports capturing stockist-to-chemist retail sales, providing true consumption demand visibility.
_Avoid_: Secondary report, chemist sales feed, off-take statement

**NSM (National Sales Manager)**:
The commercial executive heading the primary care field sales organization, accountable for primary sales quotas, field medical representative targets, and promotional trade scheme rollouts.
_Avoid_: Sales head, commercial director

**RDM (Regional Distribution Manager)**:
The regional supply chain manager supervising CFA depot compliance, carrier transit performance, and stockist service delivery across an assigned territorial zone.
_Avoid_: Area logistics manager, depot coordinator

**QBR (Quarterly Business Review)**:
A periodic cross-functional executive governance review assessing commercial revenues, fill rates, returns provisions, SLOB inventory, and write-offs.
_Avoid_: Business review, quarterly audit, MIS review

---

## 5. Regulatory, Compliance & Trade Institutions

**DPCO (Drugs Price Control Order)**:
The statutory order issued by the Indian Government under the Essential Commodities Act regulating price ceilings and trade margins for medicines.
_Avoid_: Price control act, medicine pricing law

**NPPA (National Pharmaceutical Pricing Authority)**:
The regulatory authority under the Ministry of Chemicals and Fertilizers that fixes and monitors ceiling prices for scheduled drugs under DPCO.
_Avoid_: Price control board, pricing ministry

**NLEM (National List of Essential Medicines)**:
The government-notified registry of critical therapeutic drugs subject to price caps under DPCO Schedule I.
_Avoid_: Essential drug list, scheduled formulary

**WPI Linked Revision**:
The statutory mechanism under DPCO 2013 (para 16) permitting pharmaceutical manufacturers to adjust ceiling prices on April 1 based on the annual Wholesale Price Index change.
_Avoid_: Inflation adjustment, annual price hike

**Form 20B & 21B**:
Statutory wholesale drug licences granted under the Drugs and Cosmetics Rules, 1945. Form 20B covers general non-biological formulations; Form 21B covers Schedule C/C1 biologicals. An expired licence triggers an automated billing freeze in SAP.
_Avoid_: Drug permit, wholesale certificate

**Schedule H1**:
A mandatory regulatory classification under the Drugs and Cosmetics Rules for potent prescription drugs (such as 3rd/4th generation cephalosporins and anti-TB drugs) requiring chemists to log patient and prescriber details for 3 years.
_Avoid_: Restricted list, narcotic register

**CDSCO (Central Drugs Standard Control Organisation)**:
India's national apex regulatory authority responsible for pharmaceuticals, clinical trials, and medical devices.
_Avoid_: Indian FDA, central drug board

**GDP (Good Distribution Practices)**:
Formal operational standards specifying controlled ambient storage (below 25°C or 30°C), calibrated data logging, and vehicle qualification across pharmaceutical distribution.
_Avoid_: Warehouse standards, storage rules

**UCPMP (Uniform Code for Pharmaceutical Marketing Practices, 2024)**:
Statutory compliance rules prohibiting drug companies from providing gifts, travel, cash, or hospitality to healthcare professionals.
_Avoid_: Marketing guidelines, ethics charter

**HCP (Healthcare Professional)**:
A licensed physician or medical practitioner authorized to prescribe prescription drugs (Rx), engagement with whom is strictly regulated under UCPMP standards.
_Avoid_: Doctor, physician, clinician

**GSTIN (Goods and Services Tax Identification Number)**:
A 15-character state-level tax identifier required on all commercial invoices and tax returns in India.
_Avoid_: Tax ID, VAT number

**IRN (Invoice Reference Number)**:
A 64-character hash issued by the Government's Invoice Registration Portal (IRP) validating electronic tax invoices and credit notes under Indian GST law.
_Avoid_: e-Invoice number, invoice hash

**e-Way Bill**:
A digital transport permit generated on the national GST portal required for commercial consignments valued over ₹50,000 moving across state or district borders.
_Avoid_: Transit permit, road challan

**AIOCD (All India Organisation of Chemists and Druggists)**:
The apex national trade association representing over 800,000 retail chemists and 50,000 stockists across India, establishing standard trade norms (such as 20% chemist margin).
_Avoid_: Druggists union, trade syndicate

**AWACS (AIOCD PharmaTrac)**:
A commercial market audit database providing aggregated retail secondary audit trends and market share statistics across the Indian Pharmaceutical Market.
_Avoid_: PharmaTrac, IMS, secondary tracker

**IPM (Indian Pharmaceutical Market)**:
The aggregate macroeconomic commercial pharmaceutical market benchmark in India against which company growth rates are measured.
_Avoid_: Domestic pharma sector, national market

**SAP SD / MM / FI**:
The enterprise resource planning core modules managing Sales & Distribution (orders and tax invoicing), Materials Management (inventory levels and batch master data), and Financial Accounting (credit notes, accruals, and ledger postings).
_Avoid_: ERP modules, core backend, SAP database
