from fastapi import FastAPI, HTTPException
from database.connection import get_connection
from pydantic import BaseModel


app = FastAPI(
    title="FiberCRM AI",
    description="CRM para gestión comercial de FiberCRM",
    version="1.0.0"
)


# ============================================================
# MODELOS
# ============================================================

class ClienteCreate(BaseModel):
    nombre_empresa: str
    nit: str | None = None
    ciudad: str | None = None
    direccion: str | None = None
    telefono: str | None = None
    correo: str | None = None
    observaciones: str | None = None


class CotizacionCreate(BaseModel):
    cliente_id: int
    numero_cotizacion: str
    valor: float = 0
    estado: str = "Pendiente de aprobación"
    descripcion: str | None = None
    fecha_cierre: str | None = None
    observaciones: str | None = None


class CotizacionUpdate(BaseModel):
    cliente_id: int | None = None
    numero_cotizacion: str | None = None
    valor: float | None = None
    estado: str | None = None
    descripcion: str | None = None
    fecha_cierre: str | None = None
    observaciones: str | None = None


class EntregaCreate(BaseModel):
    cliente_id: int
    cotizacion_id: int | None = None
    fecha_entrega: str | None = None
    estado: str = "Pendiente"
    descripcion: str | None = None
    observaciones: str | None = None


class EntregaUpdate(BaseModel):
    cliente_id: int | None = None
    cotizacion_id: int | None = None
    fecha_entrega: str | None = None
    estado: str | None = None
    descripcion: str | None = None
    observaciones: str | None = None


class VentaCreate(BaseModel):
    cotizacion_id: int
    numero_venta: str
    valor: float = 0
    estado: str = "Pendiente"
    observaciones: str | None = None


class VentaUpdate(BaseModel):
    cotizacion_id: int | None = None
    numero_venta: str | None = None
    valor: float | None = None
    estado: str | None = None
    observaciones: str | None = None


# ============================================================
# CLIENTES
# ============================================================

@app.get("/clientes", tags=["Clientes"])
def listar_clientes():

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT
                id,
                nombre_empresa,
                nit,
                ciudad,
                direccion,
                telefono,
                correo,
                estado,
                observaciones,
                fecha_creacion
            FROM clientes
            ORDER BY id;
        """)

        columnas = [desc[0] for desc in cur.description]
        resultados = cur.fetchall()

        return [
            dict(zip(columnas, fila))
            for fila in resultados
        ]

    finally:
        cur.close()
        conn.close()


@app.post("/clientes", tags=["Clientes"])
def crear_cliente(cliente: ClienteCreate):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            INSERT INTO clientes (
                nombre_empresa,
                nit,
                ciudad,
                direccion,
                telefono,
                correo,
                observaciones
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING
                id,
                nombre_empresa,
                nit,
                ciudad,
                direccion,
                telefono,
                correo,
                estado,
                observaciones,
                fecha_creacion;
        """, (
            cliente.nombre_empresa,
            cliente.nit,
            cliente.ciudad,
            cliente.direccion,
            cliente.telefono,
            cliente.correo,
            cliente.observaciones
        ))

        fila = cur.fetchone()
        conn.commit()

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.get("/clientes/{cliente_id}", tags=["Clientes"])
def obtener_cliente(cliente_id: int):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT
                id,
                nombre_empresa,
                nit,
                ciudad,
                direccion,
                telefono,
                correo,
                estado,
                observaciones,
                fecha_creacion
            FROM clientes
            WHERE id = %s;
        """, (cliente_id,))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Cliente no encontrado"
            )

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.put("/clientes/{cliente_id}", tags=["Clientes"])
def actualizar_cliente(
    cliente_id: int,
    cliente: ClienteCreate
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            UPDATE clientes
            SET
                nombre_empresa = COALESCE(%s, nombre_empresa),
                nit = COALESCE(%s, nit),
                ciudad = COALESCE(%s, ciudad),
                direccion = COALESCE(%s, direccion),
                telefono = COALESCE(%s, telefono),
                correo = COALESCE(%s, correo),
                observaciones = COALESCE(%s, observaciones)
            WHERE id = %s
            RETURNING
                id,
                nombre_empresa,
                nit,
                ciudad,
                direccion,
                telefono,
                correo,
                estado,
                observaciones,
                fecha_creacion;
        """, (
            cliente.nombre_empresa,
            cliente.nit,
            cliente.ciudad,
            cliente.direccion,
            cliente.telefono,
            cliente.correo,
            cliente.observaciones,
            cliente_id
        ))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Cliente no encontrado"
            )

        conn.commit()

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.delete("/clientes/{cliente_id}", tags=["Clientes"])
def eliminar_cliente(cliente_id: int):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT COUNT(*)
            FROM cotizaciones
            WHERE cliente_id = %s;
        """, (cliente_id,))

        cotizaciones = cur.fetchone()[0]

        cur.execute("""
            SELECT COUNT(*)
            FROM entregas
            WHERE cliente_id = %s;
        """, (cliente_id,))

        entregas = cur.fetchone()[0]

        if cotizaciones > 0 or entregas > 0:
            raise HTTPException(
                status_code=400,
                detail="No se puede eliminar el cliente porque tiene registros asociados"
            )

        cur.execute("""
            DELETE FROM clientes
            WHERE id = %s
            RETURNING id;
        """, (cliente_id,))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Cliente no encontrado"
            )

        conn.commit()

        return {
            "mensaje": "Cliente eliminado correctamente",
            "id": fila[0]
        }

    finally:
        cur.close()
        conn.close()


# ============================================================
# COTIZACIONES
# ============================================================

@app.get("/cotizaciones", tags=["Cotizaciones"])
def listar_cotizaciones():

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute("""
            SELECT
                c.id,
                c.numero_cotizacion,
                cl.nombre_empresa AS cliente,
                c.valor,
                c.estado,
                c.fecha_cotizacion,
                c.descripcion,
                c.fecha_cierre,
                c.observaciones
            FROM cotizaciones c
            INNER JOIN clientes cl
                ON cl.id = c.cliente_id
            ORDER BY c.id;
        """)

        columnas = [desc[0] for desc in cur.description]
        resultados = cur.fetchall()

        return [
            dict(zip(columnas, fila))
            for fila in resultados
        ]

    finally:
        cur.close()
        conn.close()


@app.post("/cotizaciones", tags=["Cotizaciones"])
def crear_cotizacion(cotizacion: CotizacionCreate):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT id
            FROM clientes
            WHERE id = %s;
        """, (cotizacion.cliente_id,))

        if not cur.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Cliente no encontrado"
            )

        cur.execute("""
            INSERT INTO cotizaciones (
                cliente_id,
                numero_cotizacion,
                valor,
                estado,
                descripcion,
                fecha_cierre,
                observaciones
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            RETURNING
                id,
                cliente_id,
                numero_cotizacion,
                valor,
                estado,
                fecha_cotizacion,
                descripcion,
                fecha_cierre,
                observaciones;
        """, (
            cotizacion.cliente_id,
            cotizacion.numero_cotizacion,
            cotizacion.valor,
            cotizacion.estado,
            cotizacion.descripcion,
            cotizacion.fecha_cierre,
            cotizacion.observaciones
        ))

        fila = cur.fetchone()
        conn.commit()

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.get("/cotizaciones/{cotizacion_id}", tags=["Cotizaciones"])
def obtener_cotizacion(cotizacion_id: int):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT
                c.id,
                c.numero_cotizacion,
                cl.nombre_empresa AS cliente,
                c.valor,
                c.estado,
                c.fecha_cotizacion,
                c.descripcion,
                c.fecha_cierre,
                c.observaciones
            FROM cotizaciones c
            INNER JOIN clientes cl
                ON cl.id = c.cliente_id
            WHERE c.id = %s;
        """, (cotizacion_id,))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Cotización no encontrada"
            )

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.put("/cotizaciones/{cotizacion_id}", tags=["Cotizaciones"])
def actualizar_cotizacion(
    cotizacion_id: int,
    cotizacion: CotizacionUpdate
):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            UPDATE cotizaciones
            SET
                cliente_id = COALESCE(%s, cliente_id),
                numero_cotizacion = COALESCE(%s, numero_cotizacion),
                valor = COALESCE(%s, valor),
                estado = COALESCE(%s, estado),
                descripcion = COALESCE(%s, descripcion),
                fecha_cierre = COALESCE(%s, fecha_cierre),
                observaciones = COALESCE(%s, observaciones)
            WHERE id = %s
            RETURNING
                id,
                cliente_id,
                numero_cotizacion,
                valor,
                estado,
                fecha_cotizacion,
                descripcion,
                fecha_cierre,
                observaciones;
        """, (
            cotizacion.cliente_id,
            cotizacion.numero_cotizacion,
            cotizacion.valor,
            cotizacion.estado,
            cotizacion.descripcion,
            cotizacion.fecha_cierre,
            cotizacion.observaciones,
            cotizacion_id
        ))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Cotización no encontrada"
            )

        conn.commit()

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.delete("/cotizaciones/{cotizacion_id}", tags=["Cotizaciones"])
def eliminar_cotizacion(cotizacion_id: int):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT COUNT(*)
            FROM entregas
            WHERE cotizacion_id = %s;
        """, (cotizacion_id,))

        entregas = cur.fetchone()[0]

        cur.execute("""
            SELECT COUNT(*)
            FROM ventas
            WHERE cotizacion_id = %s;
        """, (cotizacion_id,))

        ventas = cur.fetchone()[0]

        if entregas > 0 or ventas > 0:
            raise HTTPException(
                status_code=400,
                detail="No se puede eliminar la cotización porque tiene entregas o ventas asociadas"
            )

        cur.execute("""
            DELETE FROM cotizaciones
            WHERE id = %s
            RETURNING id;
        """, (cotizacion_id,))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Cotización no encontrada"
            )

        conn.commit()

        return {
            "mensaje": "Cotización eliminada correctamente",
            "id": fila[0]
        }

    finally:
        cur.close()
        conn.close()


# ============================================================
# ENTREGAS
# ============================================================

@app.get("/entregas", tags=["Entregas"])
def listar_entregas():

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT
                e.id,
                cl.nombre_empresa AS cliente,
                c.numero_cotizacion,
                e.fecha_entrega,
                e.estado,
                e.descripcion,
                e.observaciones
            FROM entregas e
            INNER JOIN clientes cl
                ON cl.id = e.cliente_id
            LEFT JOIN cotizaciones c
                ON c.id = e.cotizacion_id
            ORDER BY e.id;
        """)

        columnas = [desc[0] for desc in cur.description]
        resultados = cur.fetchall()

        return [
            dict(zip(columnas, fila))
            for fila in resultados
        ]

    finally:
        cur.close()
        conn.close()


@app.post("/entregas", tags=["Entregas"])
def crear_entrega(entrega: EntregaCreate):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT id
            FROM clientes
            WHERE id = %s;
        """, (entrega.cliente_id,))

        if not cur.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Cliente no encontrado"
            )

        if entrega.cotizacion_id is not None:

            cur.execute("""
                SELECT id
                FROM cotizaciones
                WHERE id = %s;
            """, (entrega.cotizacion_id,))

            if not cur.fetchone():
                raise HTTPException(
                    status_code=404,
                    detail="Cotización no encontrada"
                )

        cur.execute("""
            INSERT INTO entregas (
                cliente_id,
                cotizacion_id,
                fecha_entrega,
                estado,
                descripcion,
                observaciones
            )
            VALUES (%s, %s, %s, %s, %s, %s)
            RETURNING
                id,
                cliente_id,
                cotizacion_id,
                fecha_entrega,
                estado,
                descripcion,
                observaciones;
        """, (
            entrega.cliente_id,
            entrega.cotizacion_id,
            entrega.fecha_entrega,
            entrega.estado,
            entrega.descripcion,
            entrega.observaciones
        ))

        fila = cur.fetchone()
        conn.commit()

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.get("/entregas/{entrega_id}", tags=["Entregas"])
def obtener_entrega(entrega_id: int):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT
                e.id,
                cl.nombre_empresa AS cliente,
                c.numero_cotizacion,
                e.fecha_entrega,
                e.estado,
                e.descripcion,
                e.observaciones
            FROM entregas e
            INNER JOIN clientes cl
                ON cl.id = e.cliente_id
            LEFT JOIN cotizaciones c
                ON c.id = e.cotizacion_id
            WHERE e.id = %s;
        """, (entrega_id,))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Entrega no encontrada"
            )

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.put("/entregas/{entrega_id}", tags=["Entregas"])
def actualizar_entrega(
    entrega_id: int,
    entrega: EntregaUpdate
):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            UPDATE entregas
            SET
                cliente_id = COALESCE(%s, cliente_id),
                cotizacion_id = COALESCE(%s, cotizacion_id),
                fecha_entrega = COALESCE(%s, fecha_entrega),
                estado = COALESCE(%s, estado),
                descripcion = COALESCE(%s, descripcion),
                observaciones = COALESCE(%s, observaciones)
            WHERE id = %s
            RETURNING
                id,
                cliente_id,
                cotizacion_id,
                fecha_entrega,
                estado,
                descripcion,
                observaciones;
        """, (
            entrega.cliente_id,
            entrega.cotizacion_id,
            entrega.fecha_entrega,
            entrega.estado,
            entrega.descripcion,
            entrega.observaciones,
            entrega_id
        ))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Entrega no encontrada"
            )

        conn.commit()

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.delete("/entregas/{entrega_id}", tags=["Entregas"])
def eliminar_entrega(entrega_id: int):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            DELETE FROM entregas
            WHERE id = %s
            RETURNING id;
        """, (entrega_id,))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Entrega no encontrada"
            )

        conn.commit()

        return {
            "mensaje": "Entrega eliminada correctamente",
            "id": fila[0]
        }

    finally:
        cur.close()
        conn.close()


# ============================================================
# VENTAS
# ============================================================

@app.get("/ventas", tags=["Ventas"])
def listar_ventas():

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT
                v.id,
                v.numero_venta,
                cl.nombre_empresa AS cliente,
                c.numero_cotizacion,
                v.valor,
                v.estado,
                v.fecha_venta,
                v.observaciones,
                v.fecha_creacion
            FROM ventas v
            INNER JOIN cotizaciones c
                ON c.id = v.cotizacion_id
            INNER JOIN clientes cl
                ON cl.id = c.cliente_id
            ORDER BY v.id;
        """)

        columnas = [desc[0] for desc in cur.description]
        resultados = cur.fetchall()

        return [
            dict(zip(columnas, fila))
            for fila in resultados
        ]

    finally:
        cur.close()
        conn.close()


@app.post("/ventas", tags=["Ventas"])
def crear_venta(venta: VentaCreate):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT id
            FROM cotizaciones
            WHERE id = %s;
        """, (venta.cotizacion_id,))

        if not cur.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Cotización no encontrada"
            )

        cur.execute("""
            INSERT INTO ventas (
                cotizacion_id,
                numero_venta,
                valor,
                estado,
                observaciones
            )
            VALUES (%s, %s, %s, %s, %s)
            RETURNING
                id,
                cotizacion_id,
                numero_venta,
                valor,
                estado,
                fecha_venta,
                observaciones,
                fecha_creacion;
        """, (
            venta.cotizacion_id,
            venta.numero_venta,
            venta.valor,
            venta.estado,
            venta.observaciones
        ))

        fila = cur.fetchone()
        conn.commit()

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.get("/ventas/{venta_id}", tags=["Ventas"])
def obtener_venta(venta_id: int):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            SELECT
                v.id,
                v.numero_venta,
                cl.nombre_empresa AS cliente,
                c.numero_cotizacion,
                v.valor,
                v.estado,
                v.fecha_venta,
                v.observaciones,
                v.fecha_creacion
            FROM ventas v
            INNER JOIN cotizaciones c
                ON c.id = v.cotizacion_id
            INNER JOIN clientes cl
                ON cl.id = c.cliente_id
            WHERE v.id = %s;
        """, (venta_id,))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Venta no encontrada"
            )

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.put("/ventas/{venta_id}", tags=["Ventas"])
def actualizar_venta(
    venta_id: int,
    venta: VentaUpdate
):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            UPDATE ventas
            SET
                cotizacion_id = COALESCE(%s, cotizacion_id),
                numero_venta = COALESCE(%s, numero_venta),
                valor = COALESCE(%s, valor),
                estado = COALESCE(%s, estado),
                observaciones = COALESCE(%s, observaciones)
            WHERE id = %s
            RETURNING
                id,
                cotizacion_id,
                numero_venta,
                valor,
                estado,
                fecha_venta,
                observaciones,
                fecha_creacion;
        """, (
            venta.cotizacion_id,
            venta.numero_venta,
            venta.valor,
            venta.estado,
            venta.observaciones,
            venta_id
        ))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Venta no encontrada"
            )

        conn.commit()

        columnas = [desc[0] for desc in cur.description]

        return dict(zip(columnas, fila))

    finally:
        cur.close()
        conn.close()


@app.delete("/ventas/{venta_id}", tags=["Ventas"])
def eliminar_venta(venta_id: int):

    conn = get_connection()
    cur = conn.cursor()

    try:

        cur.execute("""
            DELETE FROM ventas
            WHERE id = %s
            RETURNING id;
        """, (venta_id,))

        fila = cur.fetchone()

        if not fila:
            raise HTTPException(
                status_code=404,
                detail="Venta no encontrada"
            )

        conn.commit()

        return {
            "mensaje": "Venta eliminada correctamente",
            "id": fila[0]
        }

    finally:
        cur.close()
        conn.close()

# =========================
# DASHBOARD
# =========================

@app.get("/dashboard", tags=["Dashboard"])
def dashboard():

    conn = get_connection()
    cur = conn.cursor()

    try:

        # ====================================================
        # CLIENTES
        # ====================================================

        cur.execute("""
            SELECT COUNT(*)
            FROM clientes;
        """)

        total_clientes = cur.fetchone()[0]


        # ====================================================
        # COTIZACIONES - RESUMEN GENERAL
        # ====================================================

        cur.execute("""
            SELECT
                COUNT(*),
                COALESCE(SUM(valor), 0)
            FROM cotizaciones;
        """)

        total_cotizaciones, valor_cotizaciones = cur.fetchone()


        # ====================================================
        # COTIZACIONES POR ESTADO
        # ====================================================

        cur.execute("""
            SELECT
                estado,
                COUNT(*) AS cantidad,
                COALESCE(SUM(valor), 0) AS valor_total
            FROM cotizaciones
            GROUP BY estado
            ORDER BY cantidad DESC;
        """)

        cotizaciones_por_estado = []

        for fila in cur.fetchall():

            cotizaciones_por_estado.append({
                "estado": fila[0],
                "cantidad": fila[1],
                "valor_total": float(fila[2])
            })


        # ====================================================
        # VALORES DEL PIPELINE
        # ====================================================

        cur.execute("""
            SELECT COALESCE(SUM(valor), 0)
            FROM cotizaciones
            WHERE LOWER(estado) LIKE '%pendiente%';
        """)

        valor_pipeline = cur.fetchone()[0]


        cur.execute("""
            SELECT COALESCE(SUM(valor), 0)
            FROM cotizaciones
            WHERE LOWER(estado) LIKE '%aprobada%';
        """)

        valor_aprobado = cur.fetchone()[0]


        cur.execute("""
            SELECT COALESCE(SUM(valor), 0)
            FROM cotizaciones
            WHERE LOWER(estado) LIKE '%perdida%';
        """)

        valor_perdido = cur.fetchone()[0]


        # ====================================================
        # CANTIDADES DE COTIZACIONES
        # ====================================================

        cur.execute("""
            SELECT COUNT(*)
            FROM cotizaciones
            WHERE LOWER(estado) LIKE '%pendiente%';
        """)

        cotizaciones_pendientes = cur.fetchone()[0]


        cur.execute("""
            SELECT COUNT(*)
            FROM cotizaciones
            WHERE LOWER(estado) LIKE '%aprobada%';
        """)

        cotizaciones_aprobadas = cur.fetchone()[0]


        cur.execute("""
            SELECT COUNT(*)
            FROM cotizaciones
            WHERE LOWER(estado) LIKE '%perdida%';
        """)

        cotizaciones_perdidas = cur.fetchone()[0]


        # ====================================================
        # VENTAS
        # ====================================================

        cur.execute("""
            SELECT
                COUNT(*),
                COALESCE(SUM(valor), 0)
            FROM ventas;
        """)

        total_ventas, valor_ventas = cur.fetchone()


        # ====================================================
        # VENTAS POR ESTADO
        # ====================================================

        cur.execute("""
            SELECT
                estado,
                COUNT(*) AS cantidad,
                COALESCE(SUM(valor), 0) AS valor_total
            FROM ventas
            GROUP BY estado
            ORDER BY cantidad DESC;
        """)

        ventas_por_estado = []

        for fila in cur.fetchall():

            ventas_por_estado.append({
                "estado": fila[0],
                "cantidad": fila[1],
                "valor_total": float(fila[2])
            })


        # ====================================================
        # ENTREGAS POR ESTADO
        # ====================================================

        cur.execute("""
            SELECT
                estado,
                COUNT(*) AS cantidad
            FROM entregas
            GROUP BY estado
            ORDER BY cantidad DESC;
        """)

        entregas_por_estado = []

        for fila in cur.fetchall():

            entregas_por_estado.append({
                "estado": fila[0],
                "cantidad": fila[1]
            })


        # ====================================================
        # ENTREGAS
        # ====================================================

        cur.execute("""
            SELECT COUNT(*)
            FROM entregas
            WHERE LOWER(estado) LIKE '%pendiente%';
        """)

        entregas_pendientes = cur.fetchone()[0]


        cur.execute("""
            SELECT COUNT(*)
            FROM entregas
            WHERE LOWER(estado) LIKE '%entregada%'
               OR LOWER(estado) LIKE '%realizada%';
        """)

        entregas_realizadas = cur.fetchone()[0]


        # ====================================================
        # CONVERSIÓN REAL
        #
        # Cotizaciones que tienen al menos una venta
        # ====================================================

        cur.execute("""
            SELECT COUNT(DISTINCT c.id)
            FROM cotizaciones c
            INNER JOIN ventas v
                ON v.cotizacion_id = c.id;
        """)

        cotizaciones_convertidas = cur.fetchone()[0]


        if total_cotizaciones > 0:

            porcentaje_conversion = round(
                (
                    cotizaciones_convertidas
                    / total_cotizaciones
                ) * 100,
                2
            )

        else:

            porcentaje_conversion = 0


        # ====================================================
        # VENTAS POR MES
        # ====================================================

        cur.execute("""
            SELECT
                TO_CHAR(fecha_venta, 'YYYY-MM') AS mes,
                COUNT(*) AS cantidad,
                COALESCE(SUM(valor), 0) AS valor_total
            FROM ventas
            GROUP BY TO_CHAR(fecha_venta, 'YYYY-MM')
            ORDER BY mes;
        """)

        ventas_por_mes = []

        for fila in cur.fetchall():

            ventas_por_mes.append({
                "mes": fila[0],
                "cantidad": fila[1],
                "valor_total": float(fila[2])
            })


        # ====================================================
        # RESPUESTA DEL DASHBOARD
        # ====================================================

        return {

            "clientes": {
                "total": total_clientes
            },

            "cotizaciones": {

                "total": total_cotizaciones,

                "valor_total": float(
                    valor_cotizaciones
                ),

                "pendientes": cotizaciones_pendientes,

                "aprobadas": cotizaciones_aprobadas,

                "perdidas": cotizaciones_perdidas,

                "convertidas": cotizaciones_convertidas,

                "por_estado": cotizaciones_por_estado
            },

            "pipeline": {

                "valor_total_cotizado": float(
                    valor_cotizaciones
                ),

                "valor_pendiente": float(
                    valor_pipeline
                ),

                "valor_aprobado": float(
                    valor_aprobado
                ),

                "valor_perdido": float(
                    valor_perdido
                )
            },

            "ventas": {

                "total": total_ventas,

                "valor_total": float(
                    valor_ventas
                ),

                "por_estado": ventas_por_estado,

                "por_mes": ventas_por_mes
            },

            "entregas": {

                "pendientes": entregas_pendientes,

                "realizadas": entregas_realizadas,

                "por_estado": entregas_por_estado
            },

            "indicadores": {

                "porcentaje_conversion": porcentaje_conversion,

                "cotizaciones_convertidas": cotizaciones_convertidas,

                "cotizaciones_totales": total_cotizaciones
            }
        }

    finally:

        cur.close()
        conn.close()

           finally:

        cur.close()
        conn.close()


# ============================================================
# ZORA - CONSULTA INTELIGENTE DEL CRM
# ============================================================

class ZoraConsulta(BaseModel):
    consulta: str


@app.post("/zora/consulta", tags=["ZORA"])
def zora_consulta(datos: ZoraConsulta):

    consulta = datos.consulta.strip().lower()

    if not consulta:
        return {
            "respuesta": "Escribe una pregunta para que ZORA pueda ayudarte."
        }

    conn = get_connection()
    cur = conn.cursor()

    try:

        # ====================================================
        # CLIENTES
        # ====================================================

        if (
            "cuántos clientes" in consulta
            or "cuantos clientes" in consulta
            or "total de clientes" in consulta
        ):

            cur.execute("""
                SELECT COUNT(*)
                FROM clientes;
            """)

            total = cur.fetchone()[0]

            return {
                "respuesta":
                    f"Actualmente tienes {total} clientes registrados en FiberCRM."
            }


        if (
            "lista de clientes" in consulta
            or "listar clientes" in consulta
            or "qué clientes" in consulta
            or "que clientes" in consulta
        ):

            cur.execute("""
                SELECT nombre_empresa
                FROM clientes
                ORDER BY nombre_empresa;
            """)

            clientes = [
                fila[0]
                for fila in cur.fetchall()
            ]

            if not clientes:
                return {
                    "respuesta":
                        "No hay clientes registrados actualmente."
                }

            nombres = ", ".join(clientes)

            return {
                "respuesta":
                    f"Los clientes registrados son: {nombres}."
            }


        # ====================================================
        # COTIZACIONES
        # ====================================================

        if (
            "cuántas cotizaciones" in consulta
            or "cuantas cotizaciones" in consulta
            or "total de cotizaciones" in consulta
        ):

            cur.execute("""
                SELECT COUNT(*)
                FROM cotizaciones;
            """)

            total = cur.fetchone()[0]

            return {
                "respuesta":
                    f"Actualmente tienes {total} cotizaciones registradas."
            }


        if (
            "cotizaciones pendientes" in consulta
            or "cotizaciones por aprobar" in consulta
            or "pendientes de aprobación" in consulta
            or "pendientes de aprobacion" in consulta
        ):

            cur.execute("""
                SELECT
                    COUNT(*),
                    COALESCE(SUM(valor), 0)
                FROM cotizaciones
                WHERE LOWER(estado) LIKE '%pendiente%';
            """)

            cantidad, valor = cur.fetchone()

            return {
                "respuesta":
                    f"Tienes {cantidad} cotizaciones pendientes de aprobación, "
                    f"por un valor total de {float(valor):,.0f} pesos."
            }


        if (
            "valor de las cotizaciones" in consulta
            or "valor total de las cotizaciones" in consulta
            or "cuánto tenemos cotizado" in consulta
            or "cuanto tenemos cotizado" in consulta
        ):

            cur.execute("""
                SELECT COALESCE(SUM(valor), 0)
                FROM cotizaciones;
            """)

            valor = cur.fetchone()[0]

            return {
                "respuesta":
                    f"El valor total actualmente cotizado es de "
                    f"{float(valor):,.0f} pesos."
            }


        if (
            "cotizaciones aprobadas" in consulta
            or "cuántas aprobadas" in consulta
            or "cuantas aprobadas" in consulta
        ):

            cur.execute("""
                SELECT
                    COUNT(*),
                    COALESCE(SUM(valor), 0)
                FROM cotizaciones
                WHERE LOWER(estado) LIKE '%aprobada%';
            """)

            cantidad, valor = cur.fetchone()

            return {
                "respuesta":
                    f"Tienes {cantidad} cotizaciones aprobadas, "
                    f"por un valor de {float(valor):,.0f} pesos."
            }


        # ====================================================
        # VENTAS
        # ====================================================

        if (
            "cuántas ventas" in consulta
            or "cuantas ventas" in consulta
            or "total de ventas" in consulta
        ):

            cur.execute("""
                SELECT COUNT(*)
                FROM ventas;
            """)

            total = cur.fetchone()[0]

            return {
                "respuesta":
                    f"Actualmente tienes {total} ventas registradas."
            }


        if (
            "cuánto hemos vendido" in consulta
            or "cuanto hemos vendido" in consulta
            or "valor de las ventas" in consulta
            or "valor total vendido" in consulta
        ):

            cur.execute("""
                SELECT COALESCE(SUM(valor), 0)
                FROM ventas;
            """)

            valor = cur.fetchone()[0]

            return {
                "respuesta":
                    f"El valor total de las ventas registradas es de "
                    f"{float(valor):,.0f} pesos."
            }


        # ====================================================
        # ENTREGAS
        # ====================================================

        if (
            "entregas pendientes" in consulta
            or "cuántas entregas pendientes" in consulta
            or "cuantas entregas pendientes" in consulta
        ):

            cur.execute("""
                SELECT COUNT(*)
                FROM entregas
                WHERE LOWER(estado) LIKE '%pendiente%';
            """)

            total = cur.fetchone()[0]

            return {
                "respuesta":
                    f"Tienes {total} entregas pendientes."
            }


        if (
            "entregas realizadas" in consulta
            or "entregas entregadas" in consulta
            or "cuántas entregas hemos realizado" in consulta
            or "cuantas entregas hemos realizado" in consulta
        ):

            cur.execute("""
                SELECT COUNT(*)
                FROM entregas
                WHERE LOWER(estado) LIKE '%entregada%'
                   OR LOWER(estado) LIKE '%realizada%';
            """)

            total = cur.fetchone()[0]

            return {
                "respuesta":
                    f"Tienes {total} entregas realizadas."
            }


        # ====================================================
        # RESUMEN GENERAL
        # ====================================================

        if (
            "resumen del crm" in consulta
            or "resumen general" in consulta
            or "resumen comercial" in consulta
            or "cómo está el crm" in consulta
            or "como esta el crm" in consulta
        ):

            cur.execute("""
                SELECT COUNT(*)
                FROM clientes;
            """)

            clientes = cur.fetchone()[0]

            cur.execute("""
                SELECT
                    COUNT(*),
                    COALESCE(SUM(valor), 0)
                FROM cotizaciones;
            """)

            cotizaciones, valor_cotizado = cur.fetchone()

            cur.execute("""
                SELECT
                    COUNT(*),
                    COALESCE(SUM(valor), 0)
                FROM ventas;
            """)

            ventas, valor_vendido = cur.fetchone()

            cur.execute("""
                SELECT COUNT(*)
                FROM entregas
                WHERE LOWER(estado) LIKE '%pendiente%';
            """)

            entregas = cur.fetchone()[0]

            return {
                "respuesta":
                    f"Resumen de FiberCRM: tienes {clientes} clientes, "
                    f"{cotizaciones} cotizaciones por un valor de "
                    f"{float(valor_cotizado):,.0f} pesos, "
                    f"{ventas} ventas por un valor de "
                    f"{float(valor_vendido):,.0f} pesos y "
                    f"{entregas} entregas pendientes."
            }


        # ====================================================
        # PREGUNTA NO RECONOCIDA
        # ====================================================

        return {
            "respuesta":
                "Todavía no tengo una respuesta específica para esa consulta. "
                "Puedo ayudarte actualmente con clientes, cotizaciones, ventas "
                "y entregas."
        }

    finally:

        cur.close()
        conn.close()