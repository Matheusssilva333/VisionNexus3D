import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule, CurrencyPipe } from '@angular/common';
import { RouterLink } from '@angular/router';
import { ApiService } from '../../services/api.service';
import { BrasiliaRegion } from '../../models';

@Component({
  selector: 'app-about',
  standalone: true,
  imports: [CommonModule, RouterLink, CurrencyPipe],
  templateUrl: './about.html',
})
export class AboutPage implements OnInit {
  private readonly api = inject(ApiService);
  readonly regions = signal<BrasiliaRegion[]>([]);

  ngOnInit(): void {
    this.api.getRegions().subscribe({
      next: (res) => this.regions.set(res.regions),
    });
  }
}
