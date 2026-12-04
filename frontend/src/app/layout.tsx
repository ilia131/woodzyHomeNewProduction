import type { Metadata } from "next";
import { Vazirmatn } from "next/font/google";
import { Footer, Header } from "../components/shop";
import "./globals.css";

const vazirmatn = Vazirmatn({
  subsets: ["arabic"],
  weight: "variable",
  preload: true,
  display: "swap",
});

export const metadata: Metadata = {
  title: { default: "خانه اکسوریا", template: "%s | خانه اکسوریا" },
  description: "فروشگاه مبلمان و لوازم خانه",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return <html lang="fa" dir="rtl"><body className={vazirmatn.className}>
    <Header /><main className="site-main">{children}</main><Footer />
  </body></html>;
}
