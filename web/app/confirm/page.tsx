import type { Metadata } from "next";
import { Suspense } from "react";
import { ConfirmResult } from "./result";

export const metadata: Metadata = {
  title: "Confirm your email",
  referrer: "no-referrer",
  robots: { index: false },
};

export default function ConfirmPage() {
  return (
    <Suspense>
      <ConfirmResult />
    </Suspense>
  );
}
