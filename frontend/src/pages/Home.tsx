import { useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import Reveal from "@/components/Reveal";
import CountUp from "@/components/CountUp";
import {
  ArrowRight,
  ArrowUpRight,
  Bell,
  Brain,
  CalendarClock,
  CheckCircle2,
  ChevronDown,
  Clock,
  Globe,
  Heart,
  Inbox,
  Layers,
  Mail,
  Newspaper,
  Quote,
  Rss,
  Shield,
  Sparkles,
  Star,
  TrendingUp,
  Users,
  Zap,
} from "lucide-react";
import { cn } from "@/shared/cn";

/* ------------------------------------------------------------------ */
/* Content                                                             */
/* ------------------------------------------------------------------ */

const SOURCES = [
  "TechCrunch",
  "The Verge",
  "Reuters",
  "BBC News",
  "Ars Technica",
  "Wired",
  "MIT News",
  "NASA",
  "Bloomberg",
  "The Atlantic",
  "Hacker News",
  "Nature",
];

const STATS = [
  { value: 50, suffix: "+", label: "Sources followed", note: "blogs, videos and news sites" },
  { value: 10, suffix: "k+", label: "Stories read daily", note: "so you don't have to" },
  { value: 500, suffix: "+", label: "Readers", note: "getting a calmer brief" },
  { value: 5, suffix: " min", label: "To catch up", note: "most mornings" },
];

const STEPS = [
  {
    icon: Heart,
    step: "01",
    title: "Pick what you care about",
    body: "Choose the topics you want to follow — from space to startups — and your feed tunes itself to match.",
    tags: ["AI", "Science", "Startups", "Design"],
    tint: "brand" as const,
  },
  {
    icon: Rss,
    step: "02",
    title: "We read the rest",
    body: "Every day AI Pulse scans your sources and pulls out the stories actually worth your time.",
    tags: ["Blogs", "Videos", "Newsletters"],
    tint: "moss" as const,
  },
  {
    icon: Mail,
    step: "03",
    title: "A short brief arrives",
    body: "A calm, skimmable email lands in your inbox — ready in minutes, on the schedule you pick.",
    tags: ["Daily", "Weekly", "Instant"],
    tint: "citrus" as const,
  },
];

const FEATURES = [
  {
    icon: Layers,
    title: "Every source, one place",
    body: "Blogs, videos, newsletters and news sites — gathered into a single, calm feed.",
  },
  {
    icon: Sparkles,
    title: "Summaries you can skim",
    body: "Each story is boiled down to the few lines that matter. Plain language, no jargon.",
  },
  {
    icon: Inbox,
    title: "Briefs in your inbox",
    body: "Pick daily, weekly or instant — your news arrives when you actually want it.",
  },
  {
    icon: Brain,
    title: "Topics that match you",
    body: "The more you read, the better your feed gets at guessing what you'll care about.",
  },
  {
    icon: Clock,
    title: "Fits your day",
    body: "Reading time is shown up front, so you always know the commitment before you click.",
  },
  {
    icon: Shield,
    title: "Private by default",
    body: "Your interests stay yours. No ads, no tracking, and no selling your data.",
  },
];

const WHY = [
  {
    title: "Save hours every week",
    body: "Stop opening ten tabs to catch up. The day's news comes to one quiet place.",
  },
  {
    title: "No noise, just signal",
    body: "We skip the filler and keep only the stories that are actually worth your time.",
  },
  {
    title: "All your sources together",
    body: "Blogs, videos and newsletters sit side by side — finally, in one view.",
  },
  {
    title: "Made for your schedule",
    body: "Morning person or night owl, your brief arrives at the moment that suits you.",
  },
];

const TESTIMONIALS = [
  {
    quote:
      "I used to spend an hour every morning catching up. Now it takes five minutes — and I actually remember what I read.",
    name: "Priya S.",
    role: "Product lead",
    initials: "PS",
  },
  {
    quote:
      "The summaries are spot on. It feels like a friend who reads everything and tells me the good parts.",
    name: "Daniel M.",
    role: "Founder",
    initials: "DM",
  },
  {
    quote:
      "I finally unsubscribed from four newsletters. This does all of it, in one calm email.",
    name: "Sofia R.",
    role: "Designer",
    initials: "SR",
  },
];

const FAQS = [
  {
    q: "How does the summary work?",
    a: "We read each story and turn it into a short, plain-language summary — just the key points. No jargon, no clickbait.",
  },
  {
    q: "Can I choose when I get emails?",
    a: "Yes. Pick daily, weekly or instant, and change it anytime from your settings. You're always in control.",
  },
  {
    q: "What kinds of sources do you follow?",
    a: "Blogs, news sites, video channels and newsletters. You can even add your own favorites so nothing important is missed.",
  },
  {
    q: "Is my information kept private?",
    a: "Always. We never sell or share your data, we don't run ads, and you can delete your account at any time.",
  },
];

/* ------------------------------------------------------------------ */
/* Small building blocks                                               */
/* ------------------------------------------------------------------ */

function TrustRow() {
  const items = [
    { icon: Shield, label: "Private by default" },
    { icon: Zap, label: "Ready in 2 minutes" },
    { icon: Heart, label: "No spam, ever" },
  ];
  return (
    <div className="flex flex-wrap items-center justify-center gap-x-6 gap-y-2 text-sm text-stone-500 lg:justify-start">
      {items.map((item) => (
        <span key={item.label} className="inline-flex items-center gap-1.5">
          <item.icon className="h-4 w-4 text-brand-600" />
          {item.label}
        </span>
      ))}
    </div>
  );
}

function DigestPreview() {
  const stories = [
    { tag: "AI", tagClass: "badge-brand", title: "A calmer way to build with smart tools", source: "The Verge" },
    { tag: "Space", tagClass: "badge-amber", title: "New images from the deep-space telescope", source: "NASA" },
    { tag: "Startups", tagClass: "badge-green", title: "Why small teams are winning right now", source: "TechCrunch" },
  ];

  return (
    <div className="relative mx-auto w-full max-w-[30rem]">
      {/* Soft ambient glow behind the card */}
      <div className="absolute -inset-8 -z-10 rounded-[2rem] bg-gradient-to-br from-brand-100/50 via-transparent to-accent-100/40 blur-2xl" />

      <div className="animate-float rounded-[1.5rem] border border-stone-200/70 bg-white/95 p-5 shadow-[0_16px_40px_-20px_rgba(28,31,28,0.16)] backdrop-blur-sm sm:p-6">
        <div className="mb-5 flex items-center justify-between gap-3 border-b border-stone-100 pb-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-brand-700 text-accent-300">
              <Mail className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <p className="truncate text-sm font-semibold text-stone-900">Your morning brief</p>
              <p className="text-xs text-stone-500">Friday, 11 Dec · 3 min read</p>
            </div>
          </div>
          <span className="inline-flex items-center gap-1.5 rounded-full bg-accent-100 px-2.5 py-1 text-[11px] font-semibold text-brand-900 ring-1 ring-inset ring-accent-300/60">
            <span className="relative flex h-1.5 w-1.5">
              <span className="absolute inline-flex h-full w-full animate-ping-soft rounded-full bg-brand-500" />
              <span className="relative inline-flex h-1.5 w-1.5 rounded-full bg-brand-600" />
            </span>
            Fresh
          </span>
        </div>

        <div className="space-y-3">
          {stories.map((story) => (
            <div
              key={story.title}
              className="flex items-start gap-3 rounded-xl border border-stone-100 bg-stone-50/60 p-3 transition-colors hover:border-brand-200 hover:bg-white"
            >
              <span className={cn("mt-0.5 shrink-0", story.tagClass)}>{story.tag}</span>
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium leading-snug text-stone-800">{story.title}</p>
                <p className="mt-0.5 text-xs text-stone-400">{story.source}</p>
              </div>
              <ArrowUpRight className="mt-0.5 h-4 w-4 flex-shrink-0 text-stone-300" />
            </div>
          ))}
        </div>

        <div className="mt-4 flex items-center justify-between border-t border-stone-100 pt-4">
          <span className="text-xs text-stone-500">Curated for you, every morning</span>
          <span className="inline-flex items-center gap-1 text-xs font-semibold text-brand-700">
            Read brief <ArrowRight className="h-3.5 w-3.5" />
          </span>
        </div>
      </div>

      {/* Floating chips */}
      <div className="animate-float-slow absolute -left-4 top-8 hidden rounded-full border border-stone-200/80 bg-white/90 px-3 py-1.5 text-xs font-medium text-stone-700 shadow-card backdrop-blur sm:block">
        <span className="inline-flex items-center gap-1.5">
          <Sparkles className="h-3.5 w-3.5 text-brand-600" /> AI & tech
        </span>
      </div>
      <div className="animate-float absolute -right-3 bottom-12 hidden rounded-full border border-stone-200/80 bg-white/90 px-3 py-1.5 text-xs font-medium text-stone-700 shadow-card backdrop-blur [animation-delay:1.4s] sm:block">
        <span className="inline-flex items-center gap-1.5">
          <Clock className="h-3.5 w-3.5 text-brand-600" /> 5 min read
        </span>
      </div>
    </div>
  );
}

function SourceTicker() {
  const row = [...SOURCES, ...SOURCES];
  return (
    <div className="relative overflow-hidden py-2">
      <div className="pointer-events-none absolute inset-y-0 left-0 z-10 w-20 bg-gradient-to-r from-[#fcfcfa] to-transparent" />
      <div className="pointer-events-none absolute inset-y-0 right-0 z-10 w-20 bg-gradient-to-l from-[#fcfcfa] to-transparent" />
      <div className="flex w-max animate-marquee gap-3 hover:[animation-play-state:paused]">
        {row.map((source, i) => (
          <span
            key={`${source}-${i}`}
            className="inline-flex items-center gap-2 whitespace-nowrap rounded-full border border-stone-200 bg-white/80 px-4 py-2 text-sm font-medium text-stone-600"
          >
            <span className="h-1.5 w-1.5 rounded-full bg-brand-500" />
            {source}
          </span>
        ))}
      </div>
    </div>
  );
}

function FaqItem({
  q,
  a,
  open,
  onToggle,
}: {
  q: string;
  a: string;
  open: boolean;
  onToggle: () => void;
}) {
  return (
    <div
      className={cn(
        "overflow-hidden rounded-2xl border bg-white transition-all duration-300",
        open ? "border-brand-200 shadow-card" : "border-stone-200/80 hover:border-stone-300"
      )}
    >
      <button
        type="button"
        onClick={onToggle}
        aria-expanded={open}
        className="flex w-full items-center justify-between gap-4 px-6 py-5 text-left"
      >
        <span className="text-base font-semibold text-stone-900">{q}</span>
        <span
          className={cn(
            "flex h-8 w-8 flex-shrink-0 items-center justify-center rounded-lg bg-stone-100 text-stone-500 transition-all duration-300",
            open && "rotate-180 bg-brand-100 text-brand-800"
          )}
        >
          <ChevronDown className="h-4 w-4" />
        </span>
      </button>
      <div
        className={cn(
          "grid transition-all duration-300 ease-out",
          open ? "grid-rows-[1fr] opacity-100" : "grid-rows-[0fr] opacity-0"
        )}
      >
        <div className="overflow-hidden">
          <p className="px-6 pb-5 text-sm leading-relaxed text-stone-600">{a}</p>
        </div>
      </div>
    </div>
  );
}

/* ------------------------------------------------------------------ */
/* Page                                                                */
/* ------------------------------------------------------------------ */

export default function HomePage() {
  const { isAuthenticated } = useAuth();
  const [openFaq, setOpenFaq] = useState<number | null>(0);

  return (
    <div className="space-y-24 pb-8">
      {/* ============ HERO ============ */}
      <section className="relative overflow-hidden pt-8 sm:pt-12">
        {/* Warm ambient wash */}
        <div className="mask-fade-x pointer-events-none absolute inset-0 -z-10 overflow-hidden">
          <div className="mask-fade-y relative h-full w-full">
            <div className="animate-blob absolute -left-48 -top-56 h-[38rem] w-[38rem] rounded-full bg-brand-100/50 blur-[110px]" />
            <div className="animate-blob absolute -right-56 top-0 h-[32rem] w-[32rem] rounded-full bg-accent-100/50 blur-[110px] [animation-delay:4s]" />
            <div className="animate-blob absolute -bottom-72 left-1/3 h-[28rem] w-[28rem] rounded-full bg-white/60 blur-[100px] [animation-delay:7s]" />
            <div className="dot-grid absolute inset-0 opacity-25 [mask-image:radial-gradient(ellipse_at_center,black,transparent_72%)]" />
          </div>
        </div>

        <div className="grid items-center gap-14 py-10 lg:grid-cols-[1.05fr_0.95fr] lg:gap-10 lg:py-16">
          <div className="text-center lg:text-left">
            <Reveal>
              <span className="section-eyebrow">
                <span className="h-1.5 w-1.5 rounded-full bg-accent-400" />
                Your personal news brief
              </span>
            </Reveal>

            <Reveal delay={80}>
              <h1 className="mt-6 font-display text-[2.75rem] leading-[0.95] tracking-tight text-stone-900 sm:text-6xl lg:text-[4.5rem]">
                The news you care about.
                <span className="mt-2 block text-brand-700 italic">None of the noise.</span>
              </h1>
            </Reveal>

            <Reveal delay={160}>
              <p className="mx-auto mt-7 max-w-xl text-lg leading-relaxed text-stone-600 lg:mx-0">
                AI Pulse reads hundreds of stories every day and sends you a short, friendly brief
                on the topics you love. Set up in two minutes. Free to start.
              </p>
            </Reveal>

            <Reveal delay={240}>
              <div className="mt-9 flex flex-col items-center gap-3 sm:flex-row sm:justify-center lg:justify-start">
                {isAuthenticated ? (
                  <>
                    <Link to="/news" className="btn-primary px-7 py-3.5 text-base">
                      Open my feed <ArrowRight className="h-5 w-5" />
                    </Link>
                    <Link to="/settings" className="btn-secondary px-7 py-3.5 text-base">
                      My settings
                    </Link>
                  </>
                ) : (
                  <>
                    <Link to="/register" className="btn-primary px-7 py-3.5 text-base">
                      Get your free brief <ArrowRight className="h-5 w-5" />
                    </Link>
                    <Link to="/login" className="btn-secondary px-7 py-3.5 text-base">
                      I have an account
                    </Link>
                  </>
                )}
              </div>
            </Reveal>

            <Reveal delay={320}>
              <div className="mt-8">
                <TrustRow />
              </div>
            </Reveal>
          </div>

          <Reveal delay={200} className="relative">
            <DigestPreview />
          </Reveal>
        </div>
      </section>

      {/* ============ SOURCE TICKER ============ */}
      <section className="-mx-4 border-y border-stone-200/70 bg-white/50 sm:-mx-6 lg:-mx-8">
        <div className="mx-auto max-w-7xl px-4 py-10 sm:px-6 lg:px-8">
          <p className="mb-5 text-center text-[11px] font-semibold uppercase tracking-[0.18em] text-stone-500">
            Stories gathered from sources you trust
          </p>
          <SourceTicker />
        </div>
      </section>

      {/* ============ STATS ============ */}
      <section className="mx-auto max-w-7xl">
        <div className="grid grid-cols-2 gap-5 lg:grid-cols-4">
          {STATS.map((stat, i) => (
            <Reveal key={stat.label} delay={i * 90}>
              <div className="card card-hover h-full text-center">
                <div className="font-display text-4xl tracking-tight text-stone-900 sm:text-5xl">
                  <CountUp end={stat.value} suffix={stat.suffix} />
                </div>
                <p className="mt-2 text-sm font-semibold text-stone-800">{stat.label}</p>
                <p className="mt-0.5 text-xs text-stone-500">{stat.note}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ============ HOW IT WORKS ============ */}
      <section id="how-it-works" className="mx-auto max-w-7xl scroll-mt-24">
        <Reveal className="mx-auto max-w-2xl text-center">
          <span className="section-eyebrow">How it works</span>
          <h2 className="mt-5 font-display text-4xl tracking-tight text-stone-900 sm:text-5xl">
            Three steps to a calmer inbox
          </h2>
          <p className="mt-4 text-lg leading-relaxed text-stone-600">
            No feeds to configure, no settings to drown in. Tell us what you like and we handle the rest.
          </p>
        </Reveal>

        <div className="relative mt-14 grid gap-6 md:grid-cols-3">
          <div className="absolute left-[16%] right-[16%] top-12 hidden h-px bg-gradient-to-r from-transparent via-brand-200 to-transparent md:block" />

          {STEPS.map((step, i) => {
            const tintStyles =
              step.tint === "brand"
                ? "bg-brand-700 text-accent-200"
                : step.tint === "moss"
                  ? "bg-brand-100 text-brand-800 ring-1 ring-inset ring-brand-200"
                  : "bg-accent-200 text-brand-900 ring-1 ring-inset ring-accent-300/70";
            const tagStyles =
              step.tint === "brand"
                ? "bg-brand-50 text-brand-800"
                : step.tint === "moss"
                  ? "bg-stone-100 text-stone-700"
                  : "bg-accent-50 text-brand-900";

            return (
              <Reveal key={step.step} delay={i * 120}>
                <div className="card card-hover relative h-full text-center">
                  <div
                    className={cn(
                      "mx-auto flex h-14 w-14 items-center justify-center rounded-2xl",
                      tintStyles
                    )}
                  >
                    <step.icon className="h-6 w-6" />
                  </div>
                  <p className="mt-5 font-mono text-[11px] font-semibold tracking-[0.18em] text-stone-400">
                    {step.step}
                  </p>
                  <h3 className="mt-2 text-xl font-semibold tracking-tight text-stone-900">{step.title}</h3>
                  <p className="mt-3 text-sm leading-relaxed text-stone-600">{step.body}</p>
                  <div className="mt-5 flex flex-wrap justify-center gap-2">
                    {step.tags.map((tag) => (
                      <span key={tag} className={cn("rounded-full px-3 py-1 text-xs font-medium", tagStyles)}>
                        {tag}
                      </span>
                    ))}
                  </div>
                </div>
              </Reveal>
            );
          })}
        </div>
      </section>

      {/* ============ FEATURES ============ */}
      <section className="mx-auto max-w-7xl">
        <Reveal className="mx-auto max-w-2xl text-center">
          <span className="section-eyebrow">Why you&apos;ll love it</span>
          <h2 className="mt-5 font-display text-4xl tracking-tight text-stone-900 sm:text-5xl">
            Everything you need. Nothing you don&apos;t.
          </h2>
          <p className="mt-4 text-lg leading-relaxed text-stone-600">
            A small set of thoughtful features, designed to save you time — not add to your to-do list.
          </p>
        </Reveal>

        <div className="mt-14 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((feature, i) => (
            <Reveal key={feature.title} delay={(i % 3) * 100}>
              <div className="group h-full rounded-2xl border border-stone-200/80 bg-white p-6 transition-all duration-300 hover:-translate-y-1 hover:border-brand-200 hover:shadow-card-hover">
                <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-50 text-brand-700 ring-1 ring-inset ring-brand-100 transition-all duration-300 group-hover:bg-brand-600 group-hover:text-white group-hover:ring-brand-600">
                  <feature.icon className="h-5 w-5" />
                </div>
                <h3 className="mt-5 text-lg font-semibold tracking-tight text-stone-900">{feature.title}</h3>
                <p className="mt-2 text-sm leading-relaxed text-stone-600">{feature.body}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ============ WHY AI PULSE ============ */}
      <section className="mx-auto max-w-7xl">
        <div className="overflow-hidden rounded-[1.75rem] border border-brand-100 bg-gradient-to-br from-brand-50/80 via-white to-accent-50/60">
          <div className="grid gap-10 p-8 sm:p-12 lg:grid-cols-2 lg:items-center lg:gap-14 lg:p-14">
            <Reveal>
              <span className="section-eyebrow">
                <span className="h-1.5 w-1.5 rounded-full bg-accent-400" />
                Why AI Pulse
              </span>
              <h2 className="mt-6 font-display text-4xl leading-[1.05] tracking-tight text-stone-900 sm:text-5xl">
                News that respects your time.
              </h2>
              <p className="mt-5 max-w-lg text-base leading-relaxed text-stone-600">
                Most of us don&apos;t need more information — we need the right information, at the
                right moment. That&apos;s all AI Pulse tries to do.
              </p>

              <ul className="mt-8 space-y-5">
                {WHY.map((item) => (
                  <li key={item.title} className="flex gap-4">
                    <span className="mt-0.5 flex h-6 w-6 flex-shrink-0 items-center justify-center rounded-full bg-brand-100 text-brand-700 ring-1 ring-inset ring-brand-200/70">
                      <CheckCircle2 className="h-3.5 w-3.5" />
                    </span>
                    <div>
                      <h3 className="font-semibold text-stone-900">{item.title}</h3>
                      <p className="mt-1 text-sm leading-relaxed text-stone-600">{item.body}</p>
                    </div>
                  </li>
                ))}
              </ul>
            </Reveal>

            <Reveal delay={140}>
              <div className="relative">
                <div className="absolute -inset-4 rounded-[2rem] bg-brand-100/40 blur-2xl" />
                <div className="relative rounded-[1.5rem] border border-stone-200/80 bg-white p-6 shadow-card">
                  <div className="flex items-center gap-3 border-b border-stone-100 pb-4">
                    <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-brand-700 text-accent-200">
                      <Bell className="h-5 w-5" />
                    </div>
                    <div>
                      <p className="text-sm font-semibold text-stone-900">Your brief is ready</p>
                      <p className="text-xs text-stone-500">Delivered at 7:00 AM</p>
                    </div>
                  </div>
                  <div className="mt-4 space-y-3">
                    {[
                      { icon: CalendarClock, label: "Morning brief", meta: "Every day at 7:00" },
                      { icon: Globe, label: "12 sources", meta: "Updated hourly" },
                      { icon: TrendingUp, label: "5 min read", meta: "Skimmable summary" },
                    ].map((row) => (
                      <div
                        key={row.label}
                        className="flex items-center gap-3 rounded-xl border border-stone-100 bg-stone-50/70 p-3"
                      >
                        <row.icon className="h-5 w-5 flex-shrink-0 text-brand-600" />
                        <div className="flex-1">
                          <p className="text-sm font-medium text-stone-800">{row.label}</p>
                          <p className="text-xs text-stone-500">{row.meta}</p>
                        </div>
                      </div>
                    ))}
                  </div>
                  <div className="mt-4 flex items-center justify-between rounded-xl bg-accent-50 px-4 py-3 ring-1 ring-inset ring-accent-200/70">
                    <span className="inline-flex items-center gap-1.5 text-xs font-semibold text-brand-800">
                      <Clock className="h-3.5 w-3.5" /> Time saved today
                    </span>
                    <span className="text-sm font-bold text-stone-900">48 min</span>
                  </div>
                </div>
              </div>
            </Reveal>
          </div>
        </div>
      </section>

      {/* ============ TESTIMONIALS ============ */}
      <section className="mx-auto max-w-7xl">
        <Reveal className="mx-auto max-w-2xl text-center">
          <span className="section-eyebrow">From readers</span>
          <h2 className="mt-5 font-display text-4xl tracking-tight text-stone-900 sm:text-5xl">
            Loved by people who hate noise.
          </h2>
        </Reveal>

        <div className="mt-14 grid gap-6 md:grid-cols-3">
          {TESTIMONIALS.map((t, i) => (
            <Reveal key={t.name} delay={i * 110}>
              <figure className="card card-hover relative flex h-full flex-col">
                <div className="flex items-center gap-1">
                  {Array.from({ length: 5 }).map((_, s) => (
                    <Star key={s} className="h-4 w-4 fill-amber-400 text-amber-400" />
                  ))}
                </div>
                <blockquote className="mt-4 flex-1 text-[15px] leading-relaxed text-stone-700">
                  &ldquo;{t.quote}&rdquo;
                </blockquote>
                <figcaption className="mt-6 flex items-center gap-3 border-t border-stone-100 pt-4">
                  <div className="flex h-10 w-10 items-center justify-center rounded-full bg-brand-100 text-xs font-bold text-brand-800 ring-1 ring-inset ring-brand-200/70">
                    {t.initials}
                  </div>
                  <div>
                    <div className="text-sm font-semibold text-stone-900">{t.name}</div>
                    <div className="text-xs text-stone-500">{t.role}</div>
                  </div>
                </figcaption>
              </figure>
            </Reveal>
          ))}
        </div>
      </section>

      {/* ============ FAQ ============ */}
      <section className="mx-auto max-w-3xl">
        <Reveal className="text-center">
          <span className="section-eyebrow">Good to know</span>
          <h2 className="mt-5 font-display text-4xl tracking-tight text-stone-900 sm:text-5xl">
            Questions, answered.
          </h2>
        </Reveal>

        <Reveal delay={120}>
          <div className="mt-10 space-y-3">
            {FAQS.map((faq, i) => (
              <FaqItem
                key={faq.q}
                q={faq.q}
                a={faq.a}
                open={openFaq === i}
                onToggle={() => setOpenFaq(openFaq === i ? null : i)}
              />
            ))}
          </div>
        </Reveal>
      </section>

      {/* ============ CTA ============ */}
      <section className="mx-auto max-w-7xl">
        <Reveal>
          <div className="relative overflow-hidden rounded-[1.75rem] border border-brand-100 bg-gradient-to-br from-brand-50 via-white to-accent-50/50 px-8 py-16 text-center sm:px-16">
            <div className="pointer-events-none absolute inset-0">
              <div className="absolute -left-20 -top-20 h-64 w-64 rounded-full bg-accent-200/30 blur-3xl" />
              <div className="absolute -bottom-24 -right-16 h-72 w-72 rounded-full bg-brand-100/60 blur-3xl" />
            </div>

            <div className="relative">
              <span className="section-eyebrow">
                <Zap className="h-3.5 w-3.5" /> Get started today
              </span>
              <h2 className="mx-auto mt-6 max-w-2xl font-display text-4xl leading-[1.05] tracking-tight text-stone-900 sm:text-5xl">
                Ready to catch up in minutes?
              </h2>
              <p className="mx-auto mt-5 max-w-xl text-base leading-relaxed text-stone-600">
                Join readers who get their news the easy way. Free to start, no card required.
              </p>
              <div className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
                {isAuthenticated ? (
                  <Link to="/news" className="btn-primary px-7 py-3.5 text-base">
                    Open my feed <ArrowRight className="h-5 w-5" />
                  </Link>
                ) : (
                  <>
                    <Link to="/register" className="btn-primary px-7 py-3.5 text-base">
                      Get your free brief <ArrowRight className="h-5 w-5" />
                    </Link>
                    <Link to="/login" className="btn-secondary px-7 py-3.5 text-base">
                      Sign in
                    </Link>
                  </>
                )}
              </div>
            </div>
          </div>
        </Reveal>
      </section>

      {/* ============ FOOTER ============ */}
      <footer className="-mx-4 border-t border-stone-200/80 bg-white/40 sm:-mx-6 lg:-mx-8">
        <div className="mx-auto max-w-7xl px-4 py-14 sm:px-6 lg:px-8">
          <div className="grid gap-10 md:grid-cols-4">
            <div className="md:col-span-1">
              <Link to="/" className="inline-flex items-center gap-2.5">
                <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-brand-700 text-accent-300">
                  <Newspaper className="h-[1.1rem] w-[1.1rem]" />
                </span>
                <span className="font-display text-[1.6rem] leading-none tracking-tight text-stone-900">AI Pulse</span>
              </Link>
              <p className="mt-4 max-w-xs text-sm leading-relaxed text-stone-600">
                Your personal news brief — the stories you care about, without the noise.
              </p>
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-[0.14em] text-stone-900">Product</h4>
              <ul className="mt-4 space-y-2.5 text-sm text-stone-600">
                <li><Link to="/news" className="transition-colors hover:text-brand-700">My feed</Link></li>
                <li><Link to="/settings" className="transition-colors hover:text-brand-700">Settings</Link></li>
                <li><Link to="/login" className="transition-colors hover:text-brand-700">Sign in</Link></li>
              </ul>
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-[0.14em] text-stone-900">Company</h4>
              <ul className="mt-4 space-y-2.5 text-sm text-stone-600">
                <li><span className="text-stone-400">About (coming soon)</span></li>
                <li><span className="text-stone-400">Blog (coming soon)</span></li>
                <li><span className="text-stone-400">Contact (coming soon)</span></li>
              </ul>
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-[0.14em] text-stone-900">Legal</h4>
              <ul className="mt-4 space-y-2.5 text-sm text-stone-600">
                <li><span className="text-stone-400">Privacy (coming soon)</span></li>
                <li><span className="text-stone-400">Terms (coming soon)</span></li>
                <li>
                  <a
                    href="https://github.com"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1.5 transition-colors hover:text-brand-700"
                  >
                    <Users className="h-4 w-4" /> Open source
                  </a>
                </li>
              </ul>
            </div>
          </div>

          <div className="mt-12 flex flex-col items-center justify-between gap-4 border-t border-stone-200 pt-8 sm:flex-row">
            <p className="text-sm text-stone-500">© 2026 AI Pulse. All rights reserved.</p>
            <p className="inline-flex items-center gap-1.5 text-sm text-stone-500">
              Made with <Heart className="h-3.5 w-3.5 fill-brand-500 text-brand-500" /> for quiet mornings
            </p>
          </div>
        </div>
      </footer>
    </div>
  );
}
