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

**GST (Goods and Services Tax)**:
India's indirect tax on supply of goods. GST is stripped out of MRP at the top of the margin ladder; the CO-POL-014 worked example uses 12% (MRP / 1.12).
_Avoid_: VAT, sales tax

**P&L (Profit and Loss)**:
The income statement. Expiry write-offs, returns provisions and scheme FOC all hit the GM P&L, which the CFO signs off.
_Avoid_: Income sheet, bottom line

**Ind AS 115 (Refund Liability)**:
The Indian Accounting Standard on revenue recognition. Expected expiry returns must be provided for as a refund liability at the time of sale, so higher expected returns reduce recognised revenue.
_Avoid_: Returns reserve, bad-debt provision

---

## 2. Supply Chain, Logistics & Warehousing

**CFA (Carrying and Forwarding Agent)**:
A third-party logistics and warehousing provider operating under a service contract to store inventory, pick, pack, and invoice local stockists on the manufacturer's behalf.
_Avoid_: Depot, C&F agent, warehouse vendor, 3PL
_Note_: The case documents use **C&F** (Carrying & Forwarding) and **CFA** interchangeably; the agreement is titled "C&F agreement" (SC-AGR-CF-003).

**SKU (Stock Keeping Unit)**:
One sellable product-pack combination, identified in this project by an internal `PFL####` code (PFL1001 to PFL1603). No brand names are used in analysis files.
_Avoid_: Product, item, brand

**ERP (Enterprise Resource Planning)**:
The company's core transaction system, SAP here (see SAP SD / MM / FI). The pilot reads static extracts only; no ERP write-back.
_Avoid_: Backend, the system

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

**QA (Quality Assurance)**:
The plant function that releases each manufactured batch (with a CoA) before it moves to the CDC.
_Avoid_: QC, testing team

**SLA (Service Level Agreement)**:
Contracted service targets for CFAs and transporters (Schedule 4 of the C&F agreement). Not to be confused with SLA = State Licensing Authority in section 5.
_Avoid_: KPI, target

**TAT (Turnaround Time)**:
Elapsed days for a process step. In the QBR pack, "Claim-to-CN TAT" is days from claim receipt to credit note posting; policy is 30 days, actual runs 44–47.
_Avoid_: Cycle time, lead time

**OTD (On-Time Delivery)**:
Transporter metric measured from LR date to POD date (QBR pack, ~94–96%).
_Avoid_: OTIF (OTD has no in-full component)

**MKT (Mean Kinetic Temperature)**:
A single weighted temperature summarising a storage period's thermal stress on medicines; CFA data loggers must report it (C&F agreement §3.2).
_Avoid_: Average temperature

**WS-02**:
The company's internal warehouse standard that CFA premises must meet, alongside CDSCO GDP guidance.
_Avoid_: Warehouse SOP

**Fire NOC (No Objection Certificate)**:
Fire-safety clearance from the local fire authority that CFA premises must hold.
_Avoid_: Fire licence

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

**LBE (Leakage, Breakage, Expiry)**:
Trade-association (AIOCD) term for non-saleable returns, roughly equal to BED. Policy CO-POL-014 §5.1 settles LBE claims on the same terms as NE. The expansion is standard industry usage; the case documents do not spell it out.
_Avoid_: Damage claim

**Claim Number (CLM-yymm-nnnnn)**:
The ID assigned when a claim enters the claims register, e.g. CLM-2605-04488 = May 2026, sequence 04488.
_Avoid_: Ticket number, reference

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
_Codes_: `QS-FYyyQn-A` (Tier A, e.g. 10 + 2) and `QS-FYyyQn-B` (Tier B, e.g. 10 + 1). Other scheme types in CO-POL-014 §4.2: `SL-yy-nn` (seasonal, free packs on first orders of the season) and `NS-yy-nn` (one-time opening terms for a new stockist). Since 15 Nov 2024 only QS schemes have been issued.

**Scheme Circular (SC/yy/mm)**:
The Sales Ops circular that launches a scheme, e.g. SC/24/12 = December 2024 circular launching QS-FY25Q3. Listed in Annexure B of CO-POL-014.
_Avoid_: Scheme letter, notice

**MR (Medical Representative)**:
Field sales rep who details doctors and collects POB from chemists. In the stockist emails and voice notes, the MR is often the one pushing scheme stock.
_Avoid_: Salesman, rep, field agent

**Area Manager / RSM (Regional Sales Manager)**:
The field sales line above the MR: Area Manager runs an HQ (e.g. "Lucknow HQ"), RSM runs a region and can approve a one-time 20% credit-limit release. **HQ** = a sales headquarter town, not corporate head office.
_Avoid_: Territory head, zonal manager

**QT Incentive (Quarterly Target Incentive)**:
Field-force bonus paid on hitting the quarter's primary sales target. Per the voice notes it now pays only at 100% achievement (96% pays zero), which drives quarter-end pushing. Expansion inferred from the voice notes.
_Avoid_: Commission, bonus

**PCPM (Per Capita Per Month)**:
Field-force productivity: primary sales per rep per month (QBR pack, ~INR 4.0–4.3 lakh).
_Avoid_: Rep productivity

**MAT (Moving Annual Total)**:
Sum of the last 12 months, used for AWACS market-share and growth comparisons against IPM.
_Avoid_: YTD, annual sales

**MAPE (Mean Absolute Percentage Error)**:
Forecast accuracy metric; the national SKU-month forecast sits around 14%.
_Avoid_: Forecast error %

**S&OP (Sales and Operations Planning)**:
The monthly process that aligns the demand forecast with supply and CFA replenishment, owned by the demand planner.
_Avoid_: Demand plan, supply review

**KPI (Key Performance Indicator)**:
A tracked metric. Project Sankalp is mandated on two: NE/expiry returns and short supply.
_Avoid_: Metric, target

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

**Head SC (Head of Supply Chain)**:
Owner of planning, the CDC, CFA replenishment and CFA contracts; signs off any IDT. SteerCo member.
_Avoid_: Logistics head

**CFO (Chief Financial Officer)**:
Sponsor of Project Sankalp and SteerCo chair; approves schemes above the 3% cap and signs off write-offs.
_Avoid_: Finance head

**SteerCo (Steering Committee)**:
The engagement's decision forum: CFO, Head SC and NSM. Final recommendations are presented here.
_Avoid_: Board, leadership team

**Sales Ops (Sales Operations)**:
The team that issues scheme circulars and maintains the scheme register.
_Avoid_: Sales admin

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

**DL (Drug Licence)**:
Shorthand for the stockist's Form 20B/21B wholesale licence. Billing is blocked in SAP once a DL lapses. Not to be confused with DL = Delhi in the state codes.
_Avoid_: Trade licence

**SLA (State Licensing Authority)**:
The state drug regulator that issues and renews wholesale DLs, under CDSCO. Not to be confused with SLA = Service Level Agreement in section 2.
_Avoid_: Drug controller office

**Rule 65 (Drugs Rules, 1945)**:
The rule setting record-keeping conditions for licensed wholesalers and CFAs (purchase/sale records, batch and expiry).
_Avoid_: Licence conditions

**Schedule H1**:
A mandatory regulatory classification under the Drugs and Cosmetics Rules for potent prescription drugs (such as 3rd/4th generation cephalosporins and anti-TB drugs) requiring chemists to log patient and prescriber details for 3 years.
_Avoid_: Restricted list, narcotic register

**CDSCO (Central Drugs Standard Control Organisation)**:
India's national apex regulatory authority responsible for pharmaceuticals, clinical trials, and medical devices.
_Avoid_: Indian FDA, central drug board

**GDP (Good Distribution Practices)**:
Formal operational standards specifying controlled ambient storage (below 25°C or 30°C), calibrated data logging, and vehicle qualification across pharmaceutical distribution.
_Avoid_: Warehouse standards, storage rules

**MoHFW (Ministry of Health and Family Welfare)**:
The ministry CDSCO sits under; publisher of the GDP guidance.
_Avoid_: Health department

**WHO TRS 1025**:
WHO Technical Report Series No. 1025, whose annex on good storage and distribution practices the CDSCO GDP guidance is aligned with.
_Avoid_: WHO guidelines (too vague)

**QMS (Quality Management System)**:
The documented quality processes (SOPs, deviations, CAPA, audits) that GDP requires a distributor or CFA to run.
_Avoid_: Quality manual

**ECPMP (Ethics Committee for Pharma Marketing Practices)**:
The committee each pharma association must set up under UCPMP 2024 to hear complaints.
_Avoid_: Compliance board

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

**HSN (Harmonized System of Nomenclature) Code**:
The product classification code printed on every GST invoice; it determines the GST rate.
_Avoid_: Product code, tariff code

**Signed QR Code**:
The QR code returned by the IRP with the IRN; it must be printed on the e-invoice or credit note.
_Avoid_: Barcode

**GSTR-1**:
The monthly GST return of outward supplies. Credit notes must be reported in it, so a CN dated in the wrong month causes a mismatch.
_Avoid_: Sales return (the tax form, not the goods)

**CGST Act / CBIC / GSTN**:
CGST Act, 2017 = Central GST law. CBIC (Central Board of Indirect Taxes and Customs) = the administering tax authority. GSTN (GST Network) = the company running the GST portal and IRP.
_Avoid_: Tax department, GST portal (when the specific body matters)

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

**CGHS / ESIC**:
Central Government Health Scheme and Employees' State Insurance Corporation: government health schemes that buy medicines by tender. Out of scope (institutional business).
_Avoid_: Government hospitals

**JV (Joint Venture)**:
Shared-ownership company; the Ahmedabad plant is a JV with Zydus.
_Avoid_: Partner plant

**SAP SD / MM / FI**:
The enterprise resource planning core modules managing Sales & Distribution (orders and tax invoicing), Materials Management (inventory levels and batch master data), and Financial Accounting (credit notes, accruals, and ledger postings).
_Avoid_: ERP modules, core backend, SAP database

---

## 6. Reading Aid: Codes, Units & Shorthand in the Case Documents

Not domain concepts, but they slow down reading if unknown. Expansions marked _(inferred)_ are not spelled out in the documents.

**Document numbers**

| Code | Document | How to read it |
|---|---|---|
| CE-BRF-2026-07 | 01 Company & channel overview | CE = Channel Engagement _(inferred)_, BRF = briefing pack, July 2026 |
| CO-POL-014 | 02 Trade terms & returns policy | Company policy no. 14 (v4.2) |
| SC-AGR-CF-003 | 03 C&F agreement & SOP | Supply Chain agreement, C&F no. 3 |
| CE-SNK-NOTE-01 | 04 Stakeholder interview notes | SNK = Project Sankalp |
| CE-SNK-EXP-02 | 05 Inbox export | EXP = export (not expiry) |
| FIN-QBR-FY27Q1-GM | 06 QBR finance & MIS pack | Finance QBR for FY27 Q1, GM portfolio. MIS = Management Information System (internal reporting) |

**Record IDs**

| Pattern | Meaning | Example |
|---|---|---|
| `CF-<zone><nn>` | CFA depot: N/E/W/S zone | CF-N01 Gurugram, CF-N02 Lucknow, CF-E01 Kolkata, CF-W01 Bhiwandi, CF-S01 Chennai, CF-S02 Hyderabad |
| `STK####` | Stockist | STK0025 |
| `PFL####` | SKU | PFL1401 |
| `INV/<cfa>/<yymm>/<nnnnnn>` | Tax invoice from a CFA | INV/E01/2606/076199 = CF-E01, June 2026 |
| `CLM-yymm-nnnnn` | Claim number | CLM-2605-04488 |
| `SC/yy/mm`, `QS-FYyyQn-A/B` | Scheme circular, scheme code | see QS entry |
| A1–A5 | Action items in the QBR minutes | |
| F-/H-/R-/Q-/L-### | Fact Book row IDs (facts, hypotheses, rules, assumptions/questions, laws) | F-002 |

**Time and money**

- **FY / Q1–Q4**: Indian financial year, April to March. FY27 = Apr 2026–Mar 2027; Q1 = Apr–Jun. So "FY27Q1 QBR" covers Apr–Jun 2026.
- **INR lakh / crore**: 1 lakh = 100,000; 1 crore = 10,000,000 (100 lakh). Values in the QBR pack are INR crore unless stated.

**Indian state codes** (CFA coverage table)

DL Delhi · HR Haryana · PB Punjab · RJ Rajasthan · CH Chandigarh · UP Uttar Pradesh · WB West Bengal · OD Odisha · BR Bihar · AS Assam · MH Maharashtra · GA Goa · TN Tamil Nadu · PY Puducherry · TS Telangana · AP Andhra Pradesh.
**"NE states"** in the CFA table = the North-Eastern states, not Near Expiry. **DL** is also Drug Licence; read from context.

**Product and therapy shorthand** (stockist emails, voice notes)

- **Amox-Clav** = Amoxicillin + Clavulanic acid (PFL1002). "Amox class" in a voice-note transcript is a mis-transcription of Amox-Clav.
- **Monte LC / Monti-LC** = Montelukast + Levocetirizine combination.
- **Azithro** = Azithromycin (PFL1001).
- **ODT** = Orally Disintegrating Tablet (e.g. Ondansetron 4 ODT, PFL1404).
- **CNS** = Central Nervous System therapy area.
- **Strip** = the blister pack unit stockists count in.

**Email and misc**

- **FW / RE** = forwarded / reply email subjects.
- **LLP / Pvt Ltd** = Limited Liability Partnership / Private Limited company (CFA legal forms).
- **TBD** = to be decided.
