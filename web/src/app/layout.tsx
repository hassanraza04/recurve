import type { Metadata } from "next";
import localFont from "next/font/local";

import { Nav } from "@/components/nav";
import { getAccount } from "@/lib/data";
import { day } from "@/lib/format";

import "./globals.css";

const grotesk = localFont({
  src: "../../node_modules/@fontsource-variable/familjen-grotesk/files/familjen-grotesk-latin-wght-normal.woff2",
  weight: "400 700",
  variable: "--font-grotesk",
});

export const metadata: Metadata = {
  title: { default: "Recurve", template: "%s | Recurve" },
  description:
    "Subscription revenue from Stripe billing data: MRR, retention, cohorts, and customers who might leave.",
};

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const account = await getAccount();
  const source =
    account.source === "demo"
      ? "Demo data for a made-up company"
      : "Live data from a Stripe test account";

  return (
    <html lang="en" className={grotesk.variable}>
      <body>
        <a className="skip" href="#content">
          Skip to content
        </a>
        <Nav />
        <main id="content">{children}</main>
        <footer className="footer">
          <p>
            {source}, through {day(account.as_of)}.
          </p>
          <p>
            <a href="https://github.com/hassanraza04/recurve">Source on GitHub</a>
          </p>
        </footer>
      </body>
    </html>
  );
}
