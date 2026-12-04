import Link from "next/link";

export default function MissingPage() {
  return <div className="shell page-space"><div className="panel stack">
    <h1>صفحه پیدا نشد</h1><div><Link className="button" href="/">بازگشت به خانه</Link></div>
  </div></div>;
}
