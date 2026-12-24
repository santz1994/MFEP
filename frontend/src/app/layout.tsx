import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "SPK MFEP — Pemilihan Kafe Terbaik Purwakarta",
  description:
    "Aplikasi Sistem Pendukung Keputusan berbasis metode Multi-Factor Evaluation Process (MFEP) murni untuk pemilihan kafe terbaik di Purwakarta.",
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="id">
      <body className="font-sans antialiased">{children}</body>
    </html>
  );
}
