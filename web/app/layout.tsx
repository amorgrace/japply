import type { Metadata, Viewport } from "next";
import localFont from "next/font/local";
import "./globals.css";

const spartan = localFont({
  src: "../node_modules/@fontsource-variable/league-spartan/files/league-spartan-latin-wght-normal.woff2",
  variable: "--font-spartan",
  weight: "100 900",
});
const figtree = localFont({
  src: "../node_modules/@fontsource-variable/figtree/files/figtree-latin-wght-normal.woff2",
  variable: "--font-figtree",
  weight: "300 900",
});
const josefin = localFont({
  src: "../node_modules/@fontsource-variable/josefin-sans/files/josefin-sans-latin-wght-italic.woff2",
  variable: "--font-josefin",
  style: "italic",
  weight: "100 700",
});

export const metadata: Metadata = {
  title: { default: "Japply: know when Italian MSc calls open", template: "%s | Japply" },
  description:
    "Pick a course and get an email when Italian universities open or change their MSc admission calls.",
};

export const viewport: Viewport = {
  viewportFit: "cover",
  interactiveWidget: "resizes-content",
  themeColor: "#ecdfc6",
  colorScheme: "light",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      data-scroll-behavior="smooth"
      className={`${spartan.variable} ${figtree.variable} ${josefin.variable}`}
    >
      <body>{children}</body>
    </html>
  );
}
