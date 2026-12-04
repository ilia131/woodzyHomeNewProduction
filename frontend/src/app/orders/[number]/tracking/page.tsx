import { PrivatePage, privateMetadata } from "../../../../components/private-page";
import { OrderScreen } from "../../../../features/shopping";

export const metadata = privateMetadata("پیگیری سفارش");

export default async function Page({ params }: { params: Promise<{ number: string }> }) {
  return <PrivatePage title="پیگیری سفارش"><OrderScreen number={(await params).number} trackingOnly /></PrivatePage>;
}
