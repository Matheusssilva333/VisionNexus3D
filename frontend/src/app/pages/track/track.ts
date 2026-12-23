import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule, CurrencyPipe, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ActivatedRoute } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { CustomQuoteRecord, OrderRecord } from '../../models';

@Component({
  selector: 'app-track',
  standalone: true,
  imports: [CommonModule, FormsModule, CurrencyPipe, DatePipe],
  templateUrl: './track.html',
})
export class TrackPage implements OnInit {
  private readonly api = inject(ApiService);
  private readonly route = inject(ActivatedRoute);

  code = '';
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly orderResult = signal<{ order: OrderRecord; statuses: string[] } | null>(null);
  readonly quoteResult = signal<CustomQuoteRecord | null>(null);

  ngOnInit(): void {
    const queryCode = this.route.snapshot.queryParamMap.get('code');
    if (queryCode) {
      this.code = queryCode;
      this.lookup();
    }
  }

  useDemo(): void {
    this.code = 'VN-2026-DEMO';
    this.lookup();
  }

  lookup(): void {
    const clean = this.code.trim().toUpperCase();
    if (!clean) {
      this.error.set('Informe um código de pedido (VN-...) ou orçamento (COT-...).');
      return;
    }

    this.loading.set(true);
    this.error.set(null);
    this.orderResult.set(null);
    this.quoteResult.set(null);

    if (clean.startsWith('COT')) {
      this.api.trackQuote(clean).subscribe({
        next: (res) => {
          this.quoteResult.set(res.quote);
          this.loading.set(false);
        },
        error: (err) => {
          this.error.set(err?.error?.error ?? 'Orçamento não encontrado.');
          this.loading.set(false);
        },
      });
    } else {
      this.api.trackOrder(clean).subscribe({
        next: (res) => {
          this.orderResult.set({ order: res.order, statuses: res.statuses });
          this.loading.set(false);
        },
        error: (err) => {
          this.error.set(err?.error?.error ?? 'Pedido não encontrado.');
          this.loading.set(false);
        },
      });
    }
  }
}
