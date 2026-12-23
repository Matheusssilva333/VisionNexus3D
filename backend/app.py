"""
Vision Nexus 3D — Flask REST API
Independent 3D Printing Atelier by Rafael Nascimento · Brasília – DF Only
"""
from __future__ import annotations

import json
import os
import random
import string
from datetime import datetime, timezone

from flask import Flask, jsonify, request
from flask_cors import CORS

from database import (
    BRASILIA_REGIONS,
    MATERIAL_RATES,
    ORDER_STATUSES,
    REGION_MAP,
    get_conn,
    infer_region_from_cep,
    init_db,
    is_df_cep,
    normalize_cep,
    serialize_order,
    serialize_product,
    serialize_quote,
)

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": "*"}})

ADMIN_PIN = os.environ.get("VISION_NEXUS_ADMIN_PIN", "nexus2026")


def gen_code(prefix: str) -> str:
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"{prefix}-2026-{suffix}"


def format_cep(digits: str) -> str:
    if len(digits) == 8:
        return f"{digits[:5]}-{digits[5:]}"
    return digits


def estimate_custom_print(dim_x: float, dim_y: float, dim_z: float, material: str, infill_pct: int, quantity: int) -> tuple[float, float]:
    mat = MATERIAL_RATES.get(material, MATERIAL_RATES["PLA+"])
    bounding_cm3 = (dim_x * dim_y * dim_z) / 1000.0
    # Practical shell + infill volumetric occupancy heuristic
    fill_factor = 0.22 + (max(10, min(100, infill_pct)) / 100.0) * 0.42
    effective_cm3 = max(8.0, bounding_cm3 * fill_factor)
    base_setup = 22.0
    unit_cost = base_setup + (effective_cm3 * mat["rate_per_cm3"])
    # Volume discount for multi-unit orders
    discount_mult = 0.90 if quantity >= 5 else (0.95 if quantity >= 3 else 1.0)
    total_price = round(unit_cost * quantity * discount_mult, 2)
    est_hours = round(max(1.2, (effective_cm3 / 11.5) * quantity), 1)
    return total_price, est_hours


def require_admin() -> bool:
    pin = request.headers.get("X-Admin-Pin", "").strip()
    return bool(pin) and pin == ADMIN_PIN


@app.get("/api/health")
def health():
    return jsonify({
        "status": "online",
        "store": "Vision Nexus 3D",
        "maker": "Rafael Nascimento",
        "coverage": "Brasília - DF (Somente)",
        "version": "1.0.0",
    })


@app.get("/api/regions")
def get_regions():
    return jsonify({
        "city": "Brasília - DF",
        "restriction": "Encomendas e entregas exclusivas para Brasília / Distrito Federal.",
        "cep_ranges": ["70000-000 a 72799-999", "73000-000 a 73699-999"],
        "regions": BRASILIA_REGIONS,
        "materials": [
            {"code": k, "label": v["label"], "rate_per_cm3": v["rate_per_cm3"]}
            for k, v in MATERIAL_RATES.items()
        ],
        "order_statuses": ORDER_STATUSES,
    })


@app.post("/api/cep/validate")
def validate_cep():
    data = request.get_json(silent=True) or {}
    raw_cep = str(data.get("cep", ""))
    digits = normalize_cep(raw_cep)

    if len(digits) != 8:
        return jsonify({
            "valid": False,
            "is_df": False,
            "message": "Informe um CEP válido com 8 dígitos (ex.: 70750-510).",
        }), 400

    if not is_df_cep(digits):
        return jsonify({
            "valid": False,
            "is_df": False,
            "cep": format_cep(digits),
            "message": "CEP fora de Brasília – DF. A Vision Nexus 3D aceita encomendas exclusivamente para o Distrito Federal.",
        }), 422

    region = infer_region_from_cep(digits) or REGION_MAP["plano-piloto"]
    return jsonify({
        "valid": True,
        "is_df": True,
        "cep": format_cep(digits),
        "region": region,
        "message": f"Área atendida em Brasília – DF ({region['name']}).",
    })


@app.get("/api/products")
def list_products():
    category = request.args.get("category", "").strip()
    material = request.args.get("material", "").strip()
    search = request.args.get("q", "").strip().lower()
    featured = request.args.get("featured", "").strip()
    sort = request.args.get("sort", "featured").strip()

    clauses = []
    params: list = []

    if category and category.lower() != "todos":
        clauses.append("category = ?")
        params.append(category)

    if material and material.lower() != "todos":
        clauses.append("material = ?")
        params.append(material)

    if featured == "1" or featured.lower() == "true":
        clauses.append("featured = 1")

    if search:
        clauses.append("(LOWER(name) LIKE ? OR LOWER(short_desc) LIKE ? OR LOWER(category) LIKE ? OR LOWER(material) LIKE ?)")
        like = f"%{search}%"
        params.extend([like, like, like, like])

    order_sql = {
        "featured": "featured DESC, id ASC",
        "price_asc": "price ASC",
        "price_desc": "price DESC",
        "newest": "id DESC",
    }.get(sort, "featured DESC, id ASC")

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    conn = get_conn()
    try:
        rows = conn.execute(f"SELECT * FROM products {where_sql} ORDER BY {order_sql}", params).fetchall()
        cats = [r[0] for r in conn.execute("SELECT DISTINCT category FROM products ORDER BY category").fetchall()]
        mats = [r[0] for r in conn.execute("SELECT DISTINCT material FROM products ORDER BY material").fetchall()]
        return jsonify({
            "products": [serialize_product(r) for r in rows],
            "total": len(rows),
            "categories": cats,
            "materials": mats,
        })
    finally:
        conn.close()


@app.get("/api/products/<identifier>")
def get_product(identifier: str):
    conn = get_conn()
    try:
        if identifier.isdigit():
            row = conn.execute("SELECT * FROM products WHERE id = ?", (int(identifier),)).fetchone()
        else:
            row = conn.execute("SELECT * FROM products WHERE slug = ?", (identifier,)).fetchone()
        if not row:
            return jsonify({"error": "Produto não encontrado."}), 404
        return jsonify(serialize_product(row))
    finally:
        conn.close()


@app.post("/api/orders")
def create_order():
    data = request.get_json(silent=True) or {}

    customer_name = str(data.get("customer_name", "")).strip()
    customer_email = str(data.get("customer_email", "")).strip()
    customer_phone = str(data.get("customer_phone", "")).strip()
    raw_cep = str(data.get("cep", "")).strip()
    region_id = str(data.get("region_id", "")).strip()
    address_line = str(data.get("address_line", "")).strip()
    complement = str(data.get("complement", "")).strip()
    payment_method = str(data.get("payment_method", "Pix")).strip()
    notes = str(data.get("notes", "")).strip()
    items_input = data.get("items", [])

    if not customer_name or not customer_email or not customer_phone:
        return jsonify({"error": "Preencha nome, e-mail e WhatsApp/telefone."}), 400

    digits = normalize_cep(raw_cep)
    if not is_df_cep(digits):
        return jsonify({
            "error": "Encomenda recusada: atendemos exclusivamente Brasília – DF (CEPs 70000-000 a 72799-999 ou 73000-000 a 73699-999).",
            "code": "OUTSIDE_BRASILIA_DF",
        }), 400

    region = REGION_MAP.get(region_id)
    if not region:
        return jsonify({"error": "Selecione uma Região Administrativa válida de Brasília – DF."}), 400

    if region_id != "retirada" and not address_line:
        return jsonify({"error": "Informe o endereço completo em Brasília para entrega."}), 400

    if not isinstance(items_input, list) or len(items_input) == 0:
        return jsonify({"error": "O carrinho está vazio."}), 400

    conn = get_conn()
    try:
        verified_items = []
        subtotal = 0.0
        for item in items_input:
            pid = item.get("product_id")
            qty = int(item.get("quantity", 1))
            color = str(item.get("color", "Padrão")).strip()
            if qty <= 0 or qty > 50:
                return jsonify({"error": "Quantidade inválida no carrinho."}), 400
            row = conn.execute("SELECT * FROM products WHERE id = ?", (pid,)).fetchone()
            if not row:
                return jsonify({"error": f"Produto #{pid} não encontrado."}), 404
            unit_price = float(row["price"])
            line_total = round(unit_price * qty, 2)
            subtotal += line_total
            verified_items.append({
                "product_id": row["id"],
                "slug": row["slug"],
                "name": row["name"],
                "image_url": row["image_url"],
                "material": row["material"],
                "color": color,
                "quantity": qty,
                "unit_price": unit_price,
                "line_total": line_total,
            })

        subtotal = round(subtotal, 2)
        discount = round(subtotal * 0.05, 2) if payment_method.lower() == "pix" else 0.0
        shipping_fee = float(region["fee"])
        total = round(subtotal - discount + shipping_fee, 2)

        order_code = gen_code("VN")
        while conn.execute("SELECT 1 FROM orders WHERE order_code = ?", (order_code,)).fetchone():
            order_code = gen_code("VN")

        now = datetime.now(timezone.utc).isoformat()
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
                order_code,
                customer_name,
                customer_email,
                customer_phone,
                format_cep(digits),
                region_id,
                region["name"],
                address_line if region_id != "retirada" else "Retirada no Ateliê Vision Nexus 3D (Asa Norte)",
                complement,
                payment_method,
                notes,
                json.dumps(verified_items, ensure_ascii=False),
                subtotal,
                discount,
                shipping_fee,
                total,
                "Recebido",
                now,
                now,
            ),
        )
        conn.commit()
        created = conn.execute("SELECT * FROM orders WHERE order_code = ?", (order_code,)).fetchone()
        return jsonify(serialize_order(created)), 201
    finally:
        conn.close()


@app.get("/api/orders/<order_code>")
def track_order(order_code: str):
    code = order_code.strip().upper()
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM orders WHERE UPPER(order_code) = ?", (code,)).fetchone()
        if not row:
            return jsonify({"error": "Pedido não encontrado. Verifique o código (ex.: VN-2026-DEMO)."}), 404
        return jsonify({"type": "order", "order": serialize_order(row), "statuses": ORDER_STATUSES})
    finally:
        conn.close()


@app.post("/api/custom-quotes/estimate")
def quote_estimate():
    data = request.get_json(silent=True) or {}
    try:
        dim_x = max(5.0, min(350.0, float(data.get("dim_x", 80))))
        dim_y = max(5.0, min(350.0, float(data.get("dim_y", 80))))
        dim_z = max(5.0, min(350.0, float(data.get("dim_z", 60))))
        infill_pct = max(10, min(100, int(data.get("infill_pct", 25))))
        quantity = max(1, min(100, int(data.get("quantity", 1))))
    except (TypeError, ValueError):
        return jsonify({"error": "Dimensões ou quantidade inválidas."}), 400

    material = str(data.get("material", "PLA+"))
    price, hours = estimate_custom_print(dim_x, dim_y, dim_z, material, infill_pct, quantity)
    return jsonify({
        "estimated_price": price,
        "estimated_hours": hours,
        "material": material,
        "note": "Estimativa preliminar. Rafael Nascimento confirma o valor final após análise da geometria.",
    })


@app.post("/api/custom-quotes")
def create_custom_quote():
    data = request.get_json(silent=True) or {}
    customer_name = str(data.get("customer_name", "")).strip()
    customer_email = str(data.get("customer_email", "")).strip()
    customer_phone = str(data.get("customer_phone", "")).strip()
    region_id = str(data.get("region_id", "")).strip()
    project_title = str(data.get("project_title", "")).strip()
    description = str(data.get("description", "")).strip()
    material = str(data.get("material", "PLA+")).strip()
    color_name = str(data.get("color_name", "Preto Fosco")).strip()
    file_name = str(data.get("file_name", "")).strip() or None

    if not customer_name or not customer_email or not customer_phone or not project_title or not description:
        return jsonify({"error": "Preencha todos os campos obrigatórios do orçamento sob medida."}), 400

    region = REGION_MAP.get(region_id)
    if not region:
        return jsonify({"error": "Selecione uma Região Administrativa válida de Brasília – DF."}), 400

    try:
        dim_x = max(5.0, min(350.0, float(data.get("dim_x", 80))))
        dim_y = max(5.0, min(350.0, float(data.get("dim_y", 80))))
        dim_z = max(5.0, min(350.0, float(data.get("dim_z", 60))))
        infill_pct = max(10, min(100, int(data.get("infill_pct", 25))))
        quantity = max(1, min(100, int(data.get("quantity", 1))))
        file_size_kb = float(data["file_size_kb"]) if data.get("file_size_kb") is not None else None
    except (TypeError, ValueError):
        return jsonify({"error": "Verifique as dimensões, preenchimento e quantidade."}), 400

    est_price, est_hours = estimate_custom_print(dim_x, dim_y, dim_z, material, infill_pct, quantity)
    quote_code = gen_code("COT")
    now = datetime.now(timezone.utc).isoformat()

    conn = get_conn()
    try:
        while conn.execute("SELECT 1 FROM custom_quotes WHERE quote_code = ?", (quote_code,)).fetchone():
            quote_code = gen_code("COT")
        conn.execute(
            """
            INSERT INTO custom_quotes (
                quote_code, customer_name, customer_email, customer_phone,
                region_id, region_name, project_title, description,
                file_name, file_size_kb, material, color_name, infill_pct,
                dim_x, dim_y, dim_z, quantity, estimated_price,
                estimated_hours, status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                quote_code,
                customer_name,
                customer_email,
                customer_phone,
                region_id,
                region["name"],
                project_title,
                description,
                file_name,
                file_size_kb,
                material,
                color_name,
                infill_pct,
                dim_x,
                dim_y,
                dim_z,
                quantity,
                est_price,
                est_hours,
                "Em Análise Técnica",
                now,
            ),
        )
        conn.commit()
        created = conn.execute("SELECT * FROM custom_quotes WHERE quote_code = ?", (quote_code,)).fetchone()
        return jsonify(serialize_quote(created)), 201
    finally:
        conn.close()


@app.get("/api/custom-quotes/<quote_code>")
def track_quote(quote_code: str):
    code = quote_code.strip().upper()
    conn = get_conn()
    try:
        row = conn.execute("SELECT * FROM custom_quotes WHERE UPPER(quote_code) = ?", (code,)).fetchone()
        if not row:
            return jsonify({"error": "Orçamento não encontrado. Verifique o código (ex.: COT-2026-XXXX)."}), 404
        return jsonify({"type": "quote", "quote": serialize_quote(row)})
    finally:
        conn.close()


@app.get("/api/admin/overview")
def admin_overview():
    if not require_admin():
        return jsonify({"error": "PIN de acesso do fabricante inválido."}), 401
    conn = get_conn()
    try:
        orders = [serialize_order(r) for r in conn.execute("SELECT * FROM orders ORDER BY id DESC").fetchall()]
        quotes = [serialize_quote(r) for r in conn.execute("SELECT * FROM custom_quotes ORDER BY id DESC").fetchall()]
        total_revenue = round(sum(o["total"] for o in orders), 2)
        active_orders = sum(1 for o in orders if o["status"] != "Entregue")
        return jsonify({
            "stats": {
                "total_orders": len(orders),
                "active_orders": active_orders,
                "total_quotes": len(quotes),
                "total_revenue": total_revenue,
            },
            "orders": orders,
            "quotes": quotes,
            "statuses": ORDER_STATUSES,
        })
    finally:
        conn.close()


@app.patch("/api/admin/orders/<order_code>/status")
def admin_update_order_status(order_code: str):
    if not require_admin():
        return jsonify({"error": "PIN de acesso do fabricante inválido."}), 401
    data = request.get_json(silent=True) or {}
    new_status = str(data.get("status", "")).strip()
    if new_status not in ORDER_STATUSES:
        return jsonify({"error": "Status inválido."}), 400
    now = datetime.now(timezone.utc).isoformat()
    conn = get_conn()
    try:
        cur = conn.execute(
            "UPDATE orders SET status = ?, updated_at = ? WHERE UPPER(order_code) = ?",
            (new_status, now, order_code.strip().upper()),
        )
        if cur.rowcount == 0:
            return jsonify({"error": "Pedido não encontrado."}), 404
        conn.commit()
        row = conn.execute("SELECT * FROM orders WHERE UPPER(order_code) = ?", (order_code.strip().upper(),)).fetchone()
        return jsonify(serialize_order(row))
    finally:
        conn.close()


@app.patch("/api/admin/quotes/<quote_code>/status")
def admin_update_quote_status(quote_code: str):
    if not require_admin():
        return jsonify({"error": "PIN de acesso do fabricante inválido."}), 401
    data = request.get_json(silent=True) or {}
    new_status = str(data.get("status", "")).strip()
    allowed = ["Em Análise Técnica", "Orçamento Enviado", "Aprovado para Impressão", "Concluído", "Recusado"]
    if new_status not in allowed:
        return jsonify({"error": "Status inválido."}), 400
    conn = get_conn()
    try:
        cur = conn.execute(
            "UPDATE custom_quotes SET status = ? WHERE UPPER(quote_code) = ?",
            (new_status, quote_code.strip().upper()),
        )
        if cur.rowcount == 0:
            return jsonify({"error": "Orçamento não encontrado."}), 404
        conn.commit()
        row = conn.execute("SELECT * FROM custom_quotes WHERE UPPER(quote_code) = ?", (quote_code.strip().upper(),)).fetchone()
        return jsonify(serialize_quote(row))
    finally:
        conn.close()


init_db()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="127.0.0.1", port=port, debug=True)
