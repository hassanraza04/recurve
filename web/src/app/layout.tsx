import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Recurve | know your recurring revenue cold",
  description:
    "Recurve turns your Stripe billing events into the metrics leadership runs on: MRR, the movement waterfall, cohort retention, NRR, and the accounts about to churn.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en" className="h-full antialiased">
      <body className="min-h-full bg-paper text-ink flex flex-col">
        {children}
      </body>
    </html>
  );
}
