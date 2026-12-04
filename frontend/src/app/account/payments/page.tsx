import { PrivatePage, privateMetadata } from "../../../components/private-page";
import { PaymentsScreen } from "../../../features/account";

export const metadata = privateMetadata("تاریخچهٔ پرداخت");

export default function Page() {
  return <PrivatePage title="تاریخچهٔ پرداخت"><PaymentsScreen /></PrivatePage>;
}
