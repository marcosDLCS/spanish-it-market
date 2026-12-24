# 📚 Official Data Sources, Methodology & Attribution

Every figure, chart point, table cell, and textual conclusion produced by **Spanish IT Market (`sim`)** traces back to an unaltered official public statistical snapshot stored in `.input/<source>/` and indexed by `.input/manifest.json` (source ID, dataset/table code, taxonomy scope, official portal URL, UTC retrieval timestamp, and SHA-256 digest).

---

## 1. Statistical Taxonomy Separation (Core Invariant)

`sim` strictly separates two commonly conflated labour-market definitions:

| Taxonomy Tag | Classification | Meaning |
| :--- | :--- | :--- |
| **`ict_specialists_isco`** | ISCO-08 (Eurostat) / CNO-11 (Spain) | Individuals working in **IT occupations across all industries** (e.g., software engineers in banks, retail, healthcare, public sector, and tech firms). |
| **`it_sector_nace_j62`** | NACE Rev.2 / CNAE-09 Section J & divisions `62–63` | Total employment or unemployment inside **Information & Communication / IT enterprises** (including non-IT staff such as sales, HR, and finance in tech companies). |

These series are never merged or summed in `.curated/`, CLI tables, or HTML charts.

### 1.1 What Are CNO-11 `27` and CNO-11 `38`?

**CNO-11** (*Clasificación Nacional de Ocupaciones 2011*) is Spain's official occupational classification used by both **INE** and **SEPE**, aligned with the EU's **ISCO-08**. It classifies **what job a person performs**, regardless of their employer's industry (banks, healthcare, retail, industry, public sector, or tech companies):

| Code | Official INE / SEPE Name | ISCO-08 Equivalent | 3-Digit Subgroups | Typical Roles |
| :--- | :--- | :--- | :--- | :--- |
| **`27`** | *Profesionales de las tecnologías de la información* (ICT Professionals) | `25` | `271` (Software & multimedia developers/analysts), `272` (Database, network & systems specialists) | Software engineers, systems analysts, web/app developers, DBAs, cloud/network architects |
| **`38`** | *Técnicos de las tecnologías de la información y las comunicaciones (TIC)* (ICT Technicians) | `35` | `381` (IT operations & user support technicians), `382` (Computer programming technicians), `383` (Audiovisual, broadcasting & telecom technicians) | Sysadmins, helpdesk/user support technicians, junior/support programmers, telecom & AV technicians |

> **Methodological note:** INE EPA table `65134` and SEPE `.xls` sheets `1.3` / `2.3A` publish these exact two 2-digit subgroups (`27` and `38`). Because `38` includes `383` (audiovisual, broadcasting, and telecommunications technicians), `CNO-11 27 + 38` is slightly broader than pure software/IT roles alone—just as Eurostat's `isoc_sks_itspt` (ISCO-08 `25` + `35` + selected ICT managers/electrotechnology roles) covers the full EU ICT-specialist definition.

---

## 2. Official Source Catalog

### 2.1 INE — Instituto Nacional de Estadística (Spain)

| Field | Value |
| :--- | :--- |
| **Primary Dataset / Table ID** | `65134` (*Ocupados por sexo y ocupación — CNO-11*, all sectors) |
| **Taxonomy Scope** | `ict_specialists_isco` |
| **Cadence** | Quarterly (`T1`–`T4` / `FK_Periodo` `19`–`22`) |
| **Default API Endpoint** | `https://servicios.ine.es/wstempus/js/ES/DATOS_TABLA/65134` |
| **Official Portal URL** | `https://www.ine.es/jaxiT3/Tabla.htm?t=65134` |
| **Optional Sector Tables** | `65123` (CNAE-2009 Section J / Div. 62) and `79281` (CNAE-2025, from 2026Q1) — `it_sector_nace_j62` (selectable via `--ine-table`) |
| **Hourly Labour Cost Table** | `6036` (*ETCL — Coste laboral por hora efectiva*, CNAE-09 Section J, EUR/hour) — `it_sector_nace_j62` |
| **Optional MCP Adapter** | Compatible with [`es-ine/mcp`](https://github.com/es-ine/mcp) — Operation `EPA` (`293`, *Encuesta de Población Activa*), tool `ine_select_multiple_table_data` (`det=2`, `tip="AM"`). |
| **Filters Applied** | National total (`Ambos sexos`), CNO-11 subgroup `27` (*Profesionales de las tecnologías de la información*) and subgroup `38` (*Técnicos de las tecnologías de la información y las comunicaciones (TIC)*) across **all economic sectors**. Combined `Total TIC (27+38)` is computed strictly on shared non-null quarters. |

**Statistical Caveats:**
- **Combined CNO-11 `27 + 38`:** Individual subgroups `27` and `38` are always preserved alongside the summed total. If either component is provisional, the combined quarter is marked `provisional`; if either is missing/secret, the total stays `null`.
- **Provisional & Secret Cells:** Observations flagged as provisional (`FK_TipoDato` `2`/`3` or provisional notes) are marked `provisional` and excluded from full-year YoY `%` deltas. Cells marked `Secreto: true` are preserved as `null`/`—` (never interpolated).

---

### 2.2 SEPE — Servicio Público de Empleo Estatal (Datos del Paro)

| Field | Value |
| :--- | :--- |
| **Primary Datasets (5-year CNO-11 `.xls`)** | Official monthly statistical workbooks: registered unemployment (`ESTADISTICA-DE-EMPLEO.xls` / `ESTAD-STICA_DE_EMPLEO.xls`, **Sheet `1.3`**, col `PARADOS`) & annual cumulative registered contracts (`ESTADISTICA_DE_CONTRATOS_ACUM.xls`, **Sheet `2.3A`**, col `TOTAL`) |
| **Unemployment Index** | `https://www.sepe.es/HomeSepe/que-es-el-sepe/estadisticas/empleo/estadisticas-nuevas.html` |
| **Contracts Index** | `https://www.sepe.es/HomeSepe/que-es-el-sepe/estadisticas/contratos/estadisticas-nuevas.html` |
| **Official Open Data Portal** | `https://sede.sepe.gob.es/portalSede/datos-abiertos/catalogo-de-datos-del-SEPE.html` |
| **Optional AE CSV Discovery** | `https://datos.gob.es/apidata/catalog/dataset/publisher/EA0041513` (CNAE-09 economic-activity CSVs when requested explicitly via `--sepe-url` or `discover_official_ae_csv_urls`) |
| **Direct Resource Prefix** | `https://sede.sepe.gob.es/es/portaltrabaja/resources/sede/datos_abiertos/datos` |
| **5-Year Selection Strategy** | Latest `window_years` complete December releases (`FINAL`, e.g., `2021-12`–`2025-12`) plus the latest published month of any newer partial year (`INCOMPLETE`, e.g., `2026-11*`). |
| **Supported Formats** | BIFF8 `.xls` (pure-Python stdlib parser, zero extra deps), `.xlsx`, and CSV (`utf-8-sig`, `utf-8`, `latin-1`, `cp1252`; `;` / `,` / `\t`). |

**Taxonomy Filters (Strictly Separated):**
- **`ict_specialists_isco` (CNO-11 occupations across all sectors):** subgroups `27` (*PROF. TECNOLOGÍAS DE LA INFORMACIÓN*) and `38` (*TÉC. TECNOLOG. INFORMAC. Y COMUNICACIONES (TIC)*) read strictly from occupation sheets `1.3` and `2.3A` (excluding CNAE rows with numeric codes `27`/`38`). Legacy CSV inputs also match CNO-11 prefixes `271`, `272`, `381`, `382`.
- **`it_sector_nace_j62` (CNAE-09 activities):** divisions `62`, `63`.

**Statistical Caveats:**
- **Registered vs. Survey Unemployment:** SEPE counts people officially registered at public employment offices (*paro registrado*), which differs methodologically from ILO/EPA survey unemployment published by INE and Eurostat. Note that INE EPA table `65247` only disaggregates unemployment to 1-digit major groups, so SEPE is the official source for CNO-11 `27`/`38` unemployment.
- **Incomplete YTD Releases:** Any SEPE snapshot with `month < 12` (e.g., `2026-11`) is tagged `incomplete`, rendered with `*` and hollow/dashed SVG bars, and excluded from full-year YoY `%` and CAGR `%`.

---

### 2.3 Eurostat — European Commission Statistical Office

| Dataset Code | Title | Taxonomy Scope | Units | Filters | Official Portal | API Endpoint |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `isoc_sks_itspt` | Employed ICT specialists | `ict_specialists_isco` | `THS`, `PC_EMP` | Annual, ES + `EU27_2020` + 27 EU member states | `https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itspt/default/table` | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_sks_itspt` |
| `isoc_sks_itsps` | Employed ICT specialists by sex | `ict_specialists_isco` | `PC`, `THS` | Annual, `sex=F`/`M`, ES + `EU27_2020` + 27 EU member states | `https://ec.europa.eu/eurostat/databrowser/view/isoc_sks_itsps/default/table` | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/isoc_sks_itsps` |
| `lfsa_egan2` | Employment by NACE Rev.2 activity | `it_sector_nace_j62` | `THS_PER` | Annual, `nace_r2=J`, `sex=T`, `age=Y15-64`, ES + `EU27_2020` + 27 EU member states | `https://ec.europa.eu/eurostat/databrowser/view/lfsa_egan2/default/table` | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lfsa_egan2` |
| `lc_lci_lev` | Hourly labour cost levels (Section J) | `it_sector_nace_j62` | `EUR` | Annual, `nace_r2=J`, `lcstruct=D1_D4_MD5`/`D11`, nominal EUR/h (not PPS-adjusted), ES + `EU27_2020` + 27 EU member states | `https://ec.europa.eu/eurostat/databrowser/view/lc_lci_lev/default/table` | `https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/lc_lci_lev` |

**European Benchmark Set:**
- **Focus country:** Spain (`ES`)
- **Aggregate benchmark:** EU-27 (`EU27_2020`) — excluded from country rankings.
- **Curated peer countries:** `DE`, `FR`, `IT`, `NL`, `PL`, `IE`, `SE`, `PT`.
- **Full ranking set (27 member states):** `AT`, `BE`, `BG`, `CY`, `CZ`, `DE`, `DK`, `EE`, `EL` *(Greece)*, `ES`, `FI`, `FR`, `HR`, `HU`, `IE`, `IT`, `LT`, `LU`, `LV`, `MT`, `NL`, `PL`, `PT`, `RO`, `SE`, `SI`, `SK`.

**Statistical Caveats:**
- Eurostat JSON-stat `status` flag `"p"` is preserved as `provisional` (rendered with hollow SVG markers in HTML and `*` in CLI, excluded from full-year YoY `%` deltas and CAGR).
- Missing country/year observations remain `null` (never imputed).

---

## 3. Verifying Provenance & Checksums Locally

1. Run `sim doctor` to verify every snapshot registered in `.input/manifest.json` exists, parses cleanly, and matches its SHA-256 digest.
2. Manually confirm any file checksum:
   ```bash
   shasum -a 256 .input/eurostat/eurostat_isoc_sks_itspt.json
   ```
3. Compare the output against the corresponding `"sha256"` entry in `.input/manifest.json` and the Provenance & Verification Appendix at the bottom of `.output/sim_it_market_report.html`.
