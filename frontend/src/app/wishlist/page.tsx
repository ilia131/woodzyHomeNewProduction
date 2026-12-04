import { PrivatePage, privateMetadata } from "../../components/private-page";
import { WishlistScreen } from "../../features/account";

export const metadata = privateMetadata("علاقه‌مندی‌ها");

export default function Page() {
  return <PrivatePage title="علاقه‌مندی‌ها"><WishlistScreen /></PrivatePage>;
}
