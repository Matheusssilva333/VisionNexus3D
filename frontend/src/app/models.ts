export interface ProductColor {
  name: string;
  hex: string;
}

export interface Product {
  id: number;
  slug: string;
  name: string;
  category: string;
  material: string;
  tech: string;
  price: number;
  compare_at_price: number | null;
  short_desc: string;
  full_desc: string;
  image_url: string;
  dimensions: string;
  weight_g: number;
  layer_height: string;
  infill: string;
  lead_time_days: number;
  stock: number;
  featured: boolean;
  colors: ProductColor[];
  tags: string[];
  created_at: string;
}

export interface ProductsResponse {
  products: Product[];
  total: number;
  categories: string[];
  materials: string[];
}

export interface BrasiliaRegion {
  id: string;
  name: string;
  zone: string;
  fee: number;
  eta: string;
}

export interface MaterialOption {
  code: string;
  label: string;
  rate_per_cm3: number;
}

export interface RegionsResponse {
  city: string;
  restriction: string;
  cep_ranges: string[];
  regions: BrasiliaRegion[];
  materials: MaterialOption[];
  order_statuses: string[];
}

export interface CepValidationResult {
  valid: boolean;
  is_df: boolean;
  cep?: string;
  region?: BrasiliaRegion;
  message: string;
}

export interface CartItem {
  product: Product;
  color: ProductColor;
  quantity: number;
}

export interface OrderItemPayload {
  product_id: number;
  color: string;
  quantity: number;
}

export interface OrderItemRecord {
  product_id: number;
  slug: string;
  name: string;
  image_url?: string;
  material?: string;
  color: string;
  quantity: number;
  unit_price: number;
  line_total: number;
}

export interface OrderRecord {
  id: number;
  order_code: string;
  customer_name: string;
  customer_email: string;
  customer_phone: string;
  cep: string;
  region_id: string;
  region_name: string;
  address_line: string;
  complement?: string;
  payment_method: string;
  notes?: string;
  items: OrderItemRecord[];
  subtotal: number;
  discount: number;
  shipping_fee: number;
  total: number;
  status: string;
  status_index: number;
  created_at: string;
  updated_at: string;
}

export interface CustomQuoteRecord {
  id: number;
  quote_code: string;
  customer_name: string;
  customer_email: string;
  customer_phone: string;
  region_id: string;
  region_name: string;
  project_title: string;
  description: string;
  file_name?: string | null;
  file_size_kb?: number | null;
  material: string;
  color_name: string;
  infill_pct: number;
  dim_x: number;
  dim_y: number;
  dim_z: number;
  quantity: number;
  estimated_price: number;
  estimated_hours: number;
  status: string;
  created_at: string;
}

export interface AdminOverview {
  stats: {
    total_orders: number;
    active_orders: number;
    total_quotes: number;
    total_revenue: number;
  };
  orders: OrderRecord[];
  quotes: CustomQuoteRecord[];
  statuses: string[];
}
