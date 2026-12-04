import { PrivatePage, privateMetadata } from "../../components/private-page";
import { CartScreen } from "../../features/shopping";

export const metadata = privateMetadata("سبد خرید");

export default function Page() {
  return <PrivatePage title="سبد خرید"><CartScreen /></PrivatePage>;
}
