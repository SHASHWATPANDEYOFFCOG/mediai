import type { Metadata } from "next";
import DisclaimerBanner from "@/components/DisclaimerBanner";
import SiteFooter from "@/components/site/SiteFooter";
import SiteHeader from "@/components/site/SiteHeader";
import "./globals.css";

export const metadata: Metadata = {
  title: {
    default: "MediAI — Clinical Decision Support",
    template: "%s · MediAI",
  },
  description:
    "MediAI turns a lab report into flagged findings, cited reasoning, and grounded answers — with uncertainty and evidence on every result. Decision support, not diagnosis.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="flex min-h-screen flex-col">
        {/* Always-on safety banner (every page). */}
        <DisclaimerBanner />
        <SiteHeader />
        <main className="flex-1">{children}</main>
        <SiteFooter />
      </body>
    </html>
  );
}
