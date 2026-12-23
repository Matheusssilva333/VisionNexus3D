import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule, CurrencyPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { BrasiliaRegion, CustomQuoteRecord, MaterialOption } from '../../models';

@Component({
  selector: 'app-custom-quote',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, CurrencyPipe],
  templateUrl: './custom-quote.html',
})
export class CustomQuotePage implements OnInit {
  private readonly api = inject(ApiService);

  readonly regions = signal<BrasiliaRegion[]>([]);
  readonly materials = signal<MaterialOption[]>([]);

  customerName = '';
  customerEmail = '';
  customerPhone = '';
  regionId = 'plano-piloto';
  projectTitle = '';
  description = '';
  material = 'PLA+';
  colorName = 'Preto Fosco';
  infillPct = 25;
  dimX = 110;
  dimY = 90;
  dimZ = 65;
  quantity = 1;

  fileName: string | null = null;
  fileSizeKb: number | null = null;

  readonly estimate = signal<{ estimated_price: number; estimated_hours: number; note: string } | null>(null);
  readonly submitting = signal(false);
  readonly error = signal<string | null>(null);
  readonly createdQuote = signal<CustomQuoteRecord | null>(null);

  ngOnInit(): void {
    this.api.getRegions().subscribe({
      next: (res) => {
        this.regions.set(res.regions);
        this.materials.set(res.materials);
      },
    });
    this.recalculate();
  }

  onFileSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;
    this.fileName = file.name;
    this.fileSizeKb = Number((file.size / 1024).toFixed(1));
  }

  clearFile(): void {
    this.fileName = null;
    this.fileSizeKb = null;
  }

  recalculate(): void {
    this.api
      .estimateQuote({
        dim_x: Number(this.dimX) || 50,
        dim_y: Number(this.dimY) || 50,
        dim_z: Number(this.dimZ) || 50,
        material: this.material,
        infill_pct: Number(this.infillPct) || 25,
        quantity: Number(this.quantity) || 1,
      })
      .subscribe({
        next: (res) => this.estimate.set(res),
      });
  }

  submit(): void {
    this.error.set(null);
    if (
      !this.customerName.trim() ||
      !this.customerEmail.trim() ||
      !this.customerPhone.trim() ||
      !this.projectTitle.trim() ||
      !this.description.trim()
    ) {
      this.error.set('Preencha nome, e-mail, WhatsApp, título e descrição do projeto.');
      return;
    }

    this.submitting.set(true);
    this.api
      .createQuote({
        customer_name: this.customerName.trim(),
        customer_email: this.customerEmail.trim(),
        customer_phone: this.customerPhone.trim(),
        region_id: this.regionId,
        project_title: this.projectTitle.trim(),
        description: this.description.trim(),
        file_name: this.fileName,
        file_size_kb: this.fileSizeKb,
        material: this.material,
        color_name: this.colorName,
        infill_pct: Number(this.infillPct),
        dim_x: Number(this.dimX),
        dim_y: Number(this.dimY),
        dim_z: Number(this.dimZ),
        quantity: Number(this.quantity),
      })
      .subscribe({
        next: (quote) => {
          this.createdQuote.set(quote);
          this.submitting.set(false);
        },
        error: (err) => {
          this.error.set(err?.error?.error ?? 'Erro ao registrar solicitação de orçamento.');
          this.submitting.set(false);
        },
      });
  }
}
