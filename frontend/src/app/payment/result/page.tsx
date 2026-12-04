import { PrivatePage, privateMetadata } from "../../../components/private-page";
import { PaymentResult } from "../../../features/shopping";

export const metadata = privateMetadata("نتیجهٔ پرداخت");

export default async function Page({ searchParams }: { searchParams: Promise<{ reference?: string }> }) {
  const id = (await searchParams).reference;
  const valid = typeof id === "string" && /^[a-f0-9-]{36}$/i.test(id);
  return <PrivatePage title="نتیجهٔ پرداخت">{valid ? <PaymentResult reference={id} />
    : <p className="empty">پرداختی برای نمایش پیدا نشد.</p>}</PrivatePage>;
}
