import { PrivatePage, privateMetadata } from "../../../components/private-page";
import { AuthScreen } from "../../../features/account";
import { localPath } from "../../../lib/store";

export const metadata = privateMetadata("بازیابی گذرواژه");

export default async function Page({ searchParams }: { searchParams: Promise<{ next?: string; uid?: string; token?: string }> }) {
  const query = await searchParams;
  const next = localPath(typeof query.next === "string" ? query.next : undefined) ?? "/account";
  return <PrivatePage title="بازیابی گذرواژه"><AuthScreen mode="recover" next={next}
    uid={typeof query.uid === "string" ? query.uid : undefined} token={typeof query.token === "string" ? query.token : undefined} /></PrivatePage>;
}
