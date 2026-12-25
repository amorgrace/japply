import Link from "next/link";

export function SiteHeader() {
  return (
    <header className="site-header">
      <Link href="/" className="wordmark">
        <svg viewBox="0 0 20 20" aria-hidden="true">
          <path d="M4 16 15 5M6 4h10v10" fill="none" stroke="currentColor" strokeWidth="3.2" />
        </svg>
        Japply
      </Link>
    </header>
  );
}
