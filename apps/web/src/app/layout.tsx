import type { Metadata } from "next";
import { Inter, Noto_Nastaliq_Urdu, Nunito } from "next/font/google";
import type { ReactNode } from "react";

import { AuthBootstrap } from "@/components/auth/auth-bootstrap";
import { ThemeBootstrap } from "@/components/theme/theme-bootstrap";
import "./globals.css";

const nunito = Nunito({
  subsets: ["latin"],
  weight: ["600", "700", "800", "900"],
  variable: "--font-nunito",
  display: "swap",
});

const inter = Inter({
  subsets: ["latin"],
  weight: ["400", "500", "600", "700"],
  variable: "--font-inter",
  display: "swap",
});

const notoNastaliqUrdu = Noto_Nastaliq_Urdu({
  subsets: ["arabic"],
  weight: ["400", "600", "700"],
  variable: "--font-urdu",
  display: "swap",
});

export const metadata: Metadata = {
  title: "SmartStudy AI — Learn Smart. Play More. Achieve More.",
  description:
    "Your colorful, AI-powered educational companion for Class 9 and Class 10 (Matric) students in Punjab, Pakistan. Digital textbooks, board exam papers, Zuno AI Tutor, smart study planner, FunZone, and Brain Blast quizzes.",
};

const THEME_INIT_SCRIPT = `(function(){try{var m=localStorage.getItem('smartstudy_theme_mode');if(m!=='light'&&m!=='dark'&&m!=='colorful'){m='colorful';}document.documentElement.setAttribute('data-theme',m);if(m==='dark'){document.documentElement.classList.add('dark');}else{document.documentElement.classList.remove('dark');}}catch(e){}})();`;

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html
      lang="en"
      data-theme="colorful"
      suppressHydrationWarning
      className={`${nunito.variable} ${inter.variable} ${notoNastaliqUrdu.variable}`}
    >
      <head>
        <script dangerouslySetInnerHTML={{ __html: THEME_INIT_SCRIPT }} />
      </head>
      <body className="min-h-screen font-sans text-brand-ink">
        <ThemeBootstrap />
        <AuthBootstrap />
        {children}
      </body>
    </html>
  );
}
