import './globals.css';
import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'Prediction Market Demand Dashboard',
  description: 'Synthetic analytics dashboard for prediction-market geographic demand',
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
