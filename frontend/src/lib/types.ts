export type Page<T> = { count: number; next: string | null; previous: string | null; results: T[] };
export type Category = { id: number; name: string; slug: string; parent: number | null; description: string; image: string | null };
export type Variant = {
  id: number; sku: string; size: string; color: string; material: string; unit_price: number; available: number;
  weight_grams: number; length_cm: number; width_cm: number; height_cm: number;
};
export type Product = {
  name: string; slug: string; sku: string; category: string; brand: string; short_description: string;
  description: string; base_price: number; discount_price: number | null; featured: boolean; variants: Variant[];
  images: Array<{ image: string; alt: string; main: boolean; variant: number | null }>;
  specifications: Array<{ name: string; value: string }>;
};
export type ProductCard = Pick<Product, "name" | "slug" | "brand" | "base_price"> & {
  variants: Array<Pick<Variant, "unit_price" | "available">>;
  images: Array<Pick<Product["images"][number], "image" | "alt">>;
};
export type Review = { author: string; rating: number; body: string; created_at: string };
export type Article = {
  slug: string; title: string; summary: string; author: string; topic: string; tags: string[];
  image: string | null; published_at: string; updated_at: string; body?: string; related?: Article[];
};
export type ContentPage = { slug: string; title: string; body: string; updated_at: string };
export type Section = {
  id: number; kind: string; title: string; body: string; image: string | null; link: string; link_label: string;
  products: ProductCard[]; categories: Category[];
};
export type Profile = { phone: string; name: string; email: string; email_verified: boolean };
export type Address = {
  id: number; recipient: string; phone: string; province: string; city: string; postal_code: string; line: string;
};
export type CartLine = { variant: number; name: string; slug: string; sku: string; quantity: number; unit_price: number };
export type Cart = { lines: CartLine[]; subtotal: number; discount: number; total: number; coupon: string };
export type Quote = { code: string; name: string; amount: number | null; estimated_days: number };
export type Provider = { code: string; name: string; kind: string };
export type Payment = { reference: string; order: string; amount: number; status: string; status_label: string;
  checkout_url: string; verified_at: string | null };
export type Order = {
  number: string; status: string; status_label: string; subtotal: number; discount: number; shipping_cost: number;
  total: number; created_at: string; expires_at: string; shipping_address: Omit<Address, "id">;
  lines: Array<{ quantity: number; unit_price: number; product_snapshot: { name: string; slug: string };
    variant_snapshot: { sku: string; material: string; size: string; color: string } }>;
  shipment: { method_name: string; status: string; status_label: string; tracking_number: string; estimated_days: number;
    events: Array<{ status: string; status_label: string; created_at: string }> } | null;
};
