"""
Vision Nexus 3D — Data Layer & Schema
Independent 3D Printing Studio by Rafael Nascimento (Brasília - DF Only)
"""
from __future__ import annotations

import json
import os
import re
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_DB = "/tmp/vision_nexus.db" if os.environ.get("VERCEL") else str(BASE_DIR / "vision_nexus.db")
DB_PATH = Path(os.environ.get("VISION_NEXUS_DB", DEFAULT_DB))

# Official Brasília / Distrito Federal Administrative Regions & Delivery Zones
BRASILIA_REGIONS = [
    {"id": "plano-piloto", "name": "Plano Piloto (Asa Sul / Asa Norte)", "zone": "Central", "fee": 12.0, "eta": "1 dia útil após produção"},
    {"id": "sudoeste", "name": "Sudoeste / Octogonal", "zone": "Central", "fee": 12.0, "eta": "1 dia útil após produção"},
    {"id": "noroeste", "name": "Noroeste", "zone": "Central", "fee": 12.0, "eta": "1 dia útil após produção"},
    {"id": "cruzeiro", "name": "Cruzeiro", "zone": "Central", "fee": 14.0, "eta": "1 dia útil após produção"},
    {"id": "lago-sul", "name": "Lago Sul", "zone": "Nobre", "fee": 18.0, "eta": "1-2 dias úteis após produção"},
    {"id": "lago-norte", "name": "Lago Norte", "zone": "Nobre", "fee": 18.0, "eta": "1-2 dias úteis após produção"},
    {"id": "park-way", "name": "Park Way", "zone": "Sul", "fee": 22.0, "eta": "1-2 dias úteis após produção"},
    {"id": "jardim-botanico", "name": "Jardim Botânico", "zone": "Leste", "fee": 22.0, "eta": "1-2 dias úteis após produção"},
    {"id": "guara", "name": "Guará I e II", "zone": "Intermediária", "fee": 15.0, "eta": "1 dia útil após produção"},
    {"id": "aguas-claras", "name": "Águas Claras", "zone": "Oeste", "fee": 18.0, "eta": "1-2 dias úteis após produção"},
    {"id": "vicente-pires", "name": "Vicente Pires", "zone": "Oeste", "fee": 18.0, "eta": "1-2 dias úteis após produção"},
    {"id": "taguatinga", "name": "Taguatinga", "zone": "Oeste", "fee": 20.0, "eta": "1-2 dias úteis após produção"},
    {"id": "sia", "name": "SIA / SAAN / SOF", "zone": "Central", "fee": 14.0, "eta": "1 dia útil após produção"},
    {"id": "sobradinho", "name": "Sobradinho / Grande Colorado", "zone": "Norte", "fee": 25.0, "eta": "2 dias úteis após produção"},
    {"id": "ceilandia", "name": "Ceilândia", "zone": "Oeste", "fee": 24.0, "eta": "2 dias úteis após produção"},
    {"id": "samambaia", "name": "Samambaia", "zone": "Oeste", "fee": 24.0, "eta": "2 dias úteis após produção"},
    {"id": "gama", "name": "Gama", "zone": "Sul", "fee": 28.0, "eta": "2 dias úteis após produção"},
    {"id": "retirada", "name": "Retirada no Ateliê (Asa Norte, Brasília)", "zone": "Retirada", "fee": 0.0, "eta": "Combinar horário via WhatsApp"},
]

REGION_MAP = {r["id"]: r for r in BRASILIA_REGIONS}

# Official Correios CEP ranges for Distrito Federal (Brasília):
# 70000-000 to 72799-999 and 73000-000 to 73699-999
def normalize_cep(cep: str) -> str:
    return re.sub(r"\D", "", cep or "")


def is_df_cep(cep: str) -> bool:
    digits = normalize_cep(cep)
    if len(digits) != 8:
        return False
    num = int(digits)
    return (70000000 <= num <= 72799999) or (73000000 <= num <= 73699999)


def infer_region_from_cep(cep: str) -> dict | None:
    digits = normalize_cep(cep)
    if not is_df_cep(digits):
        return None
    prefix3 = int(digits[:3])
    prefix4 = int(digits[:4])
    if 700 <= prefix3 <= 709:
        if prefix4 in (7064, 7065, 7066, 7067, 7068):
            return REGION_MAP["sudoeste"]
        if prefix4 in (7068,):
            return REGION_MAP["noroeste"]
        return REGION_MAP["plano-piloto"]
    if 710 <= prefix3 <= 710:
        return REGION_MAP["guara"]
    if prefix3 == 712:
        return REGION_MAP["sia"]
    if prefix3 == 715:
        return REGION_MAP["lago-norte"]
    if prefix3 == 716:
        return REGION_MAP["lago-sul"]
    if prefix3 == 717:
        return REGION_MAP["park-way"]
    if prefix3 == 719:
        return REGION_MAP["aguas-claras"]
    if prefix3 == 720:
        return REGION_MAP["taguatinga"]
    if prefix3 == 721:
        return REGION_MAP["taguatinga"]
    if prefix3 == 722:
        return REGION_MAP["ceilandia"]
    if prefix3 == 723:
        return REGION_MAP["samambaia"]
    if prefix3 == 724:
        return REGION_MAP["gama"]
    if prefix3 == 730 or prefix3 == 731:
        return REGION_MAP["sobradinho"]
    return REGION_MAP["plano-piloto"]


MATERIAL_RATES = {
    "PLA+": {"rate_per_cm3": 0.42, "density": 1.24, "label": "PLA+ Alta Resolução"},
    "PETG": {"rate_per_cm3": 0.50, "density": 1.27, "label": "PETG Engenharia / Térmico"},
    "ABS": {"rate_per_cm3": 0.55, "density": 1.04, "label": "ABS Resistência Mecânica"},
    "TPU": {"rate_per_cm3": 0.68, "density": 1.21, "label": "TPU Flexível 95A"},
    "Resina SLA": {"rate_per_cm3": 1.15, "density": 1.15, "label": "Resina SLA 8K Ultra-Detalhe"},
}

ORDER_STATUSES = [
    "Recebido",
    "Na Fila de Impressão",
    "Imprimindo",
    "Pós-Processamento",
    "Pronto / Em Rota DF",
    "Entregue",
]

SEED_PRODUCTS = [
    {
        "slug": "luminaria-voronoi-cerrado",
        "name": "Luminária Voronoi Cerrado",
        "category": "Luminárias",
        "material": "PLA+",
        "tech": "FDM CoreXY",
        "price": 189.90,
        "compare_at_price": 229.00,
        "short_desc": "Difusor paramétrico inspirado na malha orgânica do cerrado brasiliense, com base em grafite fosco e soquete E27.",
        "full_desc": "Projetada e impressa por Rafael Nascimento no ateliê Vision Nexus 3D em Brasília. Estrutura paramétrica de parede dupla com difusão suave para lâmpadas LED quentes (2700K). Acabamento fosco acetinado sem marcas grosseiras de camada.",
        "image_url": "/images/luminaria-voronoi.jpg",
        "dimensions": "210 × 210 × 280 mm",
        "weight_g": 410,
        "layer_height": "0.16 mm",
        "infill": "100% parede estrutural",
        "lead_time_days": 3,
        "stock": 6,
        "featured": 1,
        "colors": [
            {"name": "Branco Quartzo", "hex": "#E8E6E1"},
            {"name": "Grafite Fosco", "hex": "#2A2E35"},
            {"name": "Terracota Cerrado", "hex": "#C85A32"},
        ],
        "tags": ["LED E27", "Paramétrica", "Mais Vendida"],
    },
    {
        "slug": "vaso-helicoidal-eixo",
        "name": "Vaso Helicoidal Eixo Monumental",
        "category": "Decoração",
        "material": "PLA+",
        "tech": "FDM CoreXY",
        "price": 134.90,
        "compare_at_price": None,
        "short_desc": "Geometria em torção matemática contínua com textura micro-estriada, ideal para arranjos secos e ambientes minimalistas.",
        "full_desc": "Inspirado no rigor linear da arquitetura modernista de Brasília. Produzido em modo espiral reforçado com camada de 0.16 mm para linhas contínuas impecáveis e excelente estabilidade dimensional.",
        "image_url": "/images/vaso-helicoidal.jpg",
        "dimensions": "145 × 145 × 260 mm",
        "weight_g": 285,
        "layer_height": "0.16 mm",
        "infill": "Modo Vaso Tri-Parede",
        "lead_time_days": 2,
        "stock": 8,
        "featured": 1,
        "colors": [
            {"name": "Obsidiana Fosco", "hex": "#1B1E23"},
            {"name": "Areia Mineral", "hex": "#CFC4B0"},
            {"name": "Âmbar Industrial", "hex": "#D96B27"},
        ],
        "tags": ["Modernista", "Acabamento Fosco"],
    },
    {
        "slug": "maquete-congresso-nacional",
        "name": "Escultura Arquitetônica Congresso DF",
        "category": "Arquitetura",
        "material": "Resina SLA",
        "tech": "SLA 8K",
        "price": 249.00,
        "compare_at_price": 289.00,
        "short_desc": "Releitura minimalista de precisão em resina 8K sobre plinto preto chanfrado. Peça de coleção genuinamente brasiliense.",
        "full_desc": "Homenagem técnica à capital federal. Impressa em resina de alta resolução (0.05 mm) com cura UV controlada e acabamento fosco mineral. Acompanha base monolítica numerada pelo fabricante.",
        "image_url": "/images/maquete-brasilia.jpg",
        "dimensions": "260 × 120 × 95 mm",
        "weight_g": 390,
        "layer_height": "0.05 mm",
        "infill": "Maciço Estrutural",
        "lead_time_days": 4,
        "stock": 4,
        "featured": 1,
        "colors": [
            {"name": "Alabastro Fosco", "hex": "#ECEAE4"},
            {"name": "Concreto Claro", "hex": "#B8BCC2"},
            {"name": "Grafite Anodizado", "hex": "#2B3038"},
        ],
        "tags": ["Edição Brasília", "SLA 8K", "Numerada"],
    },
    {
        "slug": "organizador-modular-gridfinity",
        "name": "Kit Organizador Modular Bancada (6 módulos)",
        "category": "Organizadores",
        "material": "PETG",
        "tech": "FDM CoreXY",
        "price": 118.00,
        "compare_at_price": None,
        "short_desc": "Sistema magnético de bandejas compatíveis com grid de 42mm para parafusos, ferramentas, SD cards e eletrônica.",
        "full_desc": "Ideal para makers, técnicos e escritórios organizados em Brasília. Cada módulo é impresso com tolerância de ±0.1 mm para encaixe preciso e bordas ergonômicas de coleta rápida.",
        "image_url": "/images/organizador-modular.jpg",
        "dimensions": "252 × 168 × 48 mm (conjunto)",
        "weight_g": 460,
        "layer_height": "0.20 mm",
        "infill": "20% Cúbico",
        "lead_time_days": 3,
        "stock": 7,
        "featured": 0,
        "colors": [
            {"name": "Preto Técnico", "hex": "#1F2329"},
            {"name": "Cinza Industrial", "hex": "#5C6570"},
            {"name": "Laranja Sinalização", "hex": "#FF6B2B"},
        ],
        "tags": ["Modular", "Tolerância ±0.1mm"],
    },
    {
        "slug": "bust-cyber-sentinel",
        "name": "Escultura Mecânica Sentinel-01",
        "category": "Colecionáveis",
        "material": "Resina SLA",
        "tech": "SLA 8K",
        "price": 275.00,
        "compare_at_price": 320.00,
        "short_desc": "Busto colecionável de design futurista com micro-painéis e acabamento primer grafite pronto para exposição ou pintura.",
        "full_desc": "Impressão em resina cinza de altíssima definição (0.035 mm) com remoção cirúrgica de suportes, lavagem ultrassônica dupla e cura UV homogênea. Peça assinada pela Vision Nexus 3D.",
        "image_url": "/images/escultura-sentinel.jpg",
        "dimensions": "120 × 115 × 205 mm",
        "weight_g": 340,
        "layer_height": "0.035 mm",
        "infill": "Oco Estrutural 2.5mm",
        "lead_time_days": 5,
        "stock": 3,
        "featured": 1,
        "colors": [
            {"name": "Primer Grafite", "hex": "#3B4048"},
            {"name": "Cinza Resina 8K", "hex": "#8B929B"},
        ],
        "tags": ["SLA 8K", "Colecionável"],
    },
    {
        "slug": "engrenagem-kit-prototipagem",
        "name": "Conjunto de Prototipagem Mecânica (Sob Consulta)",
        "category": "Engenharia & Peças",
        "material": "PETG",
        "tech": "FDM CoreXY",
        "price": 84.00,
        "compare_at_price": None,
        "short_desc": "Peças técnicas funcionais, suportes, carenagens e engrenagens de reposição impressas conforme medida real em Brasília.",
        "full_desc": "Precisa repor uma peça plástica descontinuada ou validar um protótipo físico antes da injeção? Este kit base cobre peças técnicas de até 120g com conferência dimensional por paquímetro digital.",
        "image_url": "/images/pecas-engenharia.jpg",
        "dimensions": "Até 180 × 180 × 100 mm",
        "weight_g": 120,
        "layer_height": "0.12 - 0.20 mm",
        "infill": "45% - 100% Estrutural",
        "lead_time_days": 2,
        "stock": 15,
        "featured": 0,
        "colors": [
            {"name": "Preto Engenharia", "hex": "#181B20"},
            {"name": "Branco Técnico", "hex": "#E5E7EB"},
            {"name": "Laranja Protótipo", "hex": "#FF6B2B"},
        ],
        "tags": ["Sob Medida", "Industrial"],
    },
]


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db() -> None:
    conn = get_conn()
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                slug TEXT UNIQUE NOT NULL,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                material TEXT NOT NULL,
                tech TEXT NOT NULL,
                price REAL NOT NULL,
                compare_at_price REAL,
                short_desc TEXT NOT NULL,
                full_desc TEXT NOT NULL,
                image_url TEXT NOT NULL,
                dimensions TEXT NOT NULL,
                weight_g INTEGER NOT NULL,
                layer_height TEXT NOT NULL,
                infill TEXT NOT NULL,
                lead_time_days INTEGER NOT NULL,
                stock INTEGER NOT NULL DEFAULT 5,
                featured INTEGER NOT NULL DEFAULT 0,
                colors_json TEXT NOT NULL,
                tags_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_code TEXT UNIQUE NOT NULL,
                customer_name TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                cep TEXT NOT NULL,
                region_id TEXT NOT NULL,
                region_name TEXT NOT NULL,
                address_line TEXT NOT NULL,
                complement TEXT,
                payment_method TEXT NOT NULL,
                notes TEXT,
                items_json TEXT NOT NULL,
                subtotal REAL NOT NULL,
                discount REAL NOT NULL DEFAULT 0,
                shipping_fee REAL NOT NULL,
                total REAL NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS custom_quotes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                quote_code TEXT UNIQUE NOT NULL,
                customer_name TEXT NOT NULL,
                customer_email TEXT NOT NULL,
                customer_phone TEXT NOT NULL,
                region_id TEXT NOT NULL,
                region_name TEXT NOT NULL,
                project_title TEXT NOT NULL,
                description TEXT NOT NULL,
                file_name TEXT,
                file_size_kb REAL,
                material TEXT NOT NULL,
                color_name TEXT NOT NULL,
                infill_pct INTEGER NOT NULL,
                dim_x REAL NOT NULL,
                dim_y REAL NOT NULL,
                dim_z REAL NOT NULL,
                quantity INTEGER NOT NULL,
                estimated_price REAL NOT NULL,
                estimated_hours REAL NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        now = datetime.now(timezone.utc).isoformat()
        count = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            for p in SEED_PRODUCTS:
                conn.execute(
                    """
                    INSERT INTO products (
                        slug, name, category, material, tech, price, compare_at_price,
                        short_desc, full_desc, image_url, dimensions, weight_g,
                        layer_height, infill, lead_time_days, stock, featured,
                        colors_json, tags_json, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        p["slug"],
                        p["name"],
                        p["category"],
                        p["material"],
                        p["tech"],
                        p["price"],
                        p["compare_at_price"],
                        p["short_desc"],
                        p["full_desc"],
                        p["image_url"],
                        p["dimensions"],
                        p["weight_g"],
                        p["layer_height"],
                        p["infill"],
                        p["lead_time_days"],
                        p["stock"],
                        p["featured"],
                        json.dumps(p["colors"], ensure_ascii=False),
                        json.dumps(p["tags"], ensure_ascii=False),
                        now,
                    ),
                )

        # Seed one sample order for tracking demo
        order_count = conn.execute("SELECT COUNT(*) FROM orders").fetchone()[0]
        if order_count == 0:
            sample_items = [
                {
                    "product_id": 1,
                    "slug": "luminaria-voronoi-cerrado",
                    "name": "Luminária Voronoi Cerrado",
                    "color": "Branco Quartzo",
                    "quantity": 1,
                    "unit_price": 189.90,
                    "line_total": 189.90,
                }
            ]
            conn.execute(
                """
                INSERT INTO orders (
                    order_code, customer_name, customer_email, customer_phone,
                    cep, region_id, region_name, address_line, complement,
                    payment_method, notes, items_json, subtotal, discount,
                    shipping_fee, total, status, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "VN-2026-DEMO",
                    "Cliente Demonstração DF",
                    "demo@visionnexus3d.com.br",
                    "(61) 99999-0000",
                    "70750-510",
                    "plano-piloto",
                    REGION_MAP["plano-piloto"]["name"],
                    "SQN 210 Bloco A",
                    "Apto 302",
                    "Pix",
                    "Embalagem reforçada para presente.",
                    json.dumps(sample_items, ensure_ascii=False),
                    189.90,
                    9.50,
                    12.00,
                    192.40,
                    "Imprimindo",
                    now,
                    now,
                ),
            )

        conn.commit()
    finally:
        conn.close()


def serialize_product(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "slug": row["slug"],
        "name": row["name"],
        "category": row["category"],
        "material": row["material"],
        "tech": row["tech"],
        "price": row["price"],
        "compare_at_price": row["compare_at_price"],
        "short_desc": row["short_desc"],
        "full_desc": row["full_desc"],
        "image_url": row["image_url"],
        "dimensions": row["dimensions"],
        "weight_g": row["weight_g"],
        "layer_height": row["layer_height"],
        "infill": row["infill"],
        "lead_time_days": row["lead_time_days"],
        "stock": row["stock"],
        "featured": bool(row["featured"]),
        "colors": json.loads(row["colors_json"]),
        "tags": json.loads(row["tags_json"]),
        "created_at": row["created_at"],
    }


def serialize_order(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "order_code": row["order_code"],
        "customer_name": row["customer_name"],
        "customer_email": row["customer_email"],
        "customer_phone": row["customer_phone"],
        "cep": row["cep"],
        "region_id": row["region_id"],
        "region_name": row["region_name"],
        "address_line": row["address_line"],
        "complement": row["complement"],
        "payment_method": row["payment_method"],
        "notes": row["notes"],
        "items": json.loads(row["items_json"]),
        "subtotal": row["subtotal"],
        "discount": row["discount"],
        "shipping_fee": row["shipping_fee"],
        "total": row["total"],
        "status": row["status"],
        "status_index": ORDER_STATUSES.index(row["status"]) if row["status"] in ORDER_STATUSES else 0,
        "created_at": row["created_at"],
        "updated_at": row["updated_at"],
    }


def serialize_quote(row: sqlite3.Row) -> dict:
    return {
        "id": row["id"],
        "quote_code": row["quote_code"],
        "customer_name": row["customer_name"],
        "customer_email": row["customer_email"],
        "customer_phone": row["customer_phone"],
        "region_id": row["region_id"],
        "region_name": row["region_name"],
        "project_title": row["project_title"],
        "description": row["description"],
        "file_name": row["file_name"],
        "file_size_kb": row["file_size_kb"],
        "material": row["material"],
        "color_name": row["color_name"],
        "infill_pct": row["infill_pct"],
        "dim_x": row["dim_x"],
        "dim_y": row["dim_y"],
        "dim_z": row["dim_z"],
        "quantity": row["quantity"],
        "estimated_price": row["estimated_price"],
        "estimated_hours": row["estimated_hours"],
        "status": row["status"],
        "created_at": row["created_at"],
    }
