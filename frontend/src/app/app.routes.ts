import { Routes } from '@angular/router';
import { HomePage } from './pages/home/home';
import { CustomQuotePage } from './pages/custom-quote/custom-quote';
import { CheckoutPage } from './pages/checkout/checkout';
import { TrackPage } from './pages/track/track';
import { AboutPage } from './pages/about/about';
import { AdminPage } from './pages/admin/admin';

export const routes: Routes = [
  { path: '', component: HomePage, title: 'Vision Nexus 3D — Impressão 3D em Brasília' },
  { path: 'sob-medida', component: CustomQuotePage, title: 'Orçamento Sob Medida — Vision Nexus 3D' },
  { path: 'checkout', component: CheckoutPage, title: 'Checkout Brasília — Vision Nexus 3D' },
  { path: 'rastrear', component: TrackPage, title: 'Rastrear Pedido — Vision Nexus 3D' },
  { path: 'sobre', component: AboutPage, title: 'Sobre o Ateliê — Vision Nexus 3D' },
  { path: 'admin', component: AdminPage, title: 'Painel do Fabricante — Vision Nexus 3D' },
  { path: '**', redirectTo: '' },
];
