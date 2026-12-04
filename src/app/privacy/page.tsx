import type { Metadata } from "next";
import { pageMetadata } from "@/lib/seo";
import Image from "next/image";
import Link from "next/link";
import Reveal from "@/components/Reveal";
import SiteFooter from "@/components/SiteFooter";
import SiteHeader from "@/components/SiteHeader";
import { STORE } from "@/lib/store";

export const metadata: Metadata = pageMetadata({
  title: "Privacy policy",
  description:
    "How LQ Furniture in Tupelo, MS handles your phone number, text message consent, and personal information.",
  path: "/privacy",
});

export default function Privacy() {
  return (
    <>
    <SiteHeader />
    <main className="px-5 py-14 sm:px-10 lg:px-16">
      <header>
        <h1 className="display max-w-3xl text-h1 text-lamp">
          Privacy policy
        </h1>
        <p className="mt-4 label text-fog">
          Effective August 13, 2026
        </p>
      </header>

      <div className="mt-12 max-w-2xl space-y-10 text-body text-lamp">
        <section>
          <h2 className="display text-h3 text-lamp">Who we are</h2>
          <p className="mt-3">
            LQ Furniture, a trade name of {STORE.legalName}, is a furniture
            store at {STORE.address}, {STORE.city}, {STORE.state} {STORE.zip}.
            You can reach us at {STORE.phone} or through our{" "}
            <Link href="/contact" className="underline underline-offset-4">contact form</Link>. This policy
            covers this website and our text message program.
          </p>
        </section>

        <section>
          <h2 className="display text-h3 text-lamp">What we collect</h2>
          <p className="mt-3">
            If you join our text list, we collect the mobile number you give
            us, plus a record of your consent: the version of the consent
            language you agreed to, the date and time, the page you signed up
            on, your IP address, and the state of the consent checkbox. We
            keep that record so we can prove you asked for the texts and so we
            can honor your opt-out.
          </p>
          <p className="mt-3">
            If you send a message through the contact page, we collect the
            name, phone number, and message you give us so we can call you
            back. We use that information to answer you and for nothing
            else.
          </p>
          <p className="mt-3">
            We do not sell anything online, so this site never collects
            payment information.
          </p>
        </section>

        <section>
          <h2 className="display text-h3 text-lamp">Cookies and tracking</h2>
          <p className="mt-3">
            This website uses three third-party analytics services,
            Metricool, Google Analytics, and Fathom Analytics, to count visits
            and see which pages people spend time on. To do that Metricool
            and Google Analytics may set a cookie or a similar identifier in
            your browser, and Google Analytics receives your approximate
            location, based on your IP address, along with your browser and
            device type. Fathom Analytics counts visits without setting
            cookies. We use all of this to learn which furniture people look
            at and when the site is busy, not to follow you around the
            internet.
          </p>
          <p className="mt-3">
            We also count a small number of actions so we know which parts of
            the site actually help: sending the contact form, joining the text
            list, tapping the phone number, asking for directions, and opening
            a financing application. What is recorded is that the action
            happened and which page it happened on. Nothing you type is
            included. Your name, your phone number, and your message go to us
            and to the services that deliver them, never to the analytics.
          </p>
          <p className="mt-3">
            We run no advertising pixels and no ad networks on this site, and
            we do not sell what the analytics collect. Google processes the
            Google Analytics data on our behalf under its own privacy policy.
          </p>
          <p className="mt-3">
            Most browsers let you block or clear cookies in their settings,
            and the site works fine if you do.
          </p>
        </section>

        <section>
          <h2 className="display text-h3 text-lamp">
            How we protect your information
          </h2>
          <p className="mt-3">
            Every page on this site, including the sign-up form, is served
            over an encrypted HTTPS connection, so anything you submit is
            encrypted in transit. Consent records and contact submissions
            are stored within our hosting provider&apos;s secured systems, and
            access is limited to the people at LQ Furniture and our website
            operator who need it to run the store and the text program.
          </p>
        </section>

        <section>
          <h2 className="display text-h3 text-lamp">
            Text messages and your consent
          </h2>
          <p className="mt-3">
            Our text list sends recurring automated marketing messages, about
            4 to 6 a month. Consent is not a condition of purchase. Message
            and data rates may apply.
          </p>
          <p className="mt-3">
            You can leave the list at any time. Reply STOP, QUIT, REVOKE, OPT
            OUT, CANCEL, UNSUBSCRIBE, or END to any message, tell us in the
            store, or call us at {STORE.phone}. However you tell us, we will
            honor it, and no later than 10 business days after you ask. Reply
            HELP to any message for help.
          </p>
        </section>

        <section>
          <h2 className="display text-h3 text-lamp">
            What we never do with your number
          </h2>
          <p className="mt-3">
            No mobile information will be shared with third parties or
            affiliates for marketing or promotional purposes. All the above
            categories exclude text messaging originator opt-in data and
            consent; this information will not be shared with or sold to
            any third parties.
          </p>
          <p className="mt-3">
            Your number is used for the LQ Furniture text program and
            nothing else. Service providers that deliver our texts may
            process your number solely to send messages on our behalf, and
            are not permitted to use it for their own purposes.
          </p>
        </section>

        <section>
          <h2 className="display text-h3 text-lamp">Terms of the program</h2>
          <p className="mt-3">
            The full terms of the text message program, including message
            frequency, opt-out keywords, and carrier disclosures, are in
            our{" "}
            <Link
              href="/terms"
              className="text-lamp underline underline-offset-4 hover:text-lq-press"
            >
              terms and conditions
            </Link>
            .
          </p>
        </section>

        <section>
          <h2 className="display text-h3 text-lamp">Questions</h2>
          <p className="mt-3">
            Call us at {STORE.phone} or come by the store. We are at{" "}
            {STORE.address} in {STORE.city}, open Wednesday through Saturday
            10am to 6pm and Sunday 12pm to 6pm.
          </p>
        </section>
      </div>

    </main>
    <section className="border-t border-night-3">
      <Reveal className="relative min-h-[260px] sm:min-h-[340px]">
        <Image
          src="/photos/IMG_8606.jpg"
          alt="The accessories aisle at LQ Furniture, crate tables of lamps and decor under string lights"
          fill
          sizes="100vw"
          className="object-cover"
        />
      </Reveal>
    </section>
    <SiteFooter />
    </>
  );
}
