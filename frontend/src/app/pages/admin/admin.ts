import { Component, inject, signal } from '@angular/core';
import { CommonModule, CurrencyPipe, DatePipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { ApiService } from '../../services/api.service';
import { AdminOverview } from '../../models';

@Component({
  selector: 'app-admin',
  standalone: true,
  imports: [CommonModule, FormsModule, CurrencyPipe, DatePipe],
  templateUrl: './admin.html',
})
export class AdminPage {
  private readonly api = inject(ApiService);

  pin = '';
  readonly unlockedPin = signal<string | null>(null);
  readonly overview = signal<AdminOverview | null>(null);
  readonly loading = signal(false);
  readonly error = signal<string | null>(null);
  readonly tab = signal<'orders' | 'quotes'>('orders');

  readonly quoteStatuses = [
    'Em Análise Técnica',
    'Orçamento Enviado',
    'Aprovado para Impressão',
    'Concluído',
    'Recusado',
  ];

  login(): void {
    const clean = this.pin.trim();
    if (!clean) return;
    this.loading.set(true);
    this.error.set(null);
    this.api.getAdminOverview(clean).subscribe({
      next: (data) => {
        this.unlockedPin.set(clean);
        this.overview.set(data);
        this.loading.set(false);
      },
      error: (err) => {
        this.error.set(err?.error?.error ?? 'PIN inválido.');
        this.loading.set(false);
      },
    });
  }

  refresh(): void {
    const p = this.unlockedPin();
    if (!p) return;
    this.api.getAdminOverview(p).subscribe({
      next: (data) => this.overview.set(data),
    });
  }

  changeOrderStatus(orderCode: string, status: string): void {
    const p = this.unlockedPin();
    if (!p) return;
    this.api.updateOrderStatus(p, orderCode, status).subscribe({
      next: () => this.refresh(),
    });
  }

  changeQuoteStatus(quoteCode: string, status: string): void {
    const p = this.unlockedPin();
    if (!p) return;
    this.api.updateQuoteStatus(p, quoteCode, status).subscribe({
      next: () => this.refresh(),
    });
  }

  logout(): void {
    this.unlockedPin.set(null);
    this.overview.set(null);
    this.pin = '';
  }
}
