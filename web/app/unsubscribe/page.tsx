import type { Metadata } from "next";
import { Suspense } from "react";
import { Landscape } from "@/components/journey/landscape";
import { SiteHeader } from "@/components/site-header";
import { UnsubscribeForm } from "./form";

export const metadata: Metadata = {
  title: "Stop emails",
  referrer: "no-referrer",
  robots: { index: false },
};

export default function UnsubscribePage() {
  return (
    <div className="short-page">
      <Landscape stop={0} />
      <SiteHeader />
      <main className="message">
        <Suspense>
          <UnsubscribeForm />
        </Suspense>
      </main>
    </div>
  );
}
