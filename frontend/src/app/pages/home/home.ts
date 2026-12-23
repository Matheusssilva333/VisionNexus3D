import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule, CurrencyPipe } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { CartService } from '../../services/cart.service';
import { Product, ProductColor } from '../../models';

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, CurrencyPipe],
  templateUrl: './home.html',
})
export class HomePage implements OnInit {
  private readonly api = inject(ApiService);
  readonly cart = inject(CartService);

  readonly products = signal<Product[]>([]);
  readonly categories = signal<string[]>([]);
  readonly materials = signal<string[]>([]);
  readonly loading = signal(true);
  readonly error = signal<string | null>(null);

  readonly selectedCategory = signal('Todos');
  readonly selectedMaterial = signal('Todos');
  readonly searchQuery = signal('');
  readonly sortBy = signal('featured');

  readonly selectedColorByProduct = signal<Record<number, ProductColor>>({});
  readonly activeProduct = signal<Product | null>(null);
  readonly modalQty = signal(1);

  readonly activeCount = computed(() => this.products().length);

  ngOnInit(): void {
    this.loadCatalog();
  }

  loadCatalog(): void {
    this.loading.set(true);
    this.error.set(null);
    this.api
      .getProducts({
        category: this.selectedCategory(),
        material: this.selectedMaterial(),
        q: this.searchQuery(),
        sort: this.sortBy(),
      })
      .subscribe({
        next: (res) => {
          this.products.set(res.products);
          if (this.categories().length === 0) {
            this.categories.set(res.categories);
          }
          if (this.materials().length === 0) {
            this.materials.set(res.materials);
          }
          // Initialize default color per product
          const map = { ...this.selectedColorByProduct() };
          for (const p of res.products) {
            if (!map[p.id] && p.colors.length > 0) {
              map[p.id] = p.colors[0];
            }
          }
          this.selectedColorByProduct.set(map);
          this.loading.set(false);
        },
        error: () => {
          this.error.set('Não foi possível conectar ao servidor Flask da Vision Nexus 3D. Verifique se o backend está ativo na porta 5000.');
          this.loading.set(false);
        },
      });
  }

  setCategory(cat: string): void {
    this.selectedCategory.set(cat);
    this.loadCatalog();
  }

  setMaterial(mat: string): void {
    this.selectedMaterial.set(mat);
    this.loadCatalog();
  }

  onSearchChange(value: string): void {
    this.searchQuery.set(value);
    this.loadCatalog();
  }

  onSortChange(value: string): void {
    this.sortBy.set(value);
    this.loadCatalog();
  }

  resetFilters(): void {
    this.selectedCategory.set('Todos');
    this.selectedMaterial.set('Todos');
    this.searchQuery.set('');
    this.sortBy.set('featured');
    this.loadCatalog();
  }

  selectColor(productId: number, color: ProductColor, event?: Event): void {
    event?.stopPropagation();
    this.selectedColorByProduct.update((map) => ({ ...map, [productId]: color }));
  }

  getSelectedColor(product: Product): ProductColor {
    return (
      this.selectedColorByProduct()[product.id] ??
      product.colors[0] ?? { name: 'Padrão', hex: '#2A2E35' }
    );
  }

  addToCart(product: Product, qty = 1, event?: Event): void {
    event?.stopPropagation();
    this.cart.addItem(product, this.getSelectedColor(product), qty);
  }

  openProduct(product: Product): void {
    this.activeProduct.set(product);
    this.modalQty.set(1);
  }

  closeProduct(): void {
    this.activeProduct.set(null);
  }

  addFromModal(): void {
    const prod = this.activeProduct();
    if (!prod) return;
    this.cart.addItem(prod, this.getSelectedColor(prod), this.modalQty());
    this.closeProduct();
    this.cart.open();
  }

  stepModalQty(delta: number): void {
    this.modalQty.update((q) => Math.max(1, Math.min(20, q + delta)));
  }

  scrollToCatalog(): void {
    document.getElementById('catalogo')?.scrollIntoView({ behavior: 'smooth' });
  }
}
