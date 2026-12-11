import { Link } from "react-router-dom";
import { ArrowLeft, CheckCircle2 } from "lucide-react";

interface AuthLayoutProps {
  children: React.ReactNode;
  /** Short context label shown above the headline (e.g. "Sign in"). */
  title: string;
}

const PROMISES = [
  { text: "A short, friendly brief — never a wall of links" },
  { text: "Catch up in about five minutes" },
  { text: "Private by default. No ads, no spam" },
];

/**
 * Split-screen wrapper shared by the sign-in and sign-up pages.
 */
export default function AuthLayout({ children, title }: AuthLayoutProps) {
  return (
    <div className="relative isolate overflow-hidden" aria-label={title}>
      {/* Soft ambient wash */}
      <div className="mask-fade-x pointer-events-none absolute inset-0 -z-10 overflow-hidden">
        <div className="mask-fade-y relative h-full w-full">
          <div className="animate-blob absolute -left-48 -top-48 h-[38rem] w-[38rem] rounded-full bg-brand-100/45 blur-[110px]" />
          <div className="animate-blob absolute -bottom-56 -right-40 h-[32rem] w-[32rem] rounded-full bg-accent-100/35 blur-[110px] [animation-delay:4s]" />
          <div className="dot-grid absolute inset-0 opacity-20 [mask-image:radial-gradient(ellipse_at_center,black,transparent_72%)]" />
        </div>
      </div>

      <div className="grid items-center gap-12 py-10 lg:grid-cols-[1.05fr_1fr] lg:gap-16 lg:py-16">
        {/* Desktop pitch panel */}
        <div className="hidden max-w-xl lg:block">
          <Link
            to="/"
            className="inline-flex items-center gap-2 text-sm font-medium text-stone-500 transition-colors hover:text-brand-700"
          >
            <ArrowLeft className="h-4 w-4" />
            Back to home
          </Link>

          <p className="mt-8 text-[11px] font-semibold uppercase tracking-[0.18em] text-brand-700">
            AI Pulse
          </p>
          <h1 className="mt-4 font-display text-5xl leading-[0.98] tracking-tight text-stone-900">
            Your news,
            <span className="block italic text-brand-700">minus the noise.</span>
          </h1>

          <p className="mt-6 max-w-md text-lg leading-relaxed text-stone-600">
            Tell us what you care about and we&apos;ll send a calm, skimmable brief straight to your
            inbox.
          </p>

          <ul className="mt-8 space-y-3.5">
            {PROMISES.map((item) => (
              <li key={item.text} className="flex items-center gap-3">
                <span className="flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-brand-100 text-brand-700 ring-1 ring-inset ring-brand-200/70">
                  <CheckCircle2 className="h-3.5 w-3.5" />
                </span>
                <span className="text-stone-700">{item.text}</span>
              </li>
            ))}
          </ul>

          <div className="mt-10 flex items-center gap-4 rounded-2xl border border-stone-200/80 bg-white/70 p-4 shadow-soft backdrop-blur-sm">
            <div className="flex h-10 w-10 flex-shrink-0 items-center justify-center rounded-full bg-brand-100 text-xs font-bold text-brand-800 ring-1 ring-inset ring-brand-200/70">
              SR
            </div>
            <div>
              <p className="text-sm leading-relaxed text-stone-600">
                &ldquo;I finally unsubscribed from four newsletters. This does all of it.&rdquo;
              </p>
              <p className="mt-1 text-xs text-stone-400">Sofia R., Designer</p>
            </div>
          </div>
        </div>

        {/* Form card */}
        <div className="card card-hover w-full max-w-md justify-self-center p-7 sm:p-8 lg:justify-self-end">
          {children}
        </div>
      </div>
    </div>
  );
}

export function AuthCardHeader({
  icon,
  title,
  subtitle,
}: {
  icon: React.ReactNode;
  title: string;
  subtitle: string;
}) {
  return (
    <div className="mb-7 text-center">
      <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-700 text-accent-200 shadow-soft">
        {icon}
      </div>
      <h2 className="font-display text-3xl tracking-tight text-stone-900">{title}</h2>
      <p className="mt-2 text-sm text-stone-500">{subtitle}</p>
    </div>
  );
}

export function AuthError({ message }: { message: string }) {
  if (!message) return null;
  return (
    <div
      role="alert"
      className="animate-fade-in mb-4 flex items-center gap-2 rounded-xl border border-red-200 bg-red-50 px-3 py-2.5 text-sm text-red-700"
    >
      <span className="inline-block h-1.5 w-1.5 flex-shrink-0 rounded-full bg-red-500" />
      {message}
    </div>
  );
}
