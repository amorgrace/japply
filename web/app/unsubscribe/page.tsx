import type { Metadata } from "next";
import { Suspense } from "react";
import { SiteHeader } from "@/components/site-header";
import { UnsubscribeForm } from "./form";

export const metadata: Metadata = {
  title: "Stop emails",
  referrer: "no-referrer",
  robots: { index: false },
};

export default function UnsubscribePage() {
  return (
    <div className="stage short">
      <SiteHeader />
      <main className="message">
        <Suspense>
          <UnsubscribeForm />
        </Suspense>
      </main>
    </div>
  );
}
