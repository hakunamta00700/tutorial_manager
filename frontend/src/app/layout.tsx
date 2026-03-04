import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "Tutorial Manager",
  description: "Korean-level tutorial SaaS",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="ko">
      <body className="bg-slate-50 text-slate-900">
        <div className="mx-auto flex max-w-5xl flex-col gap-6 px-6 py-8">
          <header className="flex items-center justify-between">
            <Link href="/" className="text-xl font-bold">
              Tutorial Manager
            </Link>
            <nav className="flex gap-3 text-sm">
              <Link href="/">강좌</Link>
              <Link href="/admin">관리자</Link>
            </nav>
          </header>
          <main>{children}</main>
        </div>
      </body>
    </html>
  );
}

