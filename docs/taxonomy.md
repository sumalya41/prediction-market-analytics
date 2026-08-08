# Taxonomy

## Categories

### politics
Definition: election, government, legislative, or institutional political markets.
Inclusion examples: election winner, president, senate, referendum, impeachment.
Exclusion examples: general world news, economics without explicit political context.

### sports
Definition: sports competitions and outcomes.
Inclusion examples: NBA, NFL, soccer, Champions League, tennis, Olympics.
Exclusion examples: entertainment awards and macroeconomic markets.

### macro
Definition: macroeconomic or central-bank related markets.
Inclusion examples: CPI, inflation, Fed, FOMC, interest rate, GDP, recession.
Exclusion examples: equity-only, sports, or celebrity markets.

### crypto
Definition: digital asset and blockchain-related markets.
Inclusion examples: Bitcoin, BTC, Ethereum, ETH, Solana, SOL, crypto prices.
Exclusion examples: non-crypto financial markets.

### entertainment
Definition: film, music, awards, and other entertainment markets.
Inclusion examples: Oscars, Grammys, Eurovision, movie awards.
Exclusion examples: sports and political outcomes.

### other
Definition: fallback category for unknown, weak, or uncategorized markets.
Inclusion examples: empty tags, generic placeholders, ambiguous markets.
Exclusion examples: known category matches above.

## Regions

### global
Definition: worldwide or region-agnostic markets.
Examples: global, worldwide, Bitcoin, Ethereum.

### north_america
Definition: North American countries or North America-specific markets.
Examples: US, United States, Canada.

### latin_america
Definition: Latin American markets and regional references.
Examples: Brazil, Argentina, Colombia, LatAm.

### europe
Definition: European Union, Europe-wide, or country-specific European markets.
Examples: EU, Europe, France, Germany, UK.

### mena
Definition: Middle East and North Africa markets.
Examples: Middle East, North Africa, Saudi Arabia, UAE, Egypt.

### sub_saharan_africa
Definition: Sub-Saharan Africa markets.
Examples: Nigeria, Kenya, South Africa.

### asia_pacific
Definition: Asia-Pacific and APAC-related markets.
Examples: China, Japan, India, South Korea, Australia, APAC.

## Mapping precedence

1. Rules are stored in data/taxonomy/category_map.csv.
2. Platform-specific rules are evaluated before generic rules.
3. Higher priority wins.
4. Tag-based rules are evaluated before title rules, which are evaluated before description rules.
5. If a rule only sets category, it should not override region.
6. If a rule only sets region, it should not override category.
7. Category defaults to other.
8. Region defaults to global.

## Conflict handling

- If multiple rules match, the highest priority match wins for each dimension independently.
- When priority is tied, tag rules outrank title rules, and title rules outrank description rules.
- If category and region come from different rules, each winning rule is stored separately.

## Per-platform mapping notes

### Polymarket
- Expected tags: assumed broad topical tags such as politics, sports, macro, crypto, entertainment.
- Expected title/description patterns: assumed English-language market titles and descriptions.
- Known or assumed tags: these are assumed for scaffolding only.
- Unknown tags: default to other/global unless a rule matches.
- Citation/source status: assumed; no live source verification in this part.

### Limitless
- Expected tags: assumed topical tags derived from Base subgraph or RPC metadata.
- Expected title/description patterns: assumed English-language titles and descriptions.
- Known or assumed tags: assumed for scaffolding only.
- Unknown tags: default to other/global unless a rule matches.
- Citation/source status: assumed; no live source verification in this part.

### Predict.fun
- Expected tags: assumed topical tags derived from BNB Chain subgraph or RPC metadata.
- Expected title/description patterns: assumed English-language titles and descriptions.
- Known or assumed tags: assumed for scaffolding only.
- Unknown tags: default to other/global unless a rule matches.
- Citation/source status: assumed; no live source verification in this part.
