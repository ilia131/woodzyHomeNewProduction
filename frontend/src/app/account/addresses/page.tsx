import { PrivatePage, privateMetadata } from "../../../components/private-page";
import { AddressesScreen } from "../../../features/account";

export const metadata = privateMetadata("نشانی‌های من");

export default async function Page({ searchParams }: { searchParams: Promise<{ next?: string }> }) {
  const next = (await searchParams).next === "/checkout" ? "/checkout" : undefined;
  return <PrivatePage title="نشانی‌های من"><AddressesScreen next={next} /></PrivatePage>;
}
