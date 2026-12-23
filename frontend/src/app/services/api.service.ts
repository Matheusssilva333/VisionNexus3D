import { Injectable, inject } from '@angular/core';
import { HttpClient, HttpHeaders, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import {
  AdminOverview,
  CepValidationResult,
  CustomQuoteRecord,
  OrderItemPayload,
  OrderRecord,
  Product,
  ProductsResponse,
  RegionsResponse,
} from '../models';

@Injectable({ providedIn: 'root' })
export class ApiService {
  private readonly http = inject(HttpClient);
  private readonly base = '/api';

  getRegions(): Observable<RegionsResponse> {
    return this.http.get<RegionsResponse>(`${this.base}/regions`);
  }

  getProducts(filters?: {
    category?: string;
    material?: string;
    q?: string;
    sort?: string;
    featured?: boolean;
  }): Observable<ProductsResponse> {
    let params = new HttpParams();
    if (filters?.category && filters.category !== 'Todos') {
      params = params.set('category', filters.category);
    }
    if (filters?.material && filters.material !== 'Todos') {
      params = params.set('material', filters.material);
    }
    if (filters?.q?.trim()) {
      params = params.set('q', filters.q.trim());
    }
    if (filters?.sort) {
      params = params.set('sort', filters.sort);
    }
    if (filters?.featured) {
      params = params.set('featured', '1');
    }
    return this.http.get<ProductsResponse>(`${this.base}/products`, { params });
  }

  getProduct(slugOrId: string | number): Observable<Product> {
    return this.http.get<Product>(`${this.base}/products/${slugOrId}`);
  }

  validateCep(cep: string): Observable<CepValidationResult> {
    return this.http.post<CepValidationResult>(`${this.base}/cep/validate`, { cep });
  }

  createOrder(payload: {
    customer_name: string;
    customer_email: string;
    customer_phone: string;
    cep: string;
    region_id: string;
    address_line: string;
    complement?: string;
    payment_method: string;
    notes?: string;
    items: OrderItemPayload[];
  }): Observable<OrderRecord> {
    return this.http.post<OrderRecord>(`${this.base}/orders`, payload);
  }

  trackOrder(code: string): Observable<{ type: 'order'; order: OrderRecord; statuses: string[] }> {
    return this.http.get<{ type: 'order'; order: OrderRecord; statuses: string[] }>(
      `${this.base}/orders/${encodeURIComponent(code.trim().toUpperCase())}`
    );
  }

  estimateQuote(payload: {
    dim_x: number;
    dim_y: number;
    dim_z: number;
    material: string;
    infill_pct: number;
    quantity: number;
  }): Observable<{ estimated_price: number; estimated_hours: number; material: string; note: string }> {
    return this.http.post<{
      estimated_price: number;
      estimated_hours: number;
      material: string;
      note: string;
    }>(`${this.base}/custom-quotes/estimate`, payload);
  }

  createQuote(payload: {
    customer_name: string;
    customer_email: string;
    customer_phone: string;
    region_id: string;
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
  }): Observable<CustomQuoteRecord> {
    return this.http.post<CustomQuoteRecord>(`${this.base}/custom-quotes`, payload);
  }

  trackQuote(code: string): Observable<{ type: 'quote'; quote: CustomQuoteRecord }> {
    return this.http.get<{ type: 'quote'; quote: CustomQuoteRecord }>(
      `${this.base}/custom-quotes/${encodeURIComponent(code.trim().toUpperCase())}`
    );
  }

  getAdminOverview(pin: string): Observable<AdminOverview> {
    const headers = new HttpHeaders({ 'X-Admin-Pin': pin });
    return this.http.get<AdminOverview>(`${this.base}/admin/overview`, { headers });
  }

  updateOrderStatus(pin: string, orderCode: string, status: string): Observable<OrderRecord> {
    const headers = new HttpHeaders({ 'X-Admin-Pin': pin });
    return this.http.patch<OrderRecord>(
      `${this.base}/admin/orders/${encodeURIComponent(orderCode)}/status`,
      { status },
      { headers }
    );
  }

  updateQuoteStatus(pin: string, quoteCode: string, status: string): Observable<CustomQuoteRecord> {
    const headers = new HttpHeaders({ 'X-Admin-Pin': pin });
    return this.http.patch<CustomQuoteRecord>(
      `${this.base}/admin/quotes/${encodeURIComponent(quoteCode)}/status`,
      { status },
      { headers }
    );
  }
}
