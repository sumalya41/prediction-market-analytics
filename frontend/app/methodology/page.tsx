export default function MethodologyPage() {
  return (
    <main style={{padding: 32, background: '#0b1020', minHeight: '100vh'}}>
      <div style={{border: '1px solid #2a3656', borderRadius: 10, padding: 16, background: '#111b2f', marginBottom: 24}}>
        <strong>SYNTHETIC DATA — PIPELINE VALIDATION MODE</strong>
        <div style={{marginTop: 8, color: '#cfe0ff'}}>
          These figures are synthetic fixtures and are NOT empirical estimates of real prediction-market demand.
        </div>
      </div>
      <h1>Methodology</h1>
      <p>Methodology content will render from the API-backed markdown documents.</p>
    </main>
  );
}
