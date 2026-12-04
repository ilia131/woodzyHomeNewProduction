import { PrivatePage, privateMetadata } from "../../components/private-page";
import { OrdersScreen } from "../../features/shopping";

export const metadata = privateMetadata("سفارش‌های من");

export default function Page() {
  return <PrivatePage title="سفارش‌های من"><OrdersScreen /></PrivatePage>;
}
