import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Awaaz — Your context. Your intelligence.",
  description: "A personal AI workspace that turns context into clarity and next steps."
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
