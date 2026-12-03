import type { Metadata } from "next";
import type { ReactNode } from "react";
import "@fontsource-variable/vazirmatn";
import "./globals.css";
import { DirectionProvider } from "@/components/ui/direction";
import { UnreadProvider } from "@/components/unread-provider";
import { AuthProvider } from "@/lib/auth";
import { SplashScreen } from "@/components/splash-screen";

export const metadata: Metadata = {
  title: "رنتال",
  description: "اجاره ساعتی و روزانه خودرو و دوچرخه",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="fa" dir="rtl">
      <body>
        <SplashScreen />
        <DirectionProvider direction="rtl">
          <AuthProvider>
            <UnreadProvider>{children}</UnreadProvider>
          </AuthProvider>
        </DirectionProvider>
      </body>
    </html>
  );
}