import type { Metadata } from "next";
import { Archivo, Inter, Geist_Mono } from "next/font/google";
import { BuildProvider } from "@/components/build-provider";
import { LiveChat } from "@/components/live-chat";
import { SiteFooter } from "@/components/site-footer";
import { SiteHeader } from "@/components/site-header";
import "./globals.css";

const archivo = Archivo({
  variable: "--font-archivo",
  subsets: ["latin"],
  weight: ["700", "800", "900"],
  style: ["normal", "italic"],
});

const inter = Inter({
  variable: "--font-inter",
  subsets: ["latin"],
  weight: ["400", "500", "600", "700", "800"],
});

const geistMono = Geist_Mono({
  variable: "--font-geist-mono",
  subsets: ["latin"],
});

export const metadata: Metadata = {
  title: {
    default: "ShopTheBuild — Performance & Build Planner",
    template: "%s · ShopTheBuild",
  },
  description:
    "Australian car mod planner. Find upgrades, see indicative power and AUD prices, and build a parts list before you buy.",
};

// Interactive garage/chat providers and searchParams-driven catalog need request-time work.
export const instant = false;

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en-AU"
      className={`${archivo.variable} ${inter.variable} ${geistMono.variable} h-full`}
    >
      <body className="min-h-full flex flex-col bg-ink text-foreground">
        <BuildProvider>
          <SiteHeader />
          <main className="flex-1">{children}</main>
          <SiteFooter />
          <LiveChat />
        </BuildProvider>
      </body>
    </html>
  );
}
