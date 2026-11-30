import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Ayushman Saathi",
  description: "Your voice-first healthcare journey companion.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="en"><body>{children}</body></html>;
}
