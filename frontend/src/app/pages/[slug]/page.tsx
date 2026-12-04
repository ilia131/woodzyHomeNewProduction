import { ContentScreen, contentMetadata } from "../../../components/content-page";

import { routeSegment } from "../../../lib/store";

type Props = { params: Promise<{ slug: string }> };

export async function generateMetadata({ params }: Props) {
  const slug = routeSegment((await params).slug);
  return contentMetadata(slug, `/pages/${slug}`, "راهنمای فروشگاه");
}

export default async function Page({ params }: Props) {
  const slug = routeSegment((await params).slug);
  return <ContentScreen slug={slug} path={`/pages/${slug}`} />;
}
