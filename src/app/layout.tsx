import type { Metadata } from "next";
import { Anton, IBM_Plex_Mono, Inter, Inter_Tight, Newsreader, Sniglet } from "next/font/google";
import "./globals.css";

const anton = Anton({ variable: "--font-anton", subsets: ["latin"], weight: "400" });
const inter = Inter({ variable: "--font-inter", subsets: ["latin"] });
// Olline (the requested look) is a paid font; Inter Tight is the closest free match.
const grotesk = Inter_Tight({ variable: "--font-grotesk", subsets: ["latin"], weight: ["500", "700", "800"] });
const plexMono = IBM_Plex_Mono({ variable: "--font-plex-mono", subsets: ["latin"], weight: ["400", "500"] });
const newsreader = Newsreader({
  variable: "--font-newsreader",
  subsets: ["latin"],
  style: ["italic"],
  weight: ["400", "500"],
});
// Sniglet is used only for the client's original request text in the workspace.
const sniglet = Sniglet({ variable: "--font-sniglet", subsets: ["latin"], weight: ["400", "800"] });

export const metadata: Metadata = {
  title: "BriefReady",
  description: "Turn a vague client message into what was actually agreed, and what to ask next.",
};

export default function RootLayout({ children }: LayoutProps<"/">) {
  return (
    <html
      lang="en"
      className={`${anton.variable} ${inter.variable} ${grotesk.variable} ${plexMono.variable} ${newsreader.variable} ${sniglet.variable}`}
    >
      <body>{children}</body>
    </html>
  );
}
