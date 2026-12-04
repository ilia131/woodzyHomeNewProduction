import { PrivatePage, privateMetadata } from "../../../components/private-page";
import { EmailVerificationScreen } from "../../../features/account";

export const metadata = privateMetadata("تأیید ایمیل");

export default async function Page({ searchParams }: { searchParams: Promise<{ token?: string }> }) {
  const token = (await searchParams).token;
  return <PrivatePage title="تأیید ایمیل"><EmailVerificationScreen token={typeof token === "string" ? token : ""} /></PrivatePage>;
}
