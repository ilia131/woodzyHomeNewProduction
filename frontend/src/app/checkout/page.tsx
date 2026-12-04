import { PrivatePage, privateMetadata } from "../../components/private-page";
import { CheckoutScreen } from "../../features/shopping";

export const metadata = privateMetadata("تکمیل خرید");

export default function Page() {
  return <PrivatePage title="تکمیل خرید"><CheckoutScreen /></PrivatePage>;
}
