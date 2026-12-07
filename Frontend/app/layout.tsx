import type { Metadata } from "next";
import "../globals.css";

export const metadata: Metadata = {
  title: "Awaaz — Your Intelligence Workspace",
  description: "Business intelligence and AI workspace.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body>{children}</body>
    </html>
  );
}
