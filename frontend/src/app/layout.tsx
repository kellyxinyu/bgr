import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Board Game Rule Assistant",
  description: "AI-powered board game rules lookup — ask any question about your game's rules",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen bg-surface">
        {children}
      </body>
    </html>
  );
}
