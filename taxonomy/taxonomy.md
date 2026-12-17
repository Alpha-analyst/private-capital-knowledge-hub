# Taxonomy guide

How to tag a report in the private capital knowledge hub. Generated from `taxonomy.yaml`; edit that file, then run `python -m hub build`.

## How to tag a new document

1. Pick one **asset class**. If the report covers three or more evenly, use Multi-asset.
2. Pick every **lifecycle** stage that has at least one figure or a section in the report.
3. Pick one **region**: the narrowest one that covers the whole report.
4. Add **sectors** only when the report singles them out; otherwise Cross-sector.
5. Add **themes** only when a theme is a section, not a passing mention.
6. Name the file `{yyyy}-{mm}_{PUBLISHER}_{ASSET}_{REGION}_{slug}`.
7. Add a row to `index/library_index.csv` with status `queue`. Write a brief before switching it to `brief`.

### Naming rules

- yyyy-mm is the publication month; use the period end for data updates
- PUBLISHER is an upper-case short code from the publisher list (BAIN, MCK, OW, BCG, PWC, KPMG, LAZ, EY)
- ASSET and REGION are the codes in asset_codes and region_codes
- slug is the title in lower case, words joined by hyphens, at most 6 words

Asset codes: Buyout = `BO`, Growth & VC = `VC`, Private credit = `PCR`, Infrastructure = `INF`, Real estate = `RE`, Secondaries = `SEC`, Multi-asset = `MULTI`

Region codes: Global = `GLB`, North America = `NAM`, Europe = `EUR`, UK = `UK`, India = `IND`, Asia-Pacific = `APAC`

## Asset class (exactly one value)

| Value | Definition | Example 1 | Example 2 |
|---|---|---|---|
| **Buyout** | Control investments in mature companies, usually leveraged. | Bain Global PE Report | PitchBook US PE Breakdown |
| **Growth & VC** | Minority or early-stage equity in high-growth companies. | Bain India VC Report | EY-IVCA PE/VC roundup |
| **Private credit** | Non-bank lending: direct lending, mezzanine, asset-based finance, BDCs. | McKinsey GPMR private credit chapter | Ropes & Gray NAV loan alerts |
| **Infrastructure** | Long-life physical assets with contracted or regulated cash flows: energy, transport, digital. | McKinsey GPMR infrastructure chapter | Infra fund LP surveys |
| **Real estate** | Private equity and debt in property, including data centres and logistics. | McKinsey GPMR real estate chapter | Property fund outlooks |
| **Secondaries** | Trading existing fund interests (LP-led) or portfolios via GP-led deals and continuation vehicles. | Lazard Secondary Market Report | Jefferies Global Secondary Market Review |
| **Multi-asset** | Covers several private asset classes with no single focus. | BCG Global Principal Investors Report | Hamilton Lane Market Overview |

## Lifecycle (one or more values)

| Value | Definition | Example 1 | Example 2 |
|---|---|---|---|
| **Fundraising** | Capital raised by funds, LP appetite, fund sizes, time to close. | Buyout fundraising fell 16% to $395bn (Bain) | Closed-end credit fundraising ~$165bn (McKinsey) |
| **Deals & deployment** | New investments: deal value, count, size, multiples, sectors. | Buyout investment $904bn (Bain) | Median purchase multiple 11.8x (McKinsey) |
| **Value creation** | How returns are made after entry: operations, pricing, AI, buy-and-build. | BCG on measurable operating skill | Oliver Wyman on M&A-driven margin expansion |
| **Exits & liquidity** | Exits, distributions, DPI, IPOs, continuation vehicles, NAV loans. | Exit value $717bn (Bain) | DPI 6% vs 16% 2015-19 average (McKinsey) |
| **Returns & performance** | IRR, TVPI, dispersion, persistence, benchmarks vs public markets. | Top-quartile buyout returns 8% vs S&P 500 18% (McKinsey) | Top vs bottom quartile 20.7% vs 7.5% IRR (BCG) |
| **GP strategy** | Manager business models: scale, consolidation, wealth channel, specialisation. | Oliver Wyman on GP M&A | PwC on megafunds |

## Region (exactly one value)

| Value | Definition | Example 1 | Example 2 |
|---|---|---|---|
| **Global** | Two or more continents with no single focus. | Bain GPER | McKinsey GPMR |
| **North America** | US and Canada. | KPMG US Pulse | PitchBook US PE Breakdown |
| **Europe** | Continental Europe including the UK when not split out. | Invest Europe activity report | CMS European PE Study |
| **UK** | United Kingdom only. | BVCA Report on Investment Activity | BT telecom deal notes |
| **India** | India only. | Bain-IVCA India PE Report | EY-IVCA monthly roundup |
| **Asia-Pacific** | Asia-Pacific region or a country in it other than India. | Bain APAC PE Report | Japan buyout notes |

## Sector (one or more values)

| Value | Definition | Example 1 | Example 2 |
|---|---|---|---|
| **Cross-sector** | No sector focus. | Bain GPER | KPMG Pulse |
| **Technology** | Software, internet, IT services, AI. | Software secondaries discipline (Lazard) | AI capex (PwC) |
| **Healthcare** | Providers, pharma services, medtech. | Healthcare continuation vehicles (Lazard) | India healthcare deals |
| **Energy & infrastructure** | Power, renewables, transport, digital infrastructure. | $106tn infra need (McKinsey) | Data centres |
| **Consumer & retail** | Brands, retail, consumer services. | India consumer/retail momentum (Bain) |  |
| **Industrials** | Manufacturing, business services, supply chains. | India manufacturing (Bain) | Industrial supply chains (KPMG) |
| **Financial services** | Banks, insurers, asset managers, fintech. | GP stake and manager M&A (Oliver Wyman) |  |

## Content type (exactly one value)

| Value | Definition | Example 1 | Example 2 |
|---|---|---|---|
| **Annual report** | Yearly flagship review of a market. | Bain GPER | McKinsey GPMR |
| **Data update** | Quarterly, half-year or monthly figures with light commentary. | KPMG Pulse | EY-IVCA monthly roundup |
| **Outlook** | Forward-looking view of the year ahead. | PwC 2026 outlook | Hamilton Lane Market Overview |
| **Insight article** | Argument-led piece on one theme. | BCG on PE's shifting advantage | Oliver Wyman on GP M&A |
| **Legal & regulatory** | Law-firm or regulator update on structures and rules. | Ropes & Gray secondaries update | CMS deal-terms study |

## Themes (one or more values)

| Value | Definition | Example 1 | Example 2 |
|---|---|---|---|
| **AI** | AI as an investment theme or a tool for investors. | PwC: $5-8tn AI capex by 2030 | McKinsey: agentic AI in real estate |
| **Liquidity & DPI** | The distribution drought and tools to fix it. | McKinsey DPI 6% | Hamilton Lane liquidity shortfall |
| **Private wealth** | Individual investors, evergreen and semi-liquid funds. | McKinsey BDC redemptions | Oliver Wyman wealth trends |
| **GP consolidation** | Manager M&A, scale advantages, megafunds. | Oliver Wyman race for scale | PwC: size matters in fundraising |
| **Continuation vehicles** | GP-led secondaries that hold assets longer. | Lazard: CV issuance beyond tech | KPMG: GPs turn to CVs |
| **Rates & macro** | Interest rates, inflation, public-market comparisons. | BCG: rate tailwinds fade | McKinsey: returns vs S&P 500 |
