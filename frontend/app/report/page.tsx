export default function ReportPage() {
  return (
    <main style={{padding: 32, background: '#0b1020', minHeight: '100vh'}}>
      <div style={{border: '1px solid #2a3656', borderRadius: 10, padding: 16, background: '#111b2f', marginBottom: 24}}>
        <strong>SYNTHETIC DATA — PIPELINE VALIDATION MODE</strong>
        <div style={{marginTop: 8, color: '#cfe0ff'}}>
          These figures are synthetic fixtures and are NOT empirical estimates of real prediction-market demand.
        </div>
      </div>
      <h1>Report</h1>
      <p>Report sections will be generated from API-backed outputs without any new analytical logic.</p>
    </main>
  );
}
