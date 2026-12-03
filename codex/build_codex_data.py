"""Rebuild the data dictionary and relational model metadata from the latest dump."""
from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parent
SQL = ROOT / "db_test_7b_21-11-2026.sql"
DICT = ROOT / "diccionario-datos" / "dictionary-data.js"
EER_JSON = ROOT / "modelo-relacional" / "eer-data.json"
EER_JS = ROOT / "modelo-relacional" / "eer-data.js"

TABLE_HELP = {
    "tb_buyer_orders": "Pedidos realizados a vendedores, con importes y estado de entrega.",
    "tb_carts": "Carritos de compra asociados a cada usuario.",
    "tb_logs": "Historial de operaciones registradas por el sistema.",
    "tb_products": "Catálogo de productos, precios y existencias.",
    "tb_users": "Personas registradas que usan o venden en la plataforma.",
    "tbc_categories": "Categorías para organizar productos; admite categorías superiores.",
    "tbc_payment_methods_types": "Tipos de medios de pago aceptados por la plataforma.",
    "tbd_carts_items": "Productos y cantidades agregados a cada carrito.",
    "tbd_order_items": "Detalle de productos incluidos en cada pedido.",
    "tbd_products_categories": "Relación entre productos y categorías.",
    "tbd_products_users_providers": "Relación entre productos y sus propietarios o proveedores.",
    "tbd_user_payment_methods": "Medios de pago guardados para cada usuario.",
    "tbd_users_wishlist_products": "Productos guardados por usuarios en su lista de deseos.",
}
FIELD_HELP = {
    "id": "Identificador único del registro.", "ID": "Identificador único del registro.",
    "user_ID": "Usuario al que corresponde este registro.", "seller_ID": "Usuario que vende o recibe este pedido.",
    "product_ID": "Producto relacionado con este registro.", "provider_ID": "Usuario que provee el producto.",
    "cart_ID": "Carrito al que pertenece este artículo.", "category_ID": "Categoría asignada al producto.",
    "sup_id_category": "Categoría superior, si forma parte de una jerarquía.",
    "payment_method_type_ID": "Tipo de medio de pago utilizado.", "seller_order_ID": "Pedido al que pertenece este artículo.",
    "name": "Nombre que identifica el producto, categoría o elemento.", "product_name": "Nombre del producto tal como se guardó al hacer el pedido.",
    "description": "Descripción o información adicional.", "SKU": "Código utilizado para identificar el producto en el catálogo.",
    "current_price": "Precio vigente del producto.", "unit_price": "Precio de una unidad al momento de la compra.",
    "subtotal": "Importe de los artículos antes de cargos adicionales.", "shipping_cost": "Costo del envío asociado al pedido.",
    "current_stock": "Cantidad disponible actualmente.", "quantity": "Número de unidades incluidas.",
    "status": "Indica si el registro está activo.", "creation_date": "Fecha y hora en que se creó el registro.",
    "last_update": "Fecha y hora de la última modificación.", "last_login": "Fecha y hora del último acceso.",
    "email": "Correo electrónico de contacto o acceso.", "nickname": "Nombre visible de la persona en la plataforma.",
    "password": "Credencial de acceso almacenada por el sistema.",
    "fulfillment_status": "Etapa actual de preparación y entrega del pedido.",
    "table_name": "Tabla afectada por la operación.", "table_operation": "Tipo de acción registrada.",
    "db_user": "Cuenta que realizó la operación.", "operation_date": "Fecha y hora en que ocurrió la operación.",
    "table_description": "Detalle legible de lo que ocurrió.", "operation_status": "Indica si la operación se registró correctamente.",
    "product_id": "Identificador de producto extraído del detalle del evento.",
    "code": "Código corto del tipo de medio de pago.", "type_ownership": "Papel del usuario respecto al producto.",
    "avalaible_date": "Fecha y hora desde la que el producto está disponible.",
    "provider": "Proveedor del servicio de pago.", "provider_method_ref": "Referencia del medio de pago en el proveedor externo.",
    "label": "Nombre amigable para reconocer el medio de pago.", "last_four": "Últimos cuatro dígitos del medio de pago.",
    "is_default": "Indica si es el medio de pago preferido.",
}

def count_rows(text, start):
    i = start; n = 0; depth = 0; quote = None; escaped = False
    while i < len(text):
        c = text[i]
        if quote:
            if escaped: escaped = False
            elif c == "\\": escaped = True
            elif c == quote:
                if i + 1 < len(text) and text[i + 1] == quote: i += 1
                else: quote = None
        elif c in "'\"`": quote = c
        elif c == "(":
            if depth == 0: n += 1
            depth += 1
        elif c == ")": depth -= 1
        elif c == ";" and depth == 0: break
        i += 1
    return n

def write_js(path, variable, data):
    path.write_text(f"window.{variable} = " + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")

def main():
    sql = SQL.read_text(encoding="utf-8", errors="replace")
    tables = []
    for m in re.finditer(r"CREATE TABLE `([^`]+)`\s*\((.*?)\)\s*ENGINE", sql, re.S | re.I):
        name, body = m.groups(); cols = []
        for line in body.splitlines():
            line = line.strip().rstrip(",")
            cm = re.match(r"`([^`]+)`\s+(.+)", line)
            if not cm: continue
            field, rest = cm.groups()
            typ = rest.split(" NOT NULL", 1)[0].split(" NULL", 1)[0].split(" DEFAULT", 1)[0].split(" AUTO_INCREMENT", 1)[0].split(" GENERATED", 1)[0].strip()
            em = re.match(r"(enum|set)\(.*?\)", rest, re.I)
            if em: typ = em.group(0)
            cols.append({"name": field, "type": typ, "nullable": "NOT NULL" not in rest.upper(), "auto": "AUTO_INCREMENT" in rest.upper(), "generated": "GENERATED ALWAYS" in rest.upper(), "pk": False, "fks": [], "description": FIELD_HELP.get(field, "Dato asociado a " + field.replace("_", " ") + ".")})
        pk = re.search(r"PRIMARY KEY\s*\(([^)]+)\)", body, re.I); pkcols = re.findall(r"`([^`]+)`", pk.group(1)) if pk else []
        for c in cols: c["pk"] = c["name"] in pkcols
        fks = []
        for fm in re.finditer(r"CONSTRAINT `([^`]+)` FOREIGN KEY \(([^)]+)\) REFERENCES `([^`]+)` \(([^)]+)\)", body, re.I):
            cname, local, target, remote = fm.groups(); lc = re.findall(r"`([^`]+)`", local); rc = re.findall(r"`([^`]+)`", remote)
            fks.append({"name": cname, "columns": lc, "table": target, "references": rc})
            for c in cols:
                if c["name"] in lc: c["fks"].append({"table": target, "column": rc[lc.index(c["name"])]})
        uniques = []
        for um in re.finditer(r"(?:CONSTRAINT `[^`]+`\s+)?UNIQUE(?: KEY| INDEX)? `?[^(`]*`?\s*\(([^)]+)\)", body, re.I):
            uniques.extend(re.findall(r"`([^`]+)`", um.group(1)))
        count = 0
        for im in re.finditer(r"INSERT\s+INTO\s+`" + re.escape(name) + r"`.*?\bVALUES\s*", sql, re.I | re.S): count += count_rows(sql, im.end())
        tables.append({"name": name, "description": TABLE_HELP.get(name, "Registros de " + name.replace("_", " ") + "."), "rows": count, "columns": cols, "relations": fks,
                       "eer": {"name": name, "columns": [{"name": c["name"], "type": c["type"], "nullable": c["nullable"], "auto": c["auto"], "generated": c["generated"], "pk": c["pk"], "fk": bool(c["fks"]), "unique": c["name"] in uniques} for c in cols], "primaryKey": pkcols, "foreignKeys": [{"name": f["name"], "columns": f["columns"], "refTable": f["table"], "refColumns": f["references"]} for f in fks], "unique": uniques, "count": count}})

    objects = []
    patterns = [("view", r"CREATE\s+(?:ALGORITHM\s*=\s*\w+\s+)?(?:DEFINER\s*=\s*[^\s]+\s+)?(?:SQL\s+SECURITY\s+\w+\s+)?VIEW\s+`([^`]+)`"),
                ("procedure", r"CREATE\s+(?:DEFINER\s*=\s*[^\s]+\s+)?PROCEDURE\s+`([^`]+)`"),
                ("function", r"CREATE\s+(?:DEFINER\s*=\s*[^\s]+\s+)?FUNCTION\s+`([^`]+)`"),
                ("trigger", r"CREATE\s+(?:DEFINER\s*=\s*[^\s]+\s+)?TRIGGER\s+`([^`]+)`"),
                ("event", r"CREATE\s+(?:DEFINER\s*=\s*[^\s]+\s+)?EVENT\s+`([^`]+)`")]
    for kind, pattern in patterns:
        for m in re.finditer(pattern, sql, re.I): objects.append({"type": kind, "name": m.group(1)})
    objects.sort(key=lambda x: (x["type"], x["name"].lower()))
    dictionary = {"database": "db_test_7b", "source": SQL.name, "generatedFrom": "CREATE TABLE, INSERT y objetos programables del respaldo", "tables": [{k:v for k,v in t.items() if k != "eer"} for t in tables], "objects": objects}
    eer = {"database": "db_test_7b", "source": SQL.name, "tables": [t["eer"] for t in tables]}
    write_js(DICT, "DICTIONARY_DATA", dictionary)
    EER_JSON.write_text(json.dumps(eer, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_js(EER_JS, "EER_DATA", eer)
    print(f"Actualizados: {len(tables)} tablas, {sum(t['rows'] for t in tables):,} filas; objetos: " + ", ".join(f"{k}={sum(o['type']==k for o in objects)}" for k, _ in patterns))

if __name__ == "__main__": main()
