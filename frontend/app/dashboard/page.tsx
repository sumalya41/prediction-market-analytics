'use client';

import { useEffect, useState } from 'react';
import { getOverview, getMetadata, getHealth } from '@/lib/api';

export default function DashboardPage() {
  const [overview, setOverview] = useState<any>(null);
  const [meta, setMeta] = useState<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function load() {
      try {
        const [health, metadata, overviewData] = await Promise.all([
          getHealth(),
          getMetadata(),
          getOverview(),
        ]);
        if (health.mode !== 'synthetic') {
          setError('Environment mismatch: expected synthetic mode.');
          return;
        }
        setMeta(metadata);
        setOverview(overviewData);
      } catch (err) {
        setError('Data service unavailable.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  if (loading) return <main style={{ padding: 32 }}><h2>Loading synthetic evidence...</h2></main>;
  if (error) return <main style={{ padding: 32 }}><h2>{error}</h2></main>;

  const data = overview?.data ?? {};
  const topCountries = data.top_countries ?? [];
  const topPlatforms = data.top_platforms ?? [];
  const topCategories = data.top_categories ?? [];
  const topExpansion = data.top_expansion_markets ?? [];

  function renderMetricCard(label: string, value: string | number) {
    return (
      <div key={label} style={{ background: '#111b2f', border: '1px solid #2a3656', borderRadius: 12, padding: 18 }}>
        <div style={{ fontSize: 12, color: '#98a8c7', textTransform: 'uppercase', letterSpacing: 0.8 }}>{label}</div>
        <div style={{ fontSize: 28, marginTop: 12, fontWeight: 700 }}>{String(value)}</div>
        <div style={{ marginTop: 6, fontSize: 12, color: '#a5d6ff' }}>synthetic</div>
      </div>
    );
  }

  return (
    <main style={{ padding: 32, background: '#0b1020', minHeight: '100vh', color: '#e5eefb' }}>
      <div style={{ border: '1px solid #2a3656', borderRadius: 12, padding: 16, background: '#111b2f', marginBottom: 24 }}>
        <strong>SYNTHETIC DATA — PIPELINE VALIDATION MODE</strong>
        <div style={{ marginTop: 8, color: '#cfe0ff' }}>
          These figures are synthetic fixtures and are NOT empirical estimates of real prediction-market demand.
        </div>
      </div>

      <h1 style={{ marginBottom: 20 }}>Overview</h1>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(180px, 1fr))', gap: 16, marginBottom: 28 }}>
        {[
          ['Modeled Volume', data.total_estimated_volume ?? 0],
          ['Modeled Participants', data.total_estimated_participants ?? 0],
          ['Countries Covered', data.country_count ?? 0],
          ['Platforms Covered', data.platform_count ?? 0],
          ['Categories Covered', data.category_count ?? 0],
          ['Regions Covered', data.region_count ?? 0],
        ].map(([label, value]) => renderMetricCard(String(label), value as string | number))}
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 20 }}>
        <section style={{ background: '#111b2f', border: '1px solid #2a3656', borderRadius: 12, padding: 18 }}>
          <h3 style={{ marginTop: 0, marginBottom: 12 }}>Top countries</h3>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {topCountries.map((item: any) => (
              <li key={item.country_code} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid #22304d' }}>
                <span>{item.country_code}</span>
                <strong>{Number(item.demand_score ?? 0).toFixed(2)}</strong>
              </li>
            ))}
          </ul>
        </section>

        <section style={{ background: '#111b2f', border: '1px solid #2a3656', borderRadius: 12, padding: 18 }}>
          <h3 style={{ marginTop: 0, marginBottom: 12 }}>Platform mix</h3>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {topPlatforms.map((item: any) => (
              <li key={item.platform} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid #22304d' }}>
                <span>{item.platform}</span>
                <strong>{Number(item.demand_score ?? 0).toFixed(2)}</strong>
              </li>
            ))}
          </ul>
        </section>

        <section style={{ background: '#111b2f', border: '1px solid #2a3656', borderRadius: 12, padding: 18 }}>
          <h3 style={{ marginTop: 0, marginBottom: 12 }}>Categories</h3>
          <ul style={{ listStyle: 'none', padding: 0, margin: 0 }}>
            {topCategories.map((item: any) => (
              <li key={item.category} style={{ display: 'flex', justifyContent: 'space-between', padding: '8px 0', borderBottom: '1px solid #22304d' }}>
                <span>{item.category}</span>
                <strong>{Number(item.demand_score ?? 0).toFixed(2)}</strong>
              </li>
            ))}
          </ul>
        </section>
      </div>

      <section style={{ background: '#111b2f', border: '1px solid #2a3656', borderRadius: 12, padding: 18, marginTop: 24 }}>
        <h3 style={{ marginTop: 0, marginBottom: 12 }}>Top expansion opportunities</h3>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: 12 }}>
          {topExpansion.map((item: any, index: number) => (
            <div key={`${item.country_code}-${index}`} style={{ background: '#0f172a', border: '1px solid #2a3656', borderRadius: 10, padding: 12 }}>
              <div style={{ fontWeight: 700, marginBottom: 6 }}>{item.country_code}</div>
              <div style={{ color: '#cfe0ff', fontSize: 13 }}>{item.region}</div>
              <div style={{ marginTop: 8, color: '#a5d6ff' }}>{item.category}</div>
              <div style={{ marginTop: 12, fontWeight: 600 }}>{Number(item.expansion_score ?? item.demand_score ?? 0).toFixed(2)} expansion score</div>
            </div>
          ))}
        </div>
      </section>

      <div style={{ marginTop: 20, color: '#98a8c7', fontSize: 12 }}>
        {meta?.meta?.run_id ? `Run ID: ${meta.meta.run_id}` : 'Synthetic run'}
      </div>
    </main>
  );
}
