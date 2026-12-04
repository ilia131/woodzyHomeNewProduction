import { PrivatePage, privateMetadata } from "../../../components/private-page";
import { OrderScreen } from "../../../features/shopping";

export const metadata = privateMetadata("جزئیات سفارش");

export default async function Page({ params }: { params: Promise<{ number: string }> }) {
  return <PrivatePage title="جزئیات سفارش"><OrderScreen number={(await params).number} /></PrivatePage>;
}
