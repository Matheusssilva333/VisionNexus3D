import { Component, inject } from '@angular/core';
import { CommonModule, CurrencyPipe } from '@angular/common';
import { Router, RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';
import { CartService } from './services/cart.service';

@Component({
  selector: 'app-root',
  standalone: true,
  imports: [CommonModule, RouterOutlet, RouterLink, RouterLinkActive, CurrencyPipe],
  templateUrl: './app.html',
})
export class App {
  readonly cart = inject(CartService);
  private readonly router = inject(Router);
  readonly currentYear = new Date().getFullYear();

  goToCheckout(): void {
    this.cart.close();
    this.router.navigate(['/checkout']);
  }
}
