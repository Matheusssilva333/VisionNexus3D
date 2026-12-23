import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule, CurrencyPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { CartService } from '../../services/cart.service';
import { BrasiliaRegion, CepValidationResult, OrderRecord } from '../../models';

@Component({
  selector: 'app-checkout',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, CurrencyPipe],
  templateUrl: './checkout.html',
})
export class CheckoutPage implements OnInit {
  private readonly api = inject(ApiService);
  readonly cart = inject(CartService);

  readonly regions = signal<BrasiliaRegion[]>([]);
  readonly cepStatus = signal<CepValidationResult | null>(null);
  readonly checkingCep = signal(false);
  readonly submitting = signal(false);
  readonly error = signal<string | null>(null);
  readonly completedOrder = signal<OrderRecord | null>(null);

  customerName = '';
  customerEmail = '';
  customerPhone = '';
  cep = '';
  regionId = 'plano-piloto';
  addressLine = '';
  complement = '';
  paymentMethod = 'Pix';
  notes = '';

  readonly selectedRegion = computed(() =>
    this.regions().find((r) => r.id === this.regionId) ?? null
  );

  readonly shippingFee = computed(() => this.selectedRegion()?.fee ?? 0);

  readonly discount = computed(() =>
    this.paymentMethod === 'Pix'
      ? Number((this.cart.subtotal() * 0.05).toFixed(2))
      : 0
  );

  readonly finalTotal = computed(() =>
    Number((this.cart.subtotal() - this.discount() + this.shippingFee()).toFixed(2))
  );

  ngOnInit(): void {
    this.api.getRegions().subscribe({
      next: (res) => this.regions.set(res.regions),
    });
  }

  onCepBlur(): void {
    const digits = this.cep.replace(/\D/g, '');
    if (digits.length === 8) {
      this.checkCep();
    }
  }

  checkCep(): void {
    this.checkingCep.set(true);
    this.error.set(null);
    this.api.validateCep(this.cep).subscribe({
      next: (res) => {
        this.cepStatus.set(res);
        if (res.cep) this.cep = res.cep;
        if (res.region) this.regionId = res.region.id;
        this.checkingCep.set(false);
      },
      error: (err) => {
        const body = err?.error;
        this.cepStatus.set({
          valid: false,
          is_df: false,
          cep: body?.cep,
          message: body?.message ?? 'CEP inválido ou fora de Brasília – DF.',
        });
        this.checkingCep.set(false);
      },
    });
  }

  submitOrder(): void {
    this.error.set(null);

    if (this.cart.items().length === 0) {
      this.error.set('Seu carrinho está vazio.');
      return;
    }

    if (!this.customerName.trim() || !this.customerEmail.trim() || !this.customerPhone.trim()) {
      this.error.set('Preencha nome, e-mail e WhatsApp.');
      return;
    }

    if (this.regionId !== 'retirada' && !this.addressLine.trim()) {
      this.error.set('Informe o endereço completo em Brasília para entrega.');
      return;
    }

    this.submitting.set(true);
    this.api
      .createOrder({
        customer_name: this.customerName.trim(),
        customer_email: this.customerEmail.trim(),
        customer_phone: this.customerPhone.trim(),
        cep: this.cep.trim(),
        region_id: this.regionId,
        address_line: this.addressLine.trim(),
        complement: this.complement.trim(),
        payment_method: this.paymentMethod,
        notes: this.notes.trim(),
        items: this.cart.items().map((item) => ({
          product_id: item.product.id,
          color: item.color.name,
          quantity: item.quantity,
        })),
      })
      .subscribe({
        next: (order) => {
          this.completedOrder.set(order);
          this.cart.clear();
          this.submitting.set(false);
        },
        error: (err) => {
          this.error.set(err?.error?.error ?? 'Não foi possível finalizar o pedido.');
          this.submitting.set(false);
        },
      });
  }
}
