import { ApiEnvelope, CountryDemand, HealthResponse, MetadataResponse, Opportunity, RegionalDemand, RegulatoryOverlay } from './types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://127.0.0.1:8000';

async function fetchJson<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, { cache: 'no-store' });
  if (!response.ok) {
    throw new Error('Unable to load dashboard data.');
  }
  return response.json() as Promise<T>;
}

export async function getMetadata(): Promise<MetadataResponse> {
  return fetchJson<MetadataResponse>('/api/metadata');
}

export async function getHealth(): Promise<HealthResponse> {
  return fetchJson<HealthResponse>('/api/health');
}

export async function getOverview(): Promise<ApiEnvelope<Record<string, unknown>>> {
  return fetchJson<ApiEnvelope<Record<string, unknown>>>('/api/overview');
}

export async function getCountries(params?: Record<string, string | number | undefined>): Promise<ApiEnvelope<CountryDemand[]>> {
  const query = new URLSearchParams();
  Object.entries(params ?? {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') query.set(key, String(value));
  });
  const suffix = query.toString() ? `?${query.toString()}` : '';
  return fetchJson<ApiEnvelope<CountryDemand[]>>(`/api/geography/countries${suffix}`);
}

export async function getRegions(): Promise<ApiEnvelope<RegionalDemand[]>> {
  return fetchJson<ApiEnvelope<RegionalDemand[]>>('/api/geography/regions');
}

export async function getPlatforms(): Promise<ApiEnvelope<CountryDemand[]>> {
  return fetchJson<ApiEnvelope<CountryDemand[]>>('/api/platforms');
}

export async function getCategories(): Promise<ApiEnvelope<CountryDemand[]>> {
  return fetchJson<ApiEnvelope<CountryDemand[]>>('/api/categories');
}

export async function getConcentration(): Promise<ApiEnvelope<Record<string, number>>> {
  return fetchJson<ApiEnvelope<Record<string, number>>>('/api/concentration');
}

export async function getRegulation(): Promise<ApiEnvelope<RegulatoryOverlay[]>> {
  return fetchJson<ApiEnvelope<RegulatoryOverlay[]>>('/api/regulation');
}

export async function getOpportunities(): Promise<ApiEnvelope<Opportunity[]>> {
  return fetchJson<ApiEnvelope<Opportunity[]>>('/api/opportunities');
}

export async function getEvents(): Promise<ApiEnvelope<Record<string, unknown>[]>> {
  return fetchJson<ApiEnvelope<Record<string, unknown>[]>>('/api/events');
}

export async function getMethodology(): Promise<ApiEnvelope<Record<string, unknown>[]>> {
  return fetchJson<ApiEnvelope<Record<string, unknown>[]>>('/api/methodology');
}
