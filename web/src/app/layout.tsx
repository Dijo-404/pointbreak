import type { Metadata, Viewport } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import localFont from "next/font/local";
import "./globals.css";
import { CommandPalette } from "@/components/site/CommandPalette";
import { Pointer } from "@/components/site/Pointer";
import { ScrollMeter } from "@/components/site/ScrollMeter";
import { SmoothScroll } from "@/components/site/SmoothScroll";
import { buildCommands } from "@/lib/commands";
import { getUser } from "@/lib/supabase/server";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });
const geistPixel = localFont({
  src: "./fonts/GeistPixel-Square.woff2",
  variable: "--font-pixel",
  display: "swap",
});

export const metadata: Metadata = {
  title: "Pointbreak: where vision models break on pipe networks",
  description:
    "Find the exact difficulty where a multimodal model stops reading pipe-network images correctly. Answers come from graph reachability in code.",
};

export const viewport: Viewport = {
  themeColor: "#08090a",
  colorScheme: "dark",
};

const introScript = `(function(){var d=document.documentElement;try{if(location.pathname==="/"&&!sessionStorage.getItem("pb-intro")&&!matchMedia("(prefers-reduced-motion: reduce)").matches){d.dataset.intro="on";setTimeout(function(){if(d.dataset.intro==="on"&&!d.dataset.introRun)d.dataset.intro="done"},1200)}}catch(e){}})()`;

export default async function RootLayout({ children }: LayoutProps<"/">) {
  const signedIn = Boolean(await getUser());
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`${geistSans.variable} ${geistMono.variable} ${geistPixel.variable} h-full antialiased`}
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: introScript }} />
      </head>
      <body className="min-h-full flex flex-col">
        <a
          href="#main"
          className="sr-only rounded-md bg-ink px-3 py-2 text-sm text-paper focus-visible:not-sr-only focus-visible:fixed focus-visible:left-4 focus-visible:top-4 focus-visible:z-[100]"
        >
          Skip to content
        </a>
        <SmoothScroll />
        {children}
        <Pointer />
        <ScrollMeter />
        <CommandPalette commands={buildCommands(signedIn)} />
      </body>
    </html>
  );
}
