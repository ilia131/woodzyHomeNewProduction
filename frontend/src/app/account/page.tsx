import { PrivatePage, privateMetadata } from "../../components/private-page";
import { AccountScreen } from "../../features/account";

export const metadata = privateMetadata("حساب کاربری");

export default function Page() {
  return <PrivatePage title="حساب کاربری"><AccountScreen /></PrivatePage>;
}
