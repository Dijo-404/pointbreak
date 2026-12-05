import type { Metadata, Viewport } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import "./globals.css";
import { Pointer } from "@/components/site/Pointer";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

export const metadata: Metadata = {
  title: "Pointbreak: where vision models break on pipe networks",
  description:
    "Find the exact difficulty where a multimodal model stops reading pipe-network images correctly. Answers come from graph reachability in code.",
};

export const viewport: Viewport = {
  themeColor: "#08090a",
  colorScheme: "dark",
};

const introScript = `(function(){var d=document.documentElement;try{if(location.pathname==="/"&&!sessionStorage.getItem("pb-intro")&&!matchMedia("(prefers-reduced-motion: reduce)").matches){d.dataset.intro="on";setTimeout(function(){if(d.dataset.intro==="on"||d.dataset.intro==="reveal")d.dataset.intro="done"},7000)}}catch(e){}})()`;

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      suppressHydrationWarning
      className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`}
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: introScript }} />
      </head>
      <body className="min-h-full flex flex-col">
        {children}
        <Pointer />
      </body>
    </html>
  );
}
