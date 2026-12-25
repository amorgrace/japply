import type { Metadata } from "next";
import { SiteHeader } from "@/components/site-header";

export const metadata: Metadata = { title: "Terms" };

// When these change, change TERMS_VERSION in japply/subscribers.py too.
export default function TermsPage() {
  return (
    <div className="terms">
      <SiteHeader />
      <main>
        <h1>Terms</h1>
        <p>Last changed 25 December 2026.</p>

        <h2>What you get</h2>
        <p>
          We check the admission pages on our list about once a day and email you when a page that
          covers your course, or a related one, changes. It&apos;s free.
        </p>

        <h2>What we can&apos;t promise</h2>
        <p>
          Japply isn&apos;t part of any university. We can miss a call, or be late or wrong. Always
          confirm dates and rules on the official page before you apply or pay for anything.
        </p>

        <h2>What we keep</h2>
        <p>
          Your email address, the country, degree and course you picked, and when you accepted
          these terms. We use them only to send you these emails, and we don&apos;t sell them. Our
          email provider handles your address to deliver the messages. When you sign up, we also hold
          your internet address for a day, to stop bots.
        </p>

        <h2>How to stop</h2>
        <p>
          Every email has a link that ends the alerts and deletes your details. If you never confirm
          your address, we delete it after about a week.
        </p>

        <h2>Questions</h2>
        <p>Reply to any Japply email.</p>
      </main>
    </div>
  );
}
