export function backendApi() {
  const defaultUrl = process.env.NODE_ENV === "development"
    ? "http://127.0.0.1:8000/api/v1"
    : "https://api.woodzyhome.ir/api/v1";
  return (process.env.INTERNAL_API_URL || defaultUrl).replace(/\/+$/, "");
}
