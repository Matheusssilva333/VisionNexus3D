import { Injectable, computed, effect, signal } from '@angular/core';
import { CartItem, Product, ProductColor } from '../models';

const STORAGE_KEY = 'vision_nexus_3d_cart_v1';

@Injectable({ providedIn: 'root' })
export class CartService {
  readonly items = signal<CartItem[]>(this.loadFromStorage());
  readonly isOpen = signal(false);
  readonly toastMessage = signal<string | null>(null);

  readonly totalCount = computed(() =>
    this.items().reduce((acc, item) => acc + item.quantity, 0)
  );

  readonly subtotal = computed(() =>
    Number(
      this.items()
        .reduce((acc, item) => acc + item.product.price * item.quantity, 0)
        .toFixed(2)
    )
  );

  private toastTimer: ReturnType<typeof setTimeout> | null = null;

  constructor() {
    effect(() => {
      try {
        localStorage.setItem(STORAGE_KEY, JSON.stringify(this.items()));
      } catch {
        // Ignore storage quota errors
      }
    });
  }

  private loadFromStorage(): CartItem[] {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return [];
      const parsed = JSON.parse(raw);
      return Array.isArray(parsed) ? parsed : [];
    } catch {
      return [];
    }
  }

  open(): void {
    this.isOpen.set(true);
  }

  close(): void {
    this.isOpen.set(false);
  }

  toggle(): void {
    this.isOpen.update((v) => !v);
  }

  addItem(product: Product, color?: ProductColor, quantity = 1): void {
    const selectedColor = color ?? product.colors[0] ?? { name: 'Padrão', hex: '#2A2E35' };
    this.items.update((list) => {
      const idx = list.findIndex(
        (i) => i.product.id === product.id && i.color.name === selectedColor.name
      );
      if (idx >= 0) {
        const updated = [...list];
        updated[idx] = { ...updated[idx], quantity: Math.min(50, updated[idx].quantity + quantity) };
        return updated;
      }
      return [...list, { product, color: selectedColor, quantity }];
    });
    this.notify(`${product.name} (${selectedColor.name}) adicionado ao carrinho.`);
  }

  updateQuantity(productId: number, colorName: string, delta: number): void {
    this.items.update((list) =>
      list
        .map((item) =>
          item.product.id === productId && item.color.name === colorName
            ? { ...item, quantity: item.quantity + delta }
            : item
        )
        .filter((item) => item.quantity > 0)
    );
  }

  removeItem(productId: number, colorName: string): void {
    this.items.update((list) =>
      list.filter((item) => !(item.product.id === productId && item.color.name === colorName))
    );
  }

  clear(): void {
    this.items.set([]);
  }

  notify(message: string): void {
    this.toastMessage.set(message);
    if (this.toastTimer) clearTimeout(this.toastTimer);
    this.toastTimer = setTimeout(() => this.toastMessage.set(null), 3200);
  }
}
