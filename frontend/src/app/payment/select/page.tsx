import { PrivatePage, privateMetadata } from "../../../components/private-page";
import { PaymentSelection } from "../../../features/shopping";

export const metadata = privateMetadata("انتخاب روش پرداخت");

export default async function Page({ searchParams }: { searchParams: Promise<{ order?: string }> }) {
  const id = (await searchParams).order;
  const valid = typeof id === "string" && /^[a-f0-9-]{36}$/i.test(id);
  return <PrivatePage title="انتخاب روش پرداخت">{valid ? <PaymentSelection orderNumber={id} />
    : <p className="empty">شمارهٔ سفارش معتبر نیست.</p>}</PrivatePage>;
}
