export type Mode = 'synthetic' | 'production';

export type ApiMeta = {
  mode: string;
  evidence_level: string;
  run_id?: string | null;
  method_versions?: Record<string, string | null>;
  generated_at?: string | null;
  count?: number;
  limit?: number;
  offset?: number;
  platforms?: string[];
  categories?: string[];
  countries?: string[];
  regions?: string[];
};

export type ApiEnvelope<T> = {
  data: T;
  meta: ApiMeta;
};

export type HealthResponse = {
  status: string;
  mode: string;
  version: string;
  timestamp: string;
};

export type MetadataResponse = ApiEnvelope<{
  mode: string;
  evidence_level: string;
  run_id?: string | null;
  method_versions?: Record<string, string | null>;
  generated_at?: string | null;
  platforms: string[];
  categories: string[];
  countries: string[];
  regions: string[];
}>;

export type CountryDemand = {
  date?: string;
  platform?: string;
  country_code?: string;
  region?: string;
  category?: string;
  demand_score?: number;
  confidence_score?: number;
  confidence_semantics?: string;
  evidence_level?: string;
  data_status?: string;
  method_version?: string;
  run_id?: string;
  calculation_timestamp?: string;
};

export type RegionalDemand = {
  date?: string;
  platform?: string;
  region?: string;
  regional_volume?: number;
  regional_demand_score?: number;
  data_status?: string;
  evidence_level?: string;
  method_version?: string;
  run_id?: string;
};

export type Opportunity = {
  country_code?: string;
  region?: string;
  platform?: string;
  category?: string;
  demand_score?: number;
  method_version?: string;
  run_id?: string;
  calculation_timestamp?: string;
  evidence_level?: string;
  data_status?: string;
  growth_score?: number;
  category_fit_score?: number;
  regulatory_feasibility_score?: number;
  liquidity_potential_score?: number;
  competitive_gap_score?: number;
  underserved_score?: number;
  underserved_score_additive?: number;
  expansion_score?: number;
  confidence_score?: number;
  confidence_semantics?: string;
};

export type RegulatoryOverlay = {
  platform?: string;
  country_code?: string;
  website_access?: number;
  trading_access?: number;
  funding_access?: number;
  withdrawal_access?: number;
  status?: string;
  regulatory_score?: number;
  source?: string;
  source_date?: string;
  evidence_level?: string;
  confidence?: number;
  notes?: string;
  accessibility_score?: number;
  regulatory_gap?: number;
  classification?: string;
  method_version?: string;
  run_id?: string;
  data_status?: string;
  calculation_timestamp?: string;
};
