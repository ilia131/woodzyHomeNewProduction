import { ContentScreen, contentMetadata } from "../../components/content-page";
import { resolveMissing } from "../../lib/seo";

import { routeSegment } from "../../lib/store";

const pages: Record<string, string> = {
  about: "دربارهٔ ما", contact: "تماس با ما", faq: "پرسش‌های متداول",
  "shipping-policy": "شرایط ارسال", "return-policy": "رویهٔ بازگشت",
  "privacy-policy": "حریم خصوصی", terms: "شرایط استفاده",
};

type Props = { params: Promise<{ path: string[] }> };

export async function generateMetadata({ params }: Props) {
  const parts = (await params).path.map(routeSegment);
  if (parts.length === 1 && Object.hasOwn(pages, parts[0])) {
    return contentMetadata(parts[0], `/${parts[0]}`, pages[parts[0]]);
  }
  return { title: "صفحهٔ فروشگاه", robots: { index: false, follow: true } };
}

export default async function Page({ params }: Props) {
  const parts = (await params).path.map(routeSegment);
  const path = `/${parts.join("/")}`;
  if (parts.length === 1 && Object.hasOwn(pages, parts[0])) {
    return <ContentScreen slug={parts[0]} path={path} fallback={pages[parts[0]]} />;
  }
  return resolveMissing(path);
}
