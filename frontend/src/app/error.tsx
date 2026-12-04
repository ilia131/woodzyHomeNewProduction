"use client";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return <div className="shell page-space"><div className="panel stack">
    <h1>ارتباط با فروشگاه برقرار نشد</h1>
    <div><button className="button" onClick={reset}>تلاش دوباره</button></div>
  </div></div>;
}
