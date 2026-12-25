import type { Viewport } from "next";
import localFont from "next/font/local";
import { Journey } from "@/components/journey/journey";

const spartan = localFont({
  src: "../../node_modules/@fontsource-variable/league-spartan/files/league-spartan-latin-wght-normal.woff2",
  variable: "--font-spartan",
  weight: "100 900",
});
const figtree = localFont({
  src: "../../node_modules/@fontsource-variable/figtree/files/figtree-latin-wght-normal.woff2",
  variable: "--font-figtree",
  weight: "300 900",
});

export const viewport: Viewport = { themeColor: "#ecdfc6" };

export default function JourneyPage() {
  return (
    <div className={`${spartan.variable} ${figtree.variable}`}>
      <Journey />
    </div>
  );
}
