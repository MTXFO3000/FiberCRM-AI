from datetime import date, datetime
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from database.connection import get_connection
from pydantic import BaseModel

import os
import re
import unicodedata
from typing import Optional


# ============================================================
# CONFIGURACIÓN
# ============================================================

app = FastAPI(
    title="FiberCRM AI API",
    version="1.0.0",
)

cors_config = os.getenv(
    "CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173",
)

allow_origins = [
    origen.strip()
    for origen in cors_config.split(",")
    if origen.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=allow_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# ESTADOS PERMITIDOS
# ============================================================

ESTADOS_CLIENTE = {
    "Activo",
    "Inactivo",
}

ESTADOS_COTIZACION = {
    "Pendiente de aprobación",
    "Aprobada",
    "Perdida",
}

ESTADOS_VENTA = {
    "Pendiente",
    "En proceso",
    "Completada",
    "Cancelada",
}

ESTADOS_ENTREGA = {
    "Pendiente",
    "En proceso",
    "Realizada",
    "Cancelada",
}


# ============================================================
# MODELOS
# ============================================================

class ClienteCreate(BaseModel):
    nombre_empresa: str
    nit: Optional[str] = None
    ciudad: Optional[str] = None
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    correo: Optional[str] = None
    observaciones: Optional[str] = None


class ClienteUpdate(BaseModel):
    nombre_empresa: Optional[str] = None
    nit: Optional[str] = None
    ciudad: Optional[str] = None
    direccion: Optional[str] = None
    telefono: Optional[str] = None
    correo: Optional[str] = None
    estado: Optional[str] = None
    observaciones: Optional[str] = None


class CotizacionCreate(BaseModel):
    cliente_id: int
    numero_cotizacion: Optional[str] = None
    valor: Optional[float] = 0
    estado: Optional[str] = "Pendiente de aprobación"
    descripcion: Optional[str] = None
    fecha_cierre: Optional[str] = None
    observaciones: Optional[str] = None


class CotizacionUpdate(BaseModel):
    cliente_id: Optional[int] = None
    numero_cotizacion: Optional[str] = None
    valor: Optional[float] = None
    estado: Optional[str] = None
    descripcion: Optional[str] = None
    fecha_cierre: Optional[str] = None
    observaciones: Optional[str] = None


class EntregaCreate(BaseModel):
    cliente_id: int
    cotizacion_id: Optional[int] = None
    fecha_entrega: Optional[str] = None
    estado: str = "Pendiente"
    descripcion: Optional[str] = None
    observaciones: Optional[str] = None


class EntregaUpdate(BaseModel):
    cliente_id: Optional[int] = None
    cotizacion_id: Optional[int] = None
    fecha_entrega: Optional[str] = None
    estado: Optional[str] = None
    descripcion: Optional[str] = None
    observaciones: Optional[str] = None


class VentaCreate(BaseModel):
    cotizacion_id: int
    numero_venta: Optional[str] = None
    valor: float = 0
    estado: str = "Pendiente"
    observaciones: Optional[str] = None


class VentaUpdate(BaseModel):
    cotizacion_id: Optional[int] = None
    numero_venta: Optional[str] = None
    valor: Optional[float] = None
    estado: Optional[str] = None
    observaciones: Optional[str] = None


# ============================================================
# ZORA
# ============================================================

class ZoraConsulta(BaseModel):
    consulta: str


# ============================================================
# MEMORIA TEMPORAL DE ZORA
# ============================================================

ZORA_MEMORIA = []
ZORA_MAX_MEMORIA = 12

ZORA_CONTEXTO = {
    "tema": None,
    "cliente_id": None,
    "cliente_nombre": None,
    "accion_pendiente": None,
}


# ============================================================
# UTILIDADES GENERALES
# ============================================================

def normalizar_texto(texto: str) -> str:
    texto = (texto or "").strip().lower()

    texto = unicodedata.normalize(
        "NFD",
        texto,
    )

    texto = "".join(
        caracter
        for caracter in texto
        if unicodedata.category(caracter) != "Mn"
    )

    return texto


def normalizar_estado_cotizacion(
    estado: Optional[str],
) -> str:
    if not estado:
        return "Pendiente de aprobación"

    estado_limpio = estado.strip()

    equivalencias = {
        "Pendiente de aprobaci¢n":
            "Pendiente de aprobación",
        "Pendiente de aprobaci¾n":
            "Pendiente de aprobación",
        "Pendiente de aprobacion":
            "Pendiente de aprobación",
        "pendiente de aprobacion":
            "Pendiente de aprobación",
        "pendiente de aprobación":
            "Pendiente de aprobación",
        "Aprobada":
            "Aprobada",
        "aprobada":
            "Aprobada",
        "Perdida":
            "Perdida",
        "perdida":
            "Perdida",
    }

    resultado = equivalencias.get(
        estado_limpio,
        estado_limpio,
    )

    if resultado not in ESTADOS_COTIZACION:
        raise HTTPException(
            status_code=422,
            detail=(
                "Estado de cotización no válido. "
                "Los estados permitidos son: "
                "Pendiente de aprobación, "
                "Aprobada o Perdida."
            ),
        )

    return resultado


def validar_estado(
    estado: str,
    permitidos: set,
    nombre_campo: str,
) -> str:
    estado_limpio = (
        estado or ""
    ).strip()

    if estado_limpio not in permitidos:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Estado de {nombre_campo} no válido. "
                f"Estados permitidos: "
                f"{', '.join(sorted(permitidos))}."
            ),
        )

    return estado_limpio


def validar_fecha(
    valor: Optional[str],
    campo: str,
):
    if valor in (None, ""):
        return None

    try:
        return date.fromisoformat(valor)
    except ValueError:
        raise HTTPException(
            status_code=422,
            detail=(
                f"La fecha de {campo} no es válida. "
                "Utiliza el formato YYYY-MM-DD."
            ),
        )


def validar_valor(
    valor: Optional[float],
    campo: str = "valor",
):
    if valor is None:
        return None

    if valor < 0:
        raise HTTPException(
            status_code=422,
            detail=(
                f"El {campo} no puede ser negativo."
            ),
        )

    return valor


def validar_formato_cotizacion(
    numero: str,
) -> str:
    numero = numero.strip().upper()

    if not re.fullmatch(
        r"COT-\d{4}-\d{4}",
        numero,
    ):
        raise HTTPException(
            status_code=422,
            detail=(
                "El número de cotización debe tener "
                "el formato COT-AAAA-0000."
            ),
        )

    return numero


def validar_formato_venta(numero: str) -> str:
    numero = numero.strip().upper()

    if not re.fullmatch(
        r"V-\d{4}-\d{4}",
        numero,
    ):
        raise HTTPException(
            status_code=422,
            detail=(
                "El número de venta debe tener "
                "el formato V-AAAA-0000."
            ),
        )

    return numero


def formato_pesos(valor) -> str:
    try:
        valor = float(valor or 0)

        return f"${valor:,.0f}".replace(
            ",",
            ".",
        )

    except Exception:
        return "$0"


def guardar_memoria(
    usuario: str,
    respuesta: str,
):
    ZORA_MEMORIA.append(
        {
            "usuario": usuario,
            "zora": respuesta,
        }
    )

    if len(ZORA_MEMORIA) > ZORA_MAX_MEMORIA:
        del ZORA_MEMORIA[0]


def generar_numero_automatico(
    cur,
    tabla: str,
    columna: str,
    prefijo: str,
) -> str:

    anio = datetime.now().year

    lock_key = (
        f"fibercrm:{tabla}:{anio}"
    )

    cur.execute(
        """
        SELECT pg_advisory_xact_lock(
            hashtext(%s)
        );
        """,
        (lock_key,),
    )

    cur.execute(
        f"""
        SELECT {columna}
        FROM {tabla}
        WHERE {columna} LIKE %s;
        """,
        (f"{prefijo}-{anio}-%",),
    )

    numeros_usados = set()

    for fila in cur.fetchall():
        numero_existente = fila[0]

        if not numero_existente:
            continue

        encontrado = re.search(
            r"-(\d+)$",
            str(numero_existente),
        )

        if not encontrado:
            continue

        try:
            numero = int(
                encontrado.group(1)
            )

            if 1 <= numero <= 9999:
                numeros_usados.add(numero)

        except ValueError:
            continue

    siguiente = 1

    while siguiente in numeros_usados:
        siguiente += 1

    if siguiente > 9999:
        raise HTTPException(
            status_code=409,
            detail=(
                f"No hay consecutivos disponibles "
                f"para {prefijo}-{anio}."
            ),
        )

    return (
        f"{prefijo}-{anio}-{siguiente:04d}"
    )


# ============================================================
# SISTEMA
# ============================================================

@app.get("/", tags=["Sistema"])
def inicio():
    return {
        "mensaje": "Bienvenido a FiberCRM AI"
    }


@app.get("/health", tags=["Sistema"])
def health():
    return {
        "status": "ok",
        "service": "FiberCRM AI",
    }


@app.get("/db-test", tags=["Sistema"])
def db_test():
    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT nombre_empresa
            FROM clientes
            LIMIT 1;
            """
        )

        resultado = cur.fetchone()

        return {
            "conexion": "exitosa",
            "cliente": (
                resultado[0]
                if resultado
                else None
            ),
        }

    finally:
        cur.close()
        conn.close()


# ============================================================
# CLIENTES
# ============================================================

@app.get(
    "/clientes",
    tags=["Clientes"],
)
def listar_clientes():

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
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
            ORDER BY nombre_empresa;
            """
        )

        clientes = cur.fetchall()

        return [
            {
                "id": cliente[0],
                "nombre_empresa": cliente[1],
                "nit": cliente[2],
                "ciudad": cliente[3],
                "direccion": cliente[4],
                "telefono": cliente[5],
                "correo": cliente[6],
                "estado": cliente[7],
                "observaciones": cliente[8],
                "fecha_creacion": cliente[9],
            }
            for cliente in clientes
        ]

    finally:
        cur.close()
        conn.close()


@app.post(
    "/clientes",
    tags=["Clientes"],
)
def crear_cliente(cliente: ClienteCreate):

    conn = get_connection()
    cur = conn.cursor()

    try:
        nombre_empresa = (
            cliente.nombre_empresa.strip()
        )

        if not nombre_empresa:
            raise HTTPException(
                status_code=422,
                detail=(
                    "El nombre de la empresa "
                    "es obligatorio."
                ),
            )

        cur.execute(
            """
            SELECT id, nombre_empresa
            FROM clientes
            WHERE LOWER(
                TRIM(nombre_empresa)
            ) = LOWER(TRIM(%s))
            LIMIT 1;
            """,
            (nombre_empresa,),
        )

        existente = cur.fetchone()

        if existente:
            raise HTTPException(
                status_code=409,
                detail=(
                    f"El cliente "
                    f"'{existente[1]}' "
                    "ya existe en FiberCRM."
                ),
            )

        nit = (
            cliente.nit.strip()
            if cliente.nit
            else None
        )

        if nit:
            cur.execute(
                """
                SELECT id, nombre_empresa
                FROM clientes
                WHERE LOWER(TRIM(nit))
                    = LOWER(TRIM(%s))
                LIMIT 1;
                """,
                (nit,),
            )

            nit_existente = cur.fetchone()

            if nit_existente:
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Ya existe un cliente "
                        f"con el NIT {nit}."
                    ),
                )

        cur.execute(
            """
            INSERT INTO clientes (
                nombre_empresa,
                nit,
                ciudad,
                direccion,
                telefono,
                correo,
                observaciones
            )
            VALUES (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            RETURNING id;
            """,
            (
                nombre_empresa,
                nit,
                (
                    cliente.ciudad.strip()
                    if cliente.ciudad
                    else None
                ),
                (
                    cliente.direccion.strip()
                    if cliente.direccion
                    else None
                ),
                (
                    cliente.telefono.strip()
                    if cliente.telefono
                    else None
                ),
                (
                    cliente.correo.strip()
                    if cliente.correo
                    else None
                ),
                (
                    cliente.observaciones.strip()
                    if cliente.observaciones
                    else None
                ),
            ),
        )

        nuevo_id = cur.fetchone()[0]

        conn.commit()

        return {
            "mensaje":
                "Cliente creado correctamente",
            "id": nuevo_id,
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                f"No se pudo crear el cliente: "
                f"{str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


@app.get(
    "/clientes/{cliente_id}",
    tags=["Clientes"],
)
def obtener_cliente(cliente_id: int):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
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
            """,
            (cliente_id,),
        )

        cliente = cur.fetchone()

        if not cliente:
            raise HTTPException(
                status_code=404,
                detail="Cliente no encontrado",
            )

        return {
            "id": cliente[0],
            "nombre_empresa": cliente[1],
            "nit": cliente[2],
            "ciudad": cliente[3],
            "direccion": cliente[4],
            "telefono": cliente[5],
            "correo": cliente[6],
            "estado": cliente[7],
            "observaciones": cliente[8],
            "fecha_creacion": cliente[9],
        }

    finally:
        cur.close()
        conn.close()


@app.put(
    "/clientes/{cliente_id}",
    tags=["Clientes"],
)
def actualizar_cliente(
    cliente_id: int,
    cliente: ClienteUpdate,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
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
            """,
            (cliente_id,),
        )

        actual = cur.fetchone()

        if not actual:
            raise HTTPException(
                status_code=404,
                detail="Cliente no encontrado",
            )

        datos = cliente.model_dump(
            exclude_unset=True
        )

        campos = []
        valores = []

        if "nombre_empresa" in datos:
            nombre = (
                datos["nombre_empresa"] or ""
            ).strip()

            if not nombre:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "El nombre de la empresa "
                        "no puede quedar vacío."
                    ),
                )

            cur.execute(
                """
                SELECT id
                FROM clientes
                WHERE LOWER(
                    TRIM(nombre_empresa)
                ) = LOWER(TRIM(%s))
                AND id <> %s
                LIMIT 1;
                """,
                (nombre, cliente_id),
            )

            if cur.fetchone():
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "Ya existe otro cliente "
                        "con ese nombre."
                    ),
                )

            campos.append(
                "nombre_empresa = %s"
            )
            valores.append(nombre)

        for campo in [
            "nit",
            "ciudad",
            "direccion",
            "telefono",
            "correo",
            "observaciones",
        ]:
            if campo in datos:
                valor = datos[campo]

                if isinstance(valor, str):
                    valor = (
                        valor.strip()
                        or None
                    )

                campos.append(
                    f"{campo} = %s"
                )
                valores.append(valor)

        if "estado" in datos:
            estado = (
                datos["estado"] or ""
            ).strip()

            estado = validar_estado(
                estado,
                ESTADOS_CLIENTE,
                "cliente",
            )

            campos.append(
                "estado = %s"
            )
            valores.append(estado)

        if not campos:
            return {
                "mensaje":
                    "No había cambios para guardar.",
                "cliente": {
                    "id": actual[0],
                    "nombre_empresa": actual[1],
                    "nit": actual[2],
                    "ciudad": actual[3],
                    "direccion": actual[4],
                    "telefono": actual[5],
                    "correo": actual[6],
                    "estado": actual[7],
                    "observaciones": actual[8],
                    "fecha_creacion": actual[9],
                },
            }

        valores.append(cliente_id)

        cur.execute(
            f"""
            UPDATE clientes
            SET {", ".join(campos)}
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
            """,
            tuple(valores),
        )

        cliente_actualizado = cur.fetchone()

        conn.commit()

        return {
            "mensaje":
                "Cliente actualizado correctamente",
            "cliente": {
                "id":
                    cliente_actualizado[0],
                "nombre_empresa":
                    cliente_actualizado[1],
                "nit":
                    cliente_actualizado[2],
                "ciudad":
                    cliente_actualizado[3],
                "direccion":
                    cliente_actualizado[4],
                "telefono":
                    cliente_actualizado[5],
                "correo":
                    cliente_actualizado[6],
                "estado":
                    cliente_actualizado[7],
                "observaciones":
                    cliente_actualizado[8],
                "fecha_creacion":
                    cliente_actualizado[9],
            },
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "No se pudo actualizar "
                f"el cliente: {str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


@app.delete(
    "/clientes/{cliente_id}",
    tags=["Clientes"],
)
def eliminar_cliente(cliente_id: int):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id, nombre_empresa
            FROM clientes
            WHERE id = %s;
            """,
            (cliente_id,),
        )

        cliente = cur.fetchone()

        if not cliente:
            raise HTTPException(
                status_code=404,
                detail="Cliente no encontrado",
            )

        cur.execute(
            """
            SELECT COUNT(*)
            FROM cotizaciones
            WHERE cliente_id = %s;
            """,
            (cliente_id,),
        )

        if cur.fetchone()[0] > 0:
            raise HTTPException(
                status_code=409,
                detail=(
                    "No se puede eliminar el cliente "
                    "porque tiene cotizaciones asociadas."
                ),
            )

        cur.execute(
            """
            SELECT COUNT(*)
            FROM entregas
            WHERE cliente_id = %s;
            """,
            (cliente_id,),
        )

        if cur.fetchone()[0] > 0:
            raise HTTPException(
                status_code=409,
                detail=(
                    "No se puede eliminar el cliente "
                    "porque tiene entregas asociadas."
                ),
            )

        cur.execute(
            """
            DELETE FROM clientes
            WHERE id = %s;
            """,
            (cliente_id,),
        )

        conn.commit()

        return {
            "mensaje":
                "Cliente eliminado correctamente",
            "id": cliente_id,
            "nombre_empresa": cliente[1],
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                f"No se pudo eliminar el cliente: "
                f"{str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


# ============================================================
# COTIZACIONES
# ============================================================

@app.get(
    "/cotizaciones",
    tags=["Cotizaciones"],
)
def listar_cotizaciones():

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                co.id,
                co.numero_cotizacion,
                co.cliente_id,
                c.nombre_empresa,
                co.valor,
                co.estado,
                co.fecha_cotizacion,
                co.descripcion,
                co.fecha_cierre,
                co.observaciones
            FROM cotizaciones co
            INNER JOIN clientes c
                ON co.cliente_id = c.id
            ORDER BY co.id;
            """
        )

        cotizaciones = cur.fetchall()

        return [
            {
                "id": cotizacion[0],
                "numero_cotizacion":
                    cotizacion[1],
                "cliente_id":
                    cotizacion[2],
                "cliente":
                    cotizacion[3],
                "valor":
                    float(cotizacion[4]),
                "estado":
                    normalizar_estado_cotizacion(
                        cotizacion[5]
                    ),
                "fecha_cotizacion":
                    cotizacion[6],
                "descripcion":
                    cotizacion[7],
                "fecha_cierre":
                    cotizacion[8],
                "observaciones":
                    cotizacion[9],
            }
            for cotizacion in cotizaciones
        ]

    finally:
        cur.close()
        conn.close()


@app.post(
    "/cotizaciones",
    tags=["Cotizaciones"],
)
def crear_cotizacion(
    cotizacion: CotizacionCreate,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        valor_cotizacion = (
            float(cotizacion.valor)
            if cotizacion.valor is not None
            else 0
        )

        if valor_cotizacion < 0:
            raise HTTPException(
                status_code=422,
                detail=(
                     "El valor de la cotización "
                     "no puede ser negativo."
                ),
              )

        cur.execute(
            """
            SELECT id
            FROM clientes
            WHERE id = %s;
            """,
            (cotizacion.cliente_id,),
        )

        if not cur.fetchone():
            raise HTTPException(
                status_code=404,
                detail="El cliente no existe.",
            )

        estado = (
            normalizar_estado_cotizacion(
                cotizacion.estado
            )
        )

        fecha_cierre = validar_fecha(
            cotizacion.fecha_cierre,
            "cierre",
        )

        numero_cotizacion = (
            cotizacion.numero_cotizacion.strip()
            if cotizacion.numero_cotizacion
            else ""
        )

        if numero_cotizacion:
            numero_cotizacion = (
                validar_formato_cotizacion(
                    numero_cotizacion
                )
            )
        else:
            numero_cotizacion = (
                generar_numero_automatico(
                    cur,
                    "cotizaciones",
                    "numero_cotizacion",
                    "COT",
                )
            )

        cur.execute(
            """
            SELECT id
            FROM cotizaciones
            WHERE UPPER(
                numero_cotizacion
            ) = UPPER(%s)
            LIMIT 1;
            """,
            (numero_cotizacion,),
        )

        if cur.fetchone():
            raise HTTPException(
                status_code=409,
                detail=(
                    f"La cotización "
                    f"{numero_cotizacion} "
                    "ya existe."
                ),
            )

        cur.execute(
            """
            INSERT INTO cotizaciones (
                cliente_id,
                numero_cotizacion,
                valor,
                estado,
                descripcion,
                fecha_cierre,
                observaciones
            )
            VALUES (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            RETURNING id;
            """,
            (
                cotizacion.cliente_id,
                numero_cotizacion,
                valor_cotizacion,
                estado,
                (
                    cotizacion.descripcion.strip()
                    if cotizacion.descripcion
                    else None
                ),
                fecha_cierre,
                (
                    cotizacion.observaciones.strip()
                    if cotizacion.observaciones
                    else None
                ),
            ),
        )

        nuevo_id = cur.fetchone()[0]

        conn.commit()

        return {
            "mensaje":
                "Cotización creada correctamente",
            "id": nuevo_id,
            "numero_cotizacion":
                numero_cotizacion,
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        print(
            "ERROR REAL CREANDO COTIZACION:",
            repr(e)
        )

        raise HTTPException(
            status_code=500,
            detail=(
                "ERROR REAL CREANDO COTIZACION: "
                f"{str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


@app.get(
    "/cotizaciones/{cotizacion_id}",
    tags=["Cotizaciones"],
)
def obtener_cotizacion(
    cotizacion_id: int,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                co.id,
                co.numero_cotizacion,
                c.nombre_empresa,
                co.cliente_id,
                co.valor,
                co.estado,
                co.fecha_cotizacion,
                co.descripcion,
                co.fecha_cierre,
                co.observaciones
            FROM cotizaciones co
            INNER JOIN clientes c
                ON co.cliente_id = c.id
            WHERE co.id = %s;
            """,
            (cotizacion_id,),
        )

        cotizacion = cur.fetchone()

        if not cotizacion:
            raise HTTPException(
                status_code=404,
                detail="Cotización no encontrada",
            )

        return {
            "id": cotizacion[0],
            "numero_cotizacion":
                cotizacion[1],
            "cliente":
                cotizacion[2],
            "cliente_id":
                cotizacion[3],
            "valor":
                float(cotizacion[4]),
            "estado":
                normalizar_estado_cotizacion(
                    cotizacion[5]
                ),
            "fecha_cotizacion":
                cotizacion[6],
            "descripcion":
                cotizacion[7],
            "fecha_cierre":
                cotizacion[8],
            "observaciones":
                cotizacion[9],
        }

    finally:
        cur.close()
        conn.close()


@app.put(
    "/cotizaciones/{cotizacion_id}",
    tags=["Cotizaciones"],
)
def actualizar_cotizacion(
    cotizacion_id: int,
    cotizacion: CotizacionUpdate,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                id,
                cliente_id,
                numero_cotizacion,
                valor,
                estado,
                fecha_cierre
            FROM cotizaciones
            WHERE id = %s;
            """,
            (cotizacion_id,),
        )

        actual = cur.fetchone()

        if not actual:
            raise HTTPException(
                status_code=404,
                detail="Cotización no encontrada",
            )

        datos = cotizacion.model_dump(
            exclude_unset=True
        )

        campos = []
        valores = []

        if "cliente_id" in datos:
            if datos["cliente_id"] is not None:
                cur.execute(
                    """
                    SELECT id
                    FROM clientes
                    WHERE id = %s;
                    """,
                    (datos["cliente_id"],),
                )

                if not cur.fetchone():
                    raise HTTPException(
                        status_code=404,
                        detail=(
                            "El nuevo cliente "
                            "no existe."
                        ),
                    )

            campos.append(
                "cliente_id = %s"
            )
            valores.append(
                datos["cliente_id"]
            )

        if "numero_cotizacion" in datos:
            numero = (
                datos["numero_cotizacion"]
                or ""
            ).strip()

            if not numero:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "El número de cotización "
                        "no puede quedar vacío."
                    ),
                )

            numero = (
                validar_formato_cotizacion(
                    numero
                )
            )

            cur.execute(
                """
                SELECT id
                FROM cotizaciones
                WHERE UPPER(
                    numero_cotizacion
                ) = UPPER(%s)
                AND id <> %s
                LIMIT 1;
                """,
                (
                    numero,
                    cotizacion_id,
                ),
            )

            if cur.fetchone():
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"La cotización "
                        f"{numero} ya existe."
                    ),
                )

            campos.append(
                "numero_cotizacion = %s"
            )
            valores.append(numero)

        if "valor" in datos:
            valor = validar_valor(
                datos["valor"],
                "valor de la cotización",
            )

            campos.append(
                "valor = %s"
            )
            valores.append(valor)

        if "estado" in datos:
            estado = (
                normalizar_estado_cotizacion(
                    datos["estado"]
                )
            )

            campos.append(
                "estado = %s"
            )
            valores.append(estado)

        if "descripcion" in datos:
            descripcion = datos[
                "descripcion"
            ]

            if isinstance(
                descripcion,
                str,
            ):
                descripcion = (
                    descripcion.strip()
                    or None
                )

            campos.append(
                "descripcion = %s"
            )
            valores.append(
                descripcion
            )

        if "fecha_cierre" in datos:
            fecha_cierre = validar_fecha(
                datos["fecha_cierre"],
                "cierre",
            )

            campos.append(
                "fecha_cierre = %s"
            )
            valores.append(
                fecha_cierre
            )

        if "observaciones" in datos:
            observaciones = datos[
                "observaciones"
            ]

            if isinstance(
                observaciones,
                str,
            ):
                observaciones = (
                    observaciones.strip()
                    or None
                )

            campos.append(
                "observaciones = %s"
            )
            valores.append(
                observaciones
            )

        if not campos:
            return {
                "mensaje":
                    "No había cambios para guardar."
            }

        valores.append(cotizacion_id)

        cur.execute(
            f"""
            UPDATE cotizaciones
            SET {", ".join(campos)}
            WHERE id = %s
            RETURNING
                id,
                numero_cotizacion,
                cliente_id,
                valor,
                estado,
                fecha_cotizacion,
                descripcion,
                fecha_cierre,
                observaciones;
            """,
            tuple(valores),
        )

        actualizada = cur.fetchone()

        conn.commit()

        return {
            "mensaje":
                "Cotización actualizada correctamente",
            "cotizacion": {
                "id":
                    actualizada[0],
                "numero_cotizacion":
                    actualizada[1],
                "cliente_id":
                    actualizada[2],
                "valor":
                    float(actualizada[3]),
                "estado":
                    normalizar_estado_cotizacion(
                        actualizada[4]
                    ),
                "fecha_cotizacion":
                    actualizada[5],
                "descripcion":
                    actualizada[6],
                "fecha_cierre":
                    actualizada[7],
                "observaciones":
                    actualizada[8],
            },
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "No se pudo actualizar "
                f"la cotización: {str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


@app.delete(
    "/cotizaciones/{cotizacion_id}",
    tags=["Cotizaciones"],
)
def eliminar_cotizacion(
    cotizacion_id: int,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id, numero_cotizacion
            FROM cotizaciones
            WHERE id = %s;
            """,
            (cotizacion_id,),
        )

        cotizacion = cur.fetchone()

        if not cotizacion:
            raise HTTPException(
                status_code=404,
                detail="Cotización no encontrada",
            )

        cur.execute(
            """
            SELECT COUNT(*)
            FROM entregas
            WHERE cotizacion_id = %s;
            """,
            (cotizacion_id,),
        )

        if cur.fetchone()[0] > 0:
            raise HTTPException(
                status_code=409,
                detail=(
                    "No se puede eliminar la cotización "
                    "porque tiene entregas asociadas."
                ),
            )

        cur.execute(
            """
            SELECT COUNT(*)
            FROM ventas
            WHERE cotizacion_id = %s;
            """,
            (cotizacion_id,),
        )

        if cur.fetchone()[0] > 0:
            raise HTTPException(
                status_code=409,
                detail=(
                    "No se puede eliminar la cotización "
                    "porque tiene ventas asociadas."
                ),
            )

        cur.execute(
            """
            DELETE FROM cotizaciones
            WHERE id = %s;
            """,
            (cotizacion_id,),
        )

        conn.commit()

        return {
            "mensaje":
                "Cotización eliminada correctamente",
            "id": cotizacion_id,
            "numero_cotizacion":
                cotizacion[1],
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "No se pudo eliminar la cotización: "
                f"{str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


# ============================================================
# ENTREGAS
# ============================================================

@app.get(
    "/entregas",
    tags=["Entregas"],
)
def listar_entregas():

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                e.id,
                e.cliente_id,
                c.nombre_empresa,
                e.cotizacion_id,
                co.numero_cotizacion,
                e.fecha_entrega,
                e.estado,
                e.descripcion,
                e.observaciones,
                e.fecha_creacion
            FROM entregas e
            INNER JOIN clientes c
                ON e.cliente_id = c.id
            LEFT JOIN cotizaciones co
                ON e.cotizacion_id = co.id
            ORDER BY e.id;
            """
        )

        entregas = cur.fetchall()

        return [
            {
                "id": entrega[0],
                "cliente_id": entrega[1],
                "cliente": entrega[2],
                "cotizacion_id": entrega[3],
                "numero_cotizacion":
                    entrega[4],
                "fecha_entrega":
                    entrega[5],
                "estado":
                    entrega[6],
                "descripcion":
                    entrega[7],
                "observaciones":
                    entrega[8],
                "fecha_creacion":
                    entrega[9],
            }
            for entrega in entregas
        ]

    finally:
        cur.close()
        conn.close()


@app.post(
    "/entregas",
    tags=["Entregas"],
)
def crear_entrega(
    entrega: EntregaCreate,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        validar_estado(
            entrega.estado,
            ESTADOS_ENTREGA,
            "entrega",
        )

        fecha_entrega = validar_fecha(
            entrega.fecha_entrega,
            "entrega",
        )

        cur.execute(
            """
            SELECT id
            FROM clientes
            WHERE id = %s;
            """,
            (entrega.cliente_id,),
        )

        if not cur.fetchone():
            raise HTTPException(
                status_code=404,
                detail="El cliente no existe.",
            )

        if entrega.cotizacion_id:
            cur.execute(
                """
                SELECT cliente_id
                FROM cotizaciones
                WHERE id = %s;
                """,
                (entrega.cotizacion_id,),
            )

            cotizacion = cur.fetchone()

            if not cotizacion:
                raise HTTPException(
                    status_code=404,
                    detail=(
                        "La cotización "
                        "no existe."
                    ),
                )

            if (
                cotizacion[0]
                != entrega.cliente_id
            ):
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "La cotización seleccionada "
                        "no pertenece al cliente indicado."
                    ),
                )

        cur.execute(
            """
            INSERT INTO entregas (
                cliente_id,
                cotizacion_id,
                fecha_entrega,
                estado,
                descripcion,
                observaciones
            )
            VALUES (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s
            )
            RETURNING id;
            """,
            (
                entrega.cliente_id,
                entrega.cotizacion_id,
                fecha_entrega,
                entrega.estado,
                (
                    entrega.descripcion.strip()
                    if entrega.descripcion
                    else None
                ),
                (
                    entrega.observaciones.strip()
                    if entrega.observaciones
                    else None
                ),
            ),
        )

        nuevo_id = cur.fetchone()[0]

        conn.commit()

        return {
            "mensaje":
                "Entrega creada correctamente",
            "id": nuevo_id,
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "No se pudo crear la entrega: "
                f"{str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


@app.get(
    "/entregas/{entrega_id}",
    tags=["Entregas"],
)
def obtener_entrega(
    entrega_id: int,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                e.id,
                e.cliente_id,
                c.nombre_empresa,
                e.cotizacion_id,
                co.numero_cotizacion,
                e.fecha_entrega,
                e.estado,
                e.descripcion,
                e.observaciones,
                e.fecha_creacion
            FROM entregas e
            INNER JOIN clientes c
                ON e.cliente_id = c.id
            LEFT JOIN cotizaciones co
                ON e.cotizacion_id = co.id
            WHERE e.id = %s;
            """,
            (entrega_id,),
        )

        entrega = cur.fetchone()

        if not entrega:
            raise HTTPException(
                status_code=404,
                detail="Entrega no encontrada",
            )

        return {
            "id": entrega[0],
            "cliente_id": entrega[1],
            "cliente": entrega[2],
            "cotizacion_id": entrega[3],
            "numero_cotizacion":
                entrega[4],
            "fecha_entrega":
                entrega[5],
            "estado":
                entrega[6],
            "descripcion":
                entrega[7],
            "observaciones":
                entrega[8],
            "fecha_creacion":
                entrega[9],
        }

    finally:
        cur.close()
        conn.close()


@app.put(
    "/entregas/{entrega_id}",
    tags=["Entregas"],
)
def actualizar_entrega(
    entrega_id: int,
    entrega: EntregaUpdate,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                id,
                cliente_id,
                cotizacion_id,
                fecha_entrega,
                estado,
                descripcion,
                observaciones
            FROM entregas
            WHERE id = %s;
            """,
            (entrega_id,),
        )

        actual = cur.fetchone()

        if not actual:
            raise HTTPException(
                status_code=404,
                detail="Entrega no encontrada",
            )

        datos = entrega.model_dump(
            exclude_unset=True
        )

        nuevo_cliente_id = (
            datos.get(
                "cliente_id",
                actual[1],
            )
        )

        nuevo_cotizacion_id = (
            datos.get(
                "cotizacion_id",
                actual[2],
            )
        )

        if nuevo_cliente_id is not None:
            cur.execute(
                """
                SELECT id
                FROM clientes
                WHERE id = %s;
                """,
                (nuevo_cliente_id,),
            )

            if not cur.fetchone():
                raise HTTPException(
                    status_code=404,
                    detail=(
                        "El cliente indicado "
                        "no existe."
                    ),
                )

        if nuevo_cotizacion_id is not None:
            cur.execute(
                """
                SELECT cliente_id
                FROM cotizaciones
                WHERE id = %s;
                """,
                (nuevo_cotizacion_id,),
            )

            cotizacion = cur.fetchone()

            if not cotizacion:
                raise HTTPException(
                    status_code=404,
                    detail=(
                        "La cotización indicada "
                        "no existe."
                    ),
                )

            if (
                cotizacion[0]
                != nuevo_cliente_id
            ):
                raise HTTPException(
                    status_code=409,
                    detail=(
                        "La cotización seleccionada "
                        "no pertenece al cliente indicado."
                    ),
                )

        campos = []
        valores = []

        if "cliente_id" in datos:
            campos.append(
                "cliente_id = %s"
            )
            valores.append(
                datos["cliente_id"]
            )

        if "cotizacion_id" in datos:
            campos.append(
                "cotizacion_id = %s"
            )
            valores.append(
                datos["cotizacion_id"]
            )

        if "fecha_entrega" in datos:
            fecha_entrega = validar_fecha(
                datos["fecha_entrega"],
                "entrega",
            )

            campos.append(
                "fecha_entrega = %s"
            )
            valores.append(
                fecha_entrega
            )

        if "estado" in datos:
            estado = validar_estado(
                datos["estado"],
                ESTADOS_ENTREGA,
                "entrega",
            )

            campos.append(
                "estado = %s"
            )
            valores.append(estado)

        if "descripcion" in datos:
            descripcion = datos[
                "descripcion"
            ]

            if isinstance(
                descripcion,
                str,
            ):
                descripcion = (
                    descripcion.strip()
                    or None
                )

            campos.append(
                "descripcion = %s"
            )
            valores.append(
                descripcion
            )

        if "observaciones" in datos:
            observaciones = datos[
                "observaciones"
            ]

            if isinstance(
                observaciones,
                str,
            ):
                observaciones = (
                    observaciones.strip()
                    or None
                )

            campos.append(
                "observaciones = %s"
            )
            valores.append(
                observaciones
            )

        if not campos:
            return {
                "mensaje":
                    "No había cambios para guardar."
            }

        valores.append(entrega_id)

        cur.execute(
            f"""
            UPDATE entregas
            SET {", ".join(campos)}
            WHERE id = %s
            RETURNING
                id,
                cliente_id,
                cotizacion_id,
                fecha_entrega,
                estado,
                descripcion,
                observaciones,
                fecha_creacion;
            """,
            tuple(valores),
        )

        actualizada = cur.fetchone()

        conn.commit()

        return {
            "mensaje":
                "Entrega actualizada correctamente",
            "entrega": {
                "id":
                    actualizada[0],
                "cliente_id":
                    actualizada[1],
                "cotizacion_id":
                    actualizada[2],
                "fecha_entrega":
                    actualizada[3],
                "estado":
                    actualizada[4],
                "descripcion":
                    actualizada[5],
                "observaciones":
                    actualizada[6],
                "fecha_creacion":
                    actualizada[7],
            },
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "No se pudo actualizar "
                f"la entrega: {str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


@app.delete(
    "/entregas/{entrega_id}",
    tags=["Entregas"],
)
def eliminar_entrega(
    entrega_id: int,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id, fecha_entrega
            FROM entregas
            WHERE id = %s;
            """,
            (entrega_id,),
        )

        entrega = cur.fetchone()

        if not entrega:
            raise HTTPException(
                status_code=404,
                detail="Entrega no encontrada",
            )

        cur.execute(
            """
            DELETE FROM entregas
            WHERE id = %s;
            """,
            (entrega_id,),
        )

        conn.commit()

        return {
            "mensaje":
                "Entrega eliminada correctamente",
            "id": entrega_id,
            "fecha_entrega":
                entrega[1],
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "No se pudo eliminar la entrega: "
                f"{str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


# ============================================================
# VENTAS
# ============================================================

@app.get(
    "/ventas",
    tags=["Ventas"],
)
def listar_ventas():

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                v.id,
                v.numero_venta,
                c.id AS cliente_id,
                c.nombre_empresa,
                co.id AS cotizacion_id,
                co.numero_cotizacion,
                v.valor,
                v.estado,
                v.fecha_venta,
                v.observaciones,
                v.fecha_creacion
            FROM ventas v
            INNER JOIN cotizaciones co
                ON v.cotizacion_id = co.id
            INNER JOIN clientes c
                ON co.cliente_id = c.id
            ORDER BY v.id;
            """
        )

        ventas = cur.fetchall()

        return [
            {
                "id": venta[0],
                "numero_venta":
                    venta[1],
                "cliente_id":
                    venta[2],
                "cliente":
                    venta[3],
                "cotizacion_id":
                    venta[4],
                "numero_cotizacion":
                    venta[5],
                "valor":
                    float(venta[6]),
                "estado":
                    venta[7],
                "fecha_venta":
                    venta[8],
                "observaciones":
                    venta[9],
                "fecha_creacion":
                    venta[10],
            }
            for venta in ventas
        ]

    finally:
        cur.close()
        conn.close()


@app.post(
    "/ventas",
    tags=["Ventas"],
)
def crear_venta(
    venta: VentaCreate,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        validar_valor(
            venta.valor,
            "valor de la venta",
        )

        estado = validar_estado(
            venta.estado,
            ESTADOS_VENTA,
            "venta",
        )

        cur.execute(
            """
            SELECT id
            FROM cotizaciones
            WHERE id = %s;
            """,
            (venta.cotizacion_id,),
        )

        if not cur.fetchone():
            raise HTTPException(
                status_code=404,
                detail=(
                    "La cotización "
                    "no existe."
                ),
            )

        numero_venta = (
            venta.numero_venta.strip()
            if venta.numero_venta
            else ""
        )

        if numero_venta:
            numero_venta = (
                validar_formato_venta(
                    numero_venta
                )
            )
        else:
            numero_venta = (
                generar_numero_automatico(
                    cur,
                    "ventas",
                    "numero_venta",
                    "V",
                )
            )

        cur.execute(
            """
            SELECT id
            FROM ventas
            WHERE UPPER(numero_venta)
                = UPPER(%s)
            LIMIT 1;
            """,
            (numero_venta,),
        )

        if cur.fetchone():
            raise HTTPException(
                status_code=409,
                detail=(
                    f"La venta "
                    f"{numero_venta} ya existe."
                ),
            )

        cur.execute(
            """
            INSERT INTO ventas (
                cotizacion_id,
                numero_venta,
                valor,
                estado,
                observaciones
            )
            VALUES (
                %s,
                %s,
                %s,
                %s,
                %s
            )
            RETURNING id;
            """,
            (
                venta.cotizacion_id,
                numero_venta,
                venta.valor,
                estado,
                (
                    venta.observaciones.strip()
                    if venta.observaciones
                    else None
                ),
            ),
        )

        nuevo_id = cur.fetchone()[0]

        conn.commit()

        return {
            "mensaje":
                "Venta creada correctamente",
            "id": nuevo_id,
            "numero_venta":
                numero_venta,
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "No se pudo crear la venta: "
                f"{str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


@app.get(
    "/ventas/{venta_id}",
    tags=["Ventas"],
)
def obtener_venta(
    venta_id: int,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                v.id,
                v.numero_venta,
                co.id,
                co.numero_cotizacion,
                c.id,
                c.nombre_empresa,
                v.valor,
                v.estado,
                v.fecha_venta,
                v.observaciones,
                v.fecha_creacion
            FROM ventas v
            INNER JOIN cotizaciones co
                ON v.cotizacion_id = co.id
            INNER JOIN clientes c
                ON co.cliente_id = c.id
            WHERE v.id = %s;
            """,
            (venta_id,),
        )

        venta = cur.fetchone()

        if not venta:
            raise HTTPException(
                status_code=404,
                detail="Venta no encontrada",
            )

        return {
            "id": venta[0],
            "numero_venta": venta[1],
            "cotizacion_id": venta[2],
            "numero_cotizacion": venta[3],
            "cliente_id": venta[4],
            "cliente": venta[5],
            "valor": float(venta[6]),
            "estado": venta[7],
            "fecha_venta": venta[8],
            "observaciones": venta[9],
            "fecha_creacion": venta[10],
        }

    finally:
        cur.close()
        conn.close()


@app.put(
    "/ventas/{venta_id}",
    tags=["Ventas"],
)
def actualizar_venta(
    venta_id: int,
    venta: VentaUpdate,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                id,
                cotizacion_id,
                numero_venta,
                valor,
                estado
            FROM ventas
            WHERE id = %s;
            """,
            (venta_id,),
        )

        actual = cur.fetchone()

        if not actual:
            raise HTTPException(
                status_code=404,
                detail="Venta no encontrada",
            )

        datos = venta.model_dump(
            exclude_unset=True
        )

        campos = []
        valores = []

        if "cotizacion_id" in datos:
            cur.execute(
                """
                SELECT id
                FROM cotizaciones
                WHERE id = %s;
                """,
                (datos["cotizacion_id"],),
            )

            if not cur.fetchone():
                raise HTTPException(
                    status_code=404,
                    detail=(
                        "La nueva cotización "
                        "no existe."
                    ),
                )

            campos.append(
                "cotizacion_id = %s"
            )
            valores.append(
                datos["cotizacion_id"]
            )

        if "numero_venta" in datos:
            numero = (
                datos["numero_venta"]
                or ""
            ).strip()

            if not numero:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        "El número de venta "
                        "no puede quedar vacío."
                    ),
                )

            numero = validar_formato_venta(
                numero
            )

            cur.execute(
                """
                SELECT id
                FROM ventas
                WHERE UPPER(numero_venta)
                    = UPPER(%s)
                AND id <> %s
                LIMIT 1;
                """,
                (
                    numero,
                    venta_id,
                ),
            )

            if cur.fetchone():
                raise HTTPException(
                    status_code=409,
                    detail=(
                        f"La venta {numero} "
                        "ya existe."
                    ),
                )

            campos.append(
                "numero_venta = %s"
            )
            valores.append(numero)

        if "valor" in datos:
            valor = validar_valor(
                datos["valor"],
                "valor de la venta",
            )

            campos.append(
                "valor = %s"
            )
            valores.append(valor)

        if "estado" in datos:
            estado = validar_estado(
                datos["estado"],
                ESTADOS_VENTA,
                "venta",
            )

            campos.append(
                "estado = %s"
            )
            valores.append(estado)

        if "observaciones" in datos:
            observaciones = datos[
                "observaciones"
            ]

            if isinstance(
                observaciones,
                str,
            ):
                observaciones = (
                    observaciones.strip()
                    or None
                )

            campos.append(
                "observaciones = %s"
            )
            valores.append(
                observaciones
            )

        if not campos:
            return {
                "mensaje":
                    "No había cambios para guardar."
            }

        valores.append(venta_id)

        cur.execute(
            f"""
            UPDATE ventas
            SET {", ".join(campos)}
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
            """,
            tuple(valores),
        )

        actualizada = cur.fetchone()

        conn.commit()

        return {
            "mensaje":
                "Venta actualizada correctamente",
            "venta": {
                "id":
                    actualizada[0],
                "cotizacion_id":
                    actualizada[1],
                "numero_venta":
                    actualizada[2],
                "valor":
                    float(actualizada[3]),
                "estado":
                    actualizada[4],
                "fecha_venta":
                    actualizada[5],
                "observaciones":
                    actualizada[6],
                "fecha_creacion":
                    actualizada[7],
            },
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "No se pudo actualizar "
                f"la venta: {str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


@app.delete(
    "/ventas/{venta_id}",
    tags=["Ventas"],
)
def eliminar_venta(
    venta_id: int,
):

    conn = get_connection()
    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id, numero_venta
            FROM ventas
            WHERE id = %s;
            """,
            (venta_id,),
        )

        venta = cur.fetchone()

        if not venta:
            raise HTTPException(
                status_code=404,
                detail="Venta no encontrada",
            )

        cur.execute(
            """
            DELETE FROM ventas
            WHERE id = %s;
            """,
            (venta_id,),
        )

        conn.commit()

        return {
            "mensaje":
                "Venta eliminada correctamente",
            "id": venta_id,
            "numero_venta":
                venta[1],
        }

    except HTTPException:
        conn.rollback()
        raise

    except Exception as e:
        conn.rollback()

        raise HTTPException(
            status_code=409,
            detail=(
                "No se pudo eliminar la venta: "
                f"{str(e)}"
            ),
        )

    finally:
        cur.close()
        conn.close()


# ============================================================
# DASHBOARD
# ============================================================

@app.get(
    "/dashboard",
    tags=["Dashboard"],
)
def dashboard():

    conn = get_connection()
    cur = conn.cursor()

    try:
        # ----------------------------------------------------
        # CLIENTES
        # ----------------------------------------------------

        cur.execute(
            """
            SELECT COUNT(*)
            FROM clientes;
            """
        )

        total_clientes = cur.fetchone()[0]

        # ----------------------------------------------------
        # COTIZACIONES
        # ----------------------------------------------------

        cur.execute(
            """
            SELECT
                COUNT(*),
                COALESCE(SUM(valor), 0)
            FROM cotizaciones;
            """
        )

        (
            total_cotizaciones,
            valor_cotizaciones,
        ) = cur.fetchone()

        # ----------------------------------------------------
        # COTIZACIONES POR ESTADO
        # ----------------------------------------------------

        cur.execute(
            """
            SELECT
                estado,
                COUNT(*) AS cantidad,
                COALESCE(
                    SUM(valor),
                    0
                ) AS valor_total
            FROM cotizaciones
            GROUP BY estado
            ORDER BY cantidad DESC;
            """
        )

        cotizaciones_por_estado = []

        for fila in cur.fetchall():
            cotizaciones_por_estado.append(
                {
                    "estado":
                        normalizar_estado_cotizacion(
                            fila[0]
                        ),
                    "cantidad":
                        fila[1],
                    "valor":
                        float(fila[2]),
                }
            )

        # ----------------------------------------------------
        # PIPELINE
        # ----------------------------------------------------

        cur.execute(
            """
            SELECT COALESCE(
                SUM(valor),
                0
            )
            FROM cotizaciones
            WHERE LOWER(estado)
                LIKE '%pendiente%';
            """
        )

        valor_pipeline = cur.fetchone()[0]

        cur.execute(
            """
            SELECT COALESCE(
                SUM(valor),
                0
            )
            FROM cotizaciones
            WHERE LOWER(estado)
                LIKE '%aprobada%';
            """
        )

        valor_aprobado = cur.fetchone()[0]

        cur.execute(
            """
            SELECT COALESCE(
                SUM(valor),
                0
            )
            FROM cotizaciones
            WHERE LOWER(estado)
                LIKE '%perdida%';
            """
        )

        valor_perdido = cur.fetchone()[0]

        # ----------------------------------------------------
        # CANTIDADES
        # ----------------------------------------------------

        cur.execute(
            """
            SELECT COUNT(*)
            FROM cotizaciones
            WHERE LOWER(estado)
                LIKE '%pendiente%';
            """
        )

        cotizaciones_pendientes = (
            cur.fetchone()[0]
        )

        cur.execute(
            """
            SELECT COUNT(*)
            FROM cotizaciones
            WHERE LOWER(estado)
                LIKE '%aprobada%';
            """
        )

        cotizaciones_aprobadas = (
            cur.fetchone()[0]
        )

        cur.execute(
            """
            SELECT COUNT(*)
            FROM cotizaciones
            WHERE LOWER(estado)
                LIKE '%perdida%';
            """
        )

        cotizaciones_perdidas = (
            cur.fetchone()[0]
        )

        # ----------------------------------------------------
        # VENTAS
        # ----------------------------------------------------

        cur.execute(
            """
            SELECT
                COUNT(*),
                COALESCE(SUM(valor), 0)
            FROM ventas;
            """
        )

        total_ventas, valor_ventas = (
            cur.fetchone()
        )

        # ----------------------------------------------------
        # VENTAS POR ESTADO
        # ----------------------------------------------------

        cur.execute(
            """
            SELECT
                estado,
                COUNT(*) AS cantidad,
                COALESCE(
                    SUM(valor),
                    0
                ) AS valor_total
            FROM ventas
            GROUP BY estado
            ORDER BY cantidad DESC;
            """
        )

        ventas_por_estado = []

        for fila in cur.fetchall():
            ventas_por_estado.append(
                {
                    "estado":
                        fila[0],
                    "cantidad":
                        fila[1],
                    "valor":
                        float(fila[2]),
                }
            )

        # ----------------------------------------------------
        # ENTREGAS POR ESTADO
        # ----------------------------------------------------

        cur.execute(
            """
            SELECT
                estado,
                COUNT(*) AS cantidad
            FROM entregas
            GROUP BY estado
            ORDER BY cantidad DESC;
            """
        )

        entregas_por_estado = []

        for fila in cur.fetchall():
            entregas_por_estado.append(
                {
                    "estado":
                        fila[0],
                    "cantidad":
                        fila[1],
                }
            )

        # ----------------------------------------------------
        # ENTREGAS
        # ----------------------------------------------------

        cur.execute(
            """
            SELECT COUNT(*)
            FROM entregas
            WHERE LOWER(estado)
                LIKE '%pendiente%';
            """
        )

        entregas_pendientes = (
            cur.fetchone()[0]
        )

        cur.execute(
            """
            SELECT COUNT(*)
            FROM entregas
            WHERE LOWER(estado)
                LIKE '%entregada%'
               OR LOWER(estado)
                LIKE '%realizada%'
               OR LOWER(estado)
                LIKE '%completada%';
            """
        )

        entregas_realizadas = (
            cur.fetchone()[0]
        )

        # ----------------------------------------------------
        # CONVERSIÓN
        # ----------------------------------------------------

        cur.execute(
            """
            SELECT COUNT(DISTINCT c.id)
            FROM cotizaciones c
            INNER JOIN ventas v
                ON v.cotizacion_id = c.id;
            """
        )

        cotizaciones_convertidas = (
            cur.fetchone()[0]
        )

        if total_cotizaciones > 0:
            porcentaje_conversion = round(
                (
                    cotizaciones_convertidas
                    / total_cotizaciones
                )
                * 100,
                2,
            )
        else:
            porcentaje_conversion = 0

        # ----------------------------------------------------
        # VENTAS POR MES
        # ----------------------------------------------------

        cur.execute(
            """
            SELECT
                TO_CHAR(
                    fecha_venta,
                    'YYYY-MM'
                ) AS mes,
                COUNT(*) AS cantidad,
                COALESCE(
                    SUM(valor),
                    0
                ) AS valor_total
            FROM ventas
            GROUP BY TO_CHAR(
                fecha_venta,
                'YYYY-MM'
            )
            ORDER BY mes;
            """
        )

        ventas_por_mes = []

        for fila in cur.fetchall():
            ventas_por_mes.append(
                {
                    "mes":
                        fila[0],
                    "cantidad":
                        fila[1],
                    "valor":
                        float(fila[2]),
                }
            )

        return {
            "clientes": {
                "total":
                    total_clientes,
            },

            "cotizaciones": {
                "total":
                    total_cotizaciones,

                "valor_total":
                    float(
                        valor_cotizaciones
                    ),

                "pendientes":
                    cotizaciones_pendientes,

                "aprobadas":
                    cotizaciones_aprobadas,

                "perdidas":
                    cotizaciones_perdidas,

                "convertidas":
                    cotizaciones_convertidas,

                "por_estado":
                    cotizaciones_por_estado,
            },

            "pipeline": {
                "valor_total_cotizado":
                    float(
                        valor_cotizaciones
                    ),

                "valor_pendiente":
                    float(
                        valor_pipeline
                    ),

                "valor_aprobado":
                    float(
                        valor_aprobado
                    ),

                "valor_perdido":
                    float(
                        valor_perdido
                    ),
            },

            "ventas": {
                "total":
                    total_ventas,

                "valor_total":
                    float(
                        valor_ventas
                    ),

                "por_estado":
                    ventas_por_estado,

                "por_mes":
                    ventas_por_mes,
            },

            "entregas": {
                "pendientes":
                    entregas_pendientes,

                "realizadas":
                    entregas_realizadas,

                "por_estado":
                    entregas_por_estado,
            },

            "indicadores": {
                "porcentaje_conversion":
                    porcentaje_conversion,

                "cotizaciones_convertidas":
                    cotizaciones_convertidas,

                "cotizaciones_totales":
                    total_cotizaciones,
            },
        }

    finally:
        cur.close()
        conn.close()


# ============================================================
# ZORA - CONSULTAS
# ============================================================

def consultar_clientes(
    consulta: str,
    conn,
):
    cur = conn.cursor()

    try:
        if (
            "cuantos clientes"
            in consulta
            or "cuantas empresas"
            in consulta
            or "total de clientes"
            in consulta
            or "numero de clientes"
            in consulta
            or "cantidad de clientes"
            in consulta
        ):
            cur.execute(
                """
                SELECT COUNT(*)
                FROM clientes;
                """
            )

            total = cur.fetchone()[0]

            return (
                f"Actualmente tienes "
                f"{total} clientes registrados "
                "en FiberCRM."
            )

        if (
            "clientes activos"
            in consulta
            or "cuantos clientes activos"
            in consulta
        ):
            cur.execute(
                """
                SELECT COUNT(*)
                FROM clientes
                WHERE LOWER(
                    COALESCE(
                        estado,
                        ''
                    )
                ) = 'activo';
                """
            )

            total = cur.fetchone()[0]

            return (
                f"Tienes {total} clientes "
                "activos actualmente."
            )

        if (
            "lista de clientes"
            in consulta
            or "listar clientes"
            in consulta
            or "que clientes tenemos"
            in consulta
            or "cuales son los clientes"
            in consulta
            or "cuales clientes tenemos"
            in consulta
            or "muestrame los clientes"
            in consulta
            or "muestreme los clientes"
            in consulta
        ):
            cur.execute(
                """
                SELECT
                    id,
                    nombre_empresa,
                    ciudad,
                    estado
                FROM clientes
                ORDER BY nombre_empresa;
                """
            )

            clientes = cur.fetchall()

            if not clientes:
                return (
                    "No hay clientes registrados "
                    "actualmente."
                )

            lista = []

            for (
                cliente_id,
                nombre,
                ciudad,
                estado,
            ) in clientes:

                texto = f"• {nombre}"

                if ciudad:
                    texto += f" — {ciudad}"

                if estado:
                    texto += f" — {estado}"

                lista.append(texto)

            return (
                "Estos son los clientes registrados:\n"
                + "\n".join(lista)
            )

        palabras = consulta.split()

        palabras_excluidas = {
            "cliente",
            "clientes",
            "empresa",
            "empresas",
            "quien",
            "quienes",
            "buscar",
            "busca",
            "dime",
            "informacion",
            "sobre",
            "datos",
            "del",
            "de",
            "la",
            "el",
            "que",
            "tiene",
            "tienen",
            "cuanto",
            "cuantos",
            "cotizaciones",
            "cotizacion",
            "ventas",
            "venta",
            "entregas",
            "entrega",
        }

        posibles_nombres = [
            palabra
            for palabra in palabras
            if palabra not in palabras_excluidas
            and len(palabra) >= 3
        ]

        if (
            "informacion sobre"
            in consulta
            or "informacion del cliente"
            in consulta
            or "datos del cliente"
            in consulta
            or "buscar cliente"
            in consulta
        ):

            if posibles_nombres:
                termino = (
                    "%"
                    + "%".join(
                        posibles_nombres
                    )
                    + "%"
                )

                cur.execute(
                    """
                    SELECT
                        id,
                        nombre_empresa,
                        nit,
                        ciudad,
                        direccion,
                        telefono,
                        correo,
                        estado,
                        observaciones
                    FROM clientes
                    WHERE LOWER(
                        nombre_empresa
                    ) LIKE %s
                    ORDER BY nombre_empresa
                    LIMIT 5;
                    """,
                    (
                        termino,
                    ),
                )

                clientes = cur.fetchall()

                if clientes:
                    (
                        cliente_id,
                        nombre,
                        nit,
                        ciudad,
                        direccion,
                        telefono,
                        correo,
                        estado,
                        observaciones,
                    ) = clientes[0]

                    ZORA_CONTEXTO[
                        "cliente_id"
                    ] = cliente_id

                    ZORA_CONTEXTO[
                        "cliente_nombre"
                    ] = nombre

                    informacion = (
                        f"Encontré a {nombre}. "
                    )

                    if nit:
                        informacion += (
                            f"NIT: {nit}. "
                        )

                    if ciudad:
                        informacion += (
                            f"Ciudad: {ciudad}. "
                        )

                    if direccion:
                        informacion += (
                            f"Dirección: "
                            f"{direccion}. "
                        )

                    if telefono:
                        informacion += (
                            f"Teléfono: "
                            f"{telefono}. "
                        )

                    if correo:
                        informacion += (
                            f"Correo: "
                            f"{correo}. "
                        )

                    if estado:
                        informacion += (
                            f"Estado: "
                            f"{estado}. "
                        )

                    return informacion

        return None

    finally:
        cur.close()


def consultar_cotizaciones(
    consulta: str,
    conn,
):
    cur = conn.cursor()

    try:
        if (
            "cuantas cotizaciones"
            in consulta
            or "total de cotizaciones"
            in consulta
            or "numero de cotizaciones"
            in consulta
            or "cantidad de cotizaciones"
            in consulta
        ):
            cur.execute(
                """
                SELECT COUNT(*)
                FROM cotizaciones;
                """
            )

            total = cur.fetchone()[0]

            return (
                f"Actualmente tienes "
                f"{total} cotizaciones registradas."
            )

        if (
            "cotizaciones pendientes"
            in consulta
            or "cotizaciones por aprobar"
            in consulta
            or "pendientes de aprobacion"
            in consulta
            or "cotizaciones pendientes de aprobacion"
            in consulta
        ):
            cur.execute(
                """
                SELECT
                    COUNT(*),
                    COALESCE(
                        SUM(valor),
                        0
                    )
                FROM cotizaciones
                WHERE LOWER(estado)
                    LIKE '%pendiente%';
                """
            )

            cantidad, valor = (
                cur.fetchone()
            )

            return (
                f"Tienes {cantidad} "
                "cotizaciones pendientes "
                "de aprobación, por un "
                "valor total de "
                f"{formato_pesos(valor)}."
            )

        if (
            "cotizaciones aprobadas"
            in consulta
            or "cuantas aprobadas"
            in consulta
            or "cotizaciones aprobada"
            in consulta
        ):
            cur.execute(
                """
                SELECT
                    COUNT(*),
                    COALESCE(
                        SUM(valor),
                        0
                    )
                FROM cotizaciones
                WHERE LOWER(estado)
                    LIKE '%aprobada%';
                """
            )

            cantidad, valor = (
                cur.fetchone()
            )

            return (
                f"Tienes {cantidad} "
                "cotizaciones aprobadas, "
                "por un valor total de "
                f"{formato_pesos(valor)}."
            )

        if (
            "cotizaciones perdidas"
            in consulta
            or "cotizaciones rechazadas"
            in consulta
            or "cotizaciones que perdimos"
            in consulta
        ):
            cur.execute(
                """
                SELECT
                    COUNT(*),
                    COALESCE(
                        SUM(valor),
                        0
                    )
                FROM cotizaciones
                WHERE LOWER(estado)
                    LIKE '%perdida%';
                """
            )

            cantidad, valor = (
                cur.fetchone()
            )

            return (
                f"Tienes {cantidad} "
                "cotizaciones perdidas, "
                f"por un valor de "
                f"{formato_pesos(valor)}."
            )

        if (
            "valor total de las cotizaciones"
            in consulta
            or "valor de las cotizaciones"
            in consulta
            or "cuanto tenemos cotizado"
            in consulta
            or "cuanto hay cotizado"
            in consulta
            or "total cotizado"
            in consulta
        ):
            cur.execute(
                """
                SELECT COALESCE(
                    SUM(valor),
                    0
                )
                FROM cotizaciones;
                """
            )

            valor = cur.fetchone()[0]

            return (
                "Actualmente tienes un "
                "total cotizado de "
                f"{formato_pesos(valor)}."
            )

        if (
            "cotizacion mas grande"
            in consulta
            or "cotizacion de mayor valor"
            in consulta
            or "mayor cotizacion"
            in consulta
            or "cotizacion mas alta"
            in consulta
        ):
            cur.execute(
                """
                SELECT
                    c.numero_cotizacion,
                    c.valor,
                    c.estado,
                    cl.nombre_empresa
                FROM cotizaciones c
                LEFT JOIN clientes cl
                    ON cl.id = c.cliente_id
                ORDER BY c.valor DESC
                LIMIT 1;
                """
            )

            cotizacion = cur.fetchone()

            if not cotizacion:
                return (
                    "No hay cotizaciones registradas."
                )

            (
                numero,
                valor,
                estado,
                cliente,
            ) = cotizacion

            return (
                "La cotización de mayor valor "
                f"es {numero}, para "
                f"{cliente or 'un cliente no identificado'}, "
                f"por {formato_pesos(valor)}. "
                f"Actualmente está en estado "
                f"{estado}."
            )

        if (
            "lista de cotizaciones"
            in consulta
            or "listar cotizaciones"
            in consulta
            or "muestrame las cotizaciones"
            in consulta
            or "muestreme las cotizaciones"
            in consulta
        ):
            cur.execute(
                """
                SELECT
                    c.numero_cotizacion,
                    cl.nombre_empresa,
                    c.valor,
                    c.estado
                FROM cotizaciones c
                LEFT JOIN clientes cl
                    ON cl.id = c.cliente_id
                ORDER BY c.fecha_cotizacion DESC;
                """
            )

            cotizaciones = cur.fetchall()

            if not cotizaciones:
                return (
                    "No hay cotizaciones registradas."
                )

            lista = []

            for (
                numero,
                cliente,
                valor,
                estado,
            ) in cotizaciones:

                lista.append(
                    f"• {numero} — "
                    f"{cliente or 'Sin cliente'} — "
                    f"{formato_pesos(valor)} — "
                    f"{normalizar_estado_cotizacion(estado)}"
                )

            return (
                "Estas son las cotizaciones registradas:\n"
                + "\n".join(lista)
            )

        if (
            "cotizaciones de este cliente"
            in consulta
            or "cotizaciones de ese cliente"
            in consulta
            or "cuantas cotizaciones tiene"
            in consulta
            or "que cotizaciones tiene"
            in consulta
            or "cotizaciones tiene"
            in consulta
        ):
            cliente_id = (
                ZORA_CONTEXTO.get(
                    "cliente_id"
                )
            )

            if cliente_id:
                cur.execute(
                    """
                    SELECT
                        COUNT(*),
                        COALESCE(
                            SUM(valor),
                            0
                        )
                    FROM cotizaciones
                    WHERE cliente_id = %s;
                    """,
                    (cliente_id,),
                )

                cantidad, valor = (
                    cur.fetchone()
                )

                return (
                    f"{ZORA_CONTEXTO['cliente_nombre']} "
                    f"tiene {cantidad} cotizaciones "
                    "registradas, por un valor "
                    "acumulado de "
                    f"{formato_pesos(valor)}."
                )

        return None

    finally:
        cur.close()


def consultar_ventas(
    consulta: str,
    conn,
):
    cur = conn.cursor()

    try:
        if (
            "cuantas ventas"
            in consulta
            or "total de ventas"
            in consulta
            or "numero de ventas"
            in consulta
            or "cantidad de ventas"
            in consulta
        ):
            cur.execute(
                """
                SELECT COUNT(*)
                FROM ventas;
                """
            )

            total = cur.fetchone()[0]

            return (
                f"Actualmente tienes {total} "
                "ventas registradas."
            )

        if (
            "cuanto hemos vendido"
            in consulta
            or "cuanto vendimos"
            in consulta
            or "valor de las ventas"
            in consulta
            or "valor total vendido"
            in consulta
            or "total vendido"
            in consulta
            or "cuanto hemos facturado"
            in consulta
        ):
            cur.execute(
                """
                SELECT COALESCE(
                    SUM(valor),
                    0
                )
                FROM ventas;
                """
            )

            valor = cur.fetchone()[0]

            return (
                "El valor total de las "
                "ventas registradas es de "
                f"{formato_pesos(valor)}."
            )

        if (
            "venta mas grande"
            in consulta
            or "venta de mayor valor"
            in consulta
            or "mayor venta"
            in consulta
            or "venta mas alta"
            in consulta
        ):
            cur.execute(
                """
                SELECT
                    numero_venta,
                    valor,
                    estado
                FROM ventas
                ORDER BY valor DESC
                LIMIT 1;
                """
            )

            venta = cur.fetchone()

            if not venta:
                return "No hay ventas registradas."

            numero, valor, estado = venta

            return (
                f"La venta de mayor valor "
                f"es {numero}, por "
                f"{formato_pesos(valor)}, "
                f"con estado {estado}."
            )

        if (
            "lista de ventas"
            in consulta
            or "listar ventas"
            in consulta
            or "muestrame las ventas"
            in consulta
            or "muestreme las ventas"
            in consulta
        ):
            cur.execute(
                """
                SELECT
                    numero_venta,
                    valor,
                    estado,
                    cotizacion_id
                FROM ventas
                ORDER BY id DESC;
                """
            )

            ventas = cur.fetchall()

            if not ventas:
                return "No hay ventas registradas."

            lista = []

            for (
                numero,
                valor,
                estado,
                cotizacion_id,
            ) in ventas:

                texto = (
                    f"• {numero} — "
                    f"{formato_pesos(valor)} — "
                    f"{estado}"
                )

                if cotizacion_id:
                    texto += (
                        f" — Cotización "
                        f"#{cotizacion_id}"
                    )

                lista.append(texto)

            return (
                "Estas son las ventas registradas:\n"
                + "\n".join(lista)
            )

        if (
            "ventas de este cliente"
            in consulta
            or "ventas de ese cliente"
            in consulta
            or "cuanto ha comprado"
            in consulta
        ):
            cliente_id = (
                ZORA_CONTEXTO.get(
                    "cliente_id"
                )
            )

            if cliente_id:
                cur.execute(
                    """
                    SELECT
                        COUNT(*),
                        COALESCE(
                            SUM(v.valor),
                            0
                        )
                    FROM ventas v
                    INNER JOIN cotizaciones c
                        ON c.id = v.cotizacion_id
                    WHERE c.cliente_id = %s;
                    """,
                    (cliente_id,),
                )

                cantidad, valor = (
                    cur.fetchone()
                )

                return (
                    f"{ZORA_CONTEXTO['cliente_nombre']} "
                    f"tiene {cantidad} ventas asociadas, "
                    "por un valor total de "
                    f"{formato_pesos(valor)}."
                )

        return None

    finally:
        cur.close()


def consultar_entregas(
    consulta: str,
    conn,
):
    cur = conn.cursor()

    try:
        if (
            "entregas pendientes"
            in consulta
            or "cuantas entregas pendientes"
            in consulta
            or "entregas por entregar"
            in consulta
        ):
            cur.execute(
                """
                SELECT COUNT(*)
                FROM entregas
                WHERE LOWER(estado)
                    LIKE '%pendiente%';
                """
            )

            total = cur.fetchone()[0]

            return (
                f"Tienes {total} "
                "entregas pendientes."
            )

        if (
            "entregas realizadas"
            in consulta
            or "entregas entregadas"
            in consulta
            or "cuantas entregas hemos realizado"
            in consulta
            or "entregas completadas"
            in consulta
        ):
            cur.execute(
                """
                SELECT COUNT(*)
                FROM entregas
                WHERE LOWER(estado)
                    LIKE '%entregada%'
                   OR LOWER(estado)
                    LIKE '%realizada%'
                   OR LOWER(estado)
                    LIKE '%completada%';
                """
            )

            total = cur.fetchone()[0]

            return (
                f"Tienes {total} "
                "entregas realizadas "
                "o completadas."
            )

        if (
            "cuantas entregas tenemos"
            in consulta
            or "total de entregas"
            in consulta
            or "numero de entregas"
            in consulta
        ):
            cur.execute(
                """
                SELECT COUNT(*)
                FROM entregas;
                """
            )

            total = cur.fetchone()[0]

            return (
                f"Actualmente tienes {total} "
                "entregas registradas."
            )

        if (
            "lista de entregas"
            in consulta
            or "listar entregas"
            in consulta
            or "muestrame las entregas"
            in consulta
            or "muestreme las entregas"
            in consulta
        ):
            cur.execute(
                """
                SELECT
                    e.id,
                    cl.nombre_empresa,
                    e.fecha_entrega,
                    e.estado,
                    e.descripcion
                FROM entregas e
                LEFT JOIN clientes cl
                    ON cl.id = e.cliente_id
                ORDER BY e.fecha_entrega DESC;
                """
            )

            entregas = cur.fetchall()

            if not entregas:
                return (
                    "No hay entregas registradas."
                )

            lista = []

            for (
                entrega_id,
                cliente,
                fecha,
                estado,
                descripcion,
            ) in entregas:

                texto = (
                    f"• Entrega #{entrega_id} — "
                    f"{cliente or 'Sin cliente'} — "
                    f"{fecha} — "
                    f"{estado}"
                )

                if descripcion:
                    texto += (
                        f" — {descripcion}"
                    )

                lista.append(texto)

            return (
                "Estas son las entregas registradas:\n"
                + "\n".join(lista)
            )

        if (
            "entregas de este cliente"
            in consulta
            or "entregas de ese cliente"
            in consulta
            or "cuantas entregas tiene"
            in consulta
        ):
            cliente_id = (
                ZORA_CONTEXTO.get(
                    "cliente_id"
                )
            )

            if cliente_id:
                cur.execute(
                    """
                    SELECT
                        COUNT(*),
                        COUNT(*) FILTER (
                            WHERE LOWER(estado)
                            LIKE '%pendiente%'
                        )
                    FROM entregas
                    WHERE cliente_id = %s;
                    """,
                    (cliente_id,),
                )

                total, pendientes = (
                    cur.fetchone()
                )

                return (
                    f"{ZORA_CONTEXTO['cliente_nombre']} "
                    f"tiene {total} entregas registradas, "
                    f"de las cuales {pendientes} "
                    "están pendientes."
                )

        return None

    finally:
        cur.close()


def resumen_general(conn):

    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT COUNT(*)
            FROM clientes;
            """
        )

        clientes = cur.fetchone()[0]

        cur.execute(
            """
            SELECT
                COUNT(*),
                COALESCE(
                    SUM(valor),
                    0
                )
            FROM cotizaciones;
            """
        )

        cotizaciones, valor_cotizado = (
            cur.fetchone()
        )

        cur.execute(
            """
            SELECT
                COUNT(*),
                COALESCE(
                    SUM(valor),
                    0
                )
            FROM ventas;
            """
        )

        ventas, valor_vendido = (
            cur.fetchone()
        )

        cur.execute(
            """
            SELECT COUNT(*)
            FROM entregas
            WHERE LOWER(estado)
                LIKE '%pendiente%';
            """
        )

        entregas_pendientes = (
            cur.fetchone()[0]
        )

        return (
            "Te doy el panorama actual de "
            "FiberCRM: "
            f"tienes {clientes} clientes, "
            f"{cotizaciones} cotizaciones por "
            f"{formato_pesos(valor_cotizado)}, "
            f"{ventas} ventas por "
            f"{formato_pesos(valor_vendido)} "
            f"y {entregas_pendientes} "
            "entregas pendientes."
        )

    finally:
        cur.close()


# ============================================================
# ZORA - SEGUIMIENTO
# ============================================================

def procesar_seguimiento(
    consulta: str,
    conn,
):

    tema = ZORA_CONTEXTO.get("tema")

    if (
        "cuales son" in consulta
        or "cuales" in consulta
        or "que clientes son" in consulta
        or "cuales clientes" in consulta
    ):

        if tema == "clientes":
            cur = conn.cursor()

            try:
                cur.execute(
                    """
                    SELECT
                        nombre_empresa,
                        ciudad,
                        estado
                    FROM clientes
                    ORDER BY nombre_empresa;
                    """
                )

                clientes = cur.fetchall()

            finally:
                cur.close()

            if not clientes:
                return (
                    "Actualmente no hay clientes "
                    "registrados en FiberCRM."
                )

            lista = []

            for (
                nombre,
                ciudad,
                estado,
            ) in clientes:

                texto = f"• {nombre}"

                if ciudad:
                    texto += (
                        f" — {ciudad}"
                    )

                if estado:
                    texto += (
                        f" — {estado}"
                    )

                lista.append(texto)

            return (
                f"Tenemos {len(clientes)} "
                "clientes registrados:\n"
                + "\n".join(lista)
            )

        if tema == "cotizaciones":
            return consultar_cotizaciones(
                "lista de cotizaciones",
                conn,
            )

        if tema == "ventas":
            return consultar_ventas(
                "lista de ventas",
                conn,
            )

        if tema == "entregas":
            return consultar_entregas(
                "lista de entregas",
                conn,
            )

    if (
        "aprobadas" in consulta
        and tema == "cotizaciones"
    ):
        return consultar_cotizaciones(
            "cotizaciones aprobadas",
            conn,
        )

    if (
        (
            "pendientes" in consulta
            or "pendiente" in consulta
        )
    ):
        if tema == "cotizaciones":
            return consultar_cotizaciones(
                "cotizaciones pendientes",
                conn,
            )

        if tema == "entregas":
            return consultar_entregas(
                "entregas pendientes",
                conn,
            )

    if (
        (
            "perdidas" in consulta
            or "rechazadas" in consulta
        )
        and tema == "cotizaciones"
    ):
        return consultar_cotizaciones(
            "cotizaciones perdidas",
            conn,
        )

    if (
        "cuanto es" in consulta
        or "cuanto suman" in consulta
        or "cuanto vale" in consulta
        or "valor total" in consulta
    ):
        if tema == "cotizaciones":
            return consultar_cotizaciones(
                "valor total de las cotizaciones",
                conn,
            )

        if tema == "ventas":
            return consultar_ventas(
                "valor de las ventas",
                conn,
            )

    if (
        "cuantas tiene" in consulta
        or "cuantos tiene" in consulta
    ):
        cliente_id = (
            ZORA_CONTEXTO.get(
                "cliente_id"
            )
        )

        cliente_nombre = (
            ZORA_CONTEXTO.get(
                "cliente_nombre"
            )
        )

        if cliente_id and cliente_nombre:
            if tema == "clientes":
                return (
                    f"{cliente_nombre} es el "
                    "cliente que estamos consultando."
                )

            if tema == "cotizaciones":
                return consultar_cotizaciones(
                    "cotizaciones de este cliente",
                    conn,
                )

            if tema == "ventas":
                return consultar_ventas(
                    "ventas de este cliente",
                    conn,
                )

            if tema == "entregas":
                return consultar_entregas(
                    "entregas de este cliente",
                    conn,
                )

    if (
        "y el cliente" in consulta
        or "cual cliente" in consulta
        or "que cliente" in consulta
    ):
        cliente = ZORA_CONTEXTO.get(
            "cliente_nombre"
        )

        if cliente:
            return (
                "Estamos hablando del cliente "
                f"{cliente}."
            )

    return None


# ============================================================
# ZORA - UTILIDADES DE ACCIONES
# ============================================================

def _zora_extraer_campo(
    consulta,
    campo,
    siguientes_campos,
):

    patrones = [
        rf"\b{campo}\s*:?\s*(.+?)(?=\s+(?:{'|'.join(siguientes_campos)})\b|$)",
        rf"\b{campo}\s+(.+?)(?=\s+(?:{'|'.join(siguientes_campos)})\b|$)",
    ]

    for patron in patrones:
        match = re.search(
            patron,
            consulta,
            re.IGNORECASE,
        )

        if match:
            valor = (
                match.group(1)
                .strip(" ,.")
            )

            if valor:
                return valor

    return None


def _zora_extraer_cliente_nombre(
    consulta,
):

    patrones = [
        r"\bcliente\s+llamado\s+(.+?)(?=\s+(?:nit|telefono|tel|celular|ciudad|direccion|correo|email|observaciones)\b|$)",
        r"\bcliente\s+(.+?)(?=\s+(?:nit|telefono|tel|celular|ciudad|direccion|correo|email|observaciones)\b|$)",
        r"\bempresa\s+(.+?)(?=\s+(?:nit|telefono|tel|celular|ciudad|direccion|correo|email|observaciones)\b|$)",
    ]

    for patron in patrones:
        match = re.search(
            patron,
            consulta,
            re.IGNORECASE,
        )

        if match:
            nombre = (
                match.group(1)
                .strip(" ,.")
            )

            if nombre:
                return nombre

    return None


# ============================================================
# ZORA - CREAR CLIENTE
# ============================================================

def zora_crear_cliente(
    consulta,
    conn,
):

    nombre_empresa = (
        _zora_extraer_cliente_nombre(
            consulta
        )
    )

    if not nombre_empresa:
        return {
            "accion": "crear_cliente",
            "respuesta": (
                "Claro. Puedo registrar el cliente. "
                "Dime el nombre de la empresa."
            ),
            "datos": {},
        }

    nit = _zora_extraer_campo(
        consulta,
        "nit",
        [
            "telefono",
            "tel",
            "celular",
            "ciudad",
            "direccion",
            "correo",
            "email",
            "observaciones",
        ],
    )

    telefono = _zora_extraer_campo(
        consulta,
        "telefono",
        [
            "nit",
            "ciudad",
            "direccion",
            "correo",
            "email",
            "observaciones",
        ],
    )

    if not telefono:
        telefono = _zora_extraer_campo(
            consulta,
            "tel",
            [
                "nit",
                "ciudad",
                "direccion",
                "correo",
                "email",
                "observaciones",
            ],
        )

    if not telefono:
        telefono = _zora_extraer_campo(
            consulta,
            "celular",
            [
                "nit",
                "ciudad",
                "direccion",
                "correo",
                "email",
                "observaciones",
            ],
        )

    ciudad = _zora_extraer_campo(
        consulta,
        "ciudad",
        [
            "nit",
            "telefono",
            "tel",
            "celular",
            "direccion",
            "correo",
            "email",
            "observaciones",
        ],
    )

    direccion = _zora_extraer_campo(
        consulta,
        "direccion",
        [
            "nit",
            "telefono",
            "tel",
            "celular",
            "ciudad",
            "correo",
            "email",
            "observaciones",
        ],
    )

    observaciones = _zora_extraer_campo(
        consulta,
        "observaciones",
        [
            "nit",
            "telefono",
            "tel",
            "celular",
            "ciudad",
            "direccion",
            "correo",
            "email",
        ],
    )

    correo_match = re.search(
        r"[\w\.-]+@[\w\.-]+\.\w+",
        consulta,
    )

    correo = (
        correo_match.group(0)
        if correo_match
        else None
    )

    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id, nombre_empresa
            FROM clientes
            WHERE LOWER(
                TRIM(nombre_empresa)
            ) = LOWER(TRIM(%s))
            LIMIT 1;
            """,
            (nombre_empresa,),
        )

        existente = cur.fetchone()

        if existente:
            return {
                "accion":
                    "crear_cliente",
                "respuesta": (
                    f"El cliente {existente[1]} "
                    "ya existe en FiberCRM "
                    f"con el ID {existente[0]}. "
                    "No lo dupliqué."
                ),
                "datos": {
                    "id":
                        existente[0],
                    "nombre_empresa":
                        existente[1],
                    "existente":
                        True,
                },
            }

        cur.execute(
            """
            INSERT INTO clientes (
                nombre_empresa,
                nit,
                ciudad,
                direccion,
                telefono,
                correo,
                estado,
                observaciones
            )
            VALUES (
                %s,
                %s,
                %s,
                %s,
                %s,
                %s,
                'Activo',
                %s
            )
            RETURNING id;
            """,
            (
                nombre_empresa,
                nit,
                ciudad,
                direccion,
                telefono,
                correo,
                observaciones,
            ),
        )

        cliente_id = cur.fetchone()[0]

        conn.commit()

        return {
            "accion":
                "crear_cliente",
            "respuesta": (
                "Listo. Registré el cliente "
                f"{nombre_empresa} correctamente "
                f"en FiberCRM. Su ID es "
                f"{cliente_id}."
            ),
            "datos": {
                "id":
                    cliente_id,
                "nombre_empresa":
                    nombre_empresa,
                "nit":
                    nit,
                "ciudad":
                    ciudad,
                "direccion":
                    direccion,
                "telefono":
                    telefono,
                "correo":
                    correo,
            },
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()


# ============================================================
# ZORA - CREAR COTIZACIÓN
# ============================================================

def zora_crear_cotizacion(
    consulta,
    conn,
):

    cliente_nombre = None

    patrones_cliente = [
        r"\bpara\s+(?:el\s+cliente\s+)?(.+?)(?=\s+por\s+|\s+valor\s+|\s+descripcion\s+|\s+estado\s+|\s+pendiente\b|\s+aprobada?\b|\s+perdida\b|$)",
        r"\bcliente\s+(.+?)(?=\s+por\s+|\s+valor\s+|\s+descripcion\s+|\s+estado\s+|\s+pendiente\b|\s+aprobada?\b|\s+perdida\b|$)",
    ]

    for patron in patrones_cliente:
        match = re.search(
            patron,
            consulta,
            re.IGNORECASE,
        )

        if match:
            cliente_nombre = (
                match.group(1)
                .strip(" ,.")
            )
            break

    if not cliente_nombre:
        return {
            "accion":
                "crear_cotizacion",
            "respuesta": (
                "Puedo registrar la cotización, "
                "pero necesito saber para qué "
                "cliente es."
            ),
            "datos": {},
        }

    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT id, nombre_empresa
            FROM clientes
            WHERE LOWER(
                TRIM(nombre_empresa)
            ) = LOWER(TRIM(%s))
            LIMIT 1;
            """,
            (cliente_nombre,),
        )

        cliente = cur.fetchone()

        if not cliente:
            return {
                "accion":
                    "crear_cotizacion",
                "respuesta": (
                    f"No encontré el cliente "
                    f"'{cliente_nombre}' "
                    "en FiberCRM. Primero debemos "
                    "registrarlo."
                ),
                "datos": {
                    "cliente_encontrado":
                        False,
                    "cliente_buscado":
                        cliente_nombre,
                },
            }

        cliente_id = cliente[0]
        cliente_nombre_real = cliente[1]

        valor = None

        patrones_valor = [
            r"\bpor\s+\$?\s*([\d\.,]+)\s*(millones?|mil)?",
            r"\bvalor\s+\$?\s*([\d\.,]+)\s*(millones?|mil)?",
        ]

        for patron in patrones_valor:
            match = re.search(
                patron,
                consulta,
                re.IGNORECASE,
            )

            if match:
                numero = (
                    match.group(1)
                    .replace(" ", "")
                )

                unidad = (
                    match.group(2)
                    or ""
                ).lower()

                try:
                    if "mill" in unidad:
                        numero = (
                            numero
                            .replace(
                                ".",
                                "",
                            )
                            .replace(
                                ",",
                                ".",
                            )
                        )

                        valor = (
                            float(numero)
                            * 1000000
                        )

                    elif unidad == "mil":
                        numero = (
                            numero
                            .replace(
                                ".",
                                "",
                            )
                            .replace(
                                ",",
                                ".",
                            )
                        )

                        valor = (
                            float(numero)
                            * 1000
                        )

                    else:
                        if (
                            "."
                            in numero
                            and ","
                            not in numero
                        ):
                            partes = (
                                numero.split(".")
                            )

                            if all(
                                len(parte) == 3
                                for parte
                                in partes[1:]
                            ):
                                numero = (
                                    "".join(
                                        partes
                                    )
                                )

                        numero = (
                            numero.replace(
                                ",",
                                "",
                            )
                        )

                        valor = float(numero)

                except ValueError:
                    valor = None

                break

        if valor is None:
            return {
                "accion":
                    "crear_cotizacion",
                "respuesta": (
                    "Encontré el cliente, pero "
                    "necesito el valor de la "
                    "cotización. Por ejemplo: "
                    "'por 18 millones'."
                ),
                "datos": {
                    "cliente_id":
                        cliente_id,
                    "cliente":
                        cliente_nombre_real,
                },
            }

        valor = int(valor)

        if valor < 0:
            raise HTTPException(
                status_code=422,
                detail=(
                    "El valor de la cotización "
                    "no puede ser negativo."
                ),
            )

        estado = (
            "Pendiente de aprobación"
        )

        if re.search(
            r"\b(aprobada|aprobado)\b",
            consulta,
            re.IGNORECASE,
        ):
            estado = "Aprobada"

        elif re.search(
            r"\b(perdida|perdido)\b",
            consulta,
            re.IGNORECASE,
        ):
            estado = "Perdida"

        descripcion = None

        match_descripcion = re.search(
            r"\bdescripcion\s*:?\s*(.+?)(?=\s+(?:pendiente|aprobada?|perdida)\b|$)",
            consulta,
            re.IGNORECASE,
        )

        if match_descripcion:
            descripcion = (
                match_descripcion.group(1)
                .strip(" ,.")
            )

        numero_cotizacion = (
            generar_numero_automatico(
                cur,
                "cotizaciones",
                "numero_cotizacion",
                "COT",
            )
        )

        cur.execute(
            """
            INSERT INTO cotizaciones (
                cliente_id,
                numero_cotizacion,
                fecha_cotizacion,
                valor,
                estado,
                descripcion
            )
            VALUES (
                %s,
                %s,
                CURRENT_DATE,
                %s,
                %s,
                %s
            )
            RETURNING id;
            """,
            (
                cliente_id,
                numero_cotizacion,
                valor,
                estado,
                descripcion,
            ),
        )

        cotizacion_id = (
            cur.fetchone()[0]
        )

        conn.commit()

        return {
            "accion":
                "crear_cotizacion",
            "respuesta": (
                "Listo. Registré la cotización "
                f"{numero_cotizacion} para "
                f"{cliente_nombre_real} "
                f"por ${valor:,.0f}, "
                f"con estado {estado}."
            ),
            "datos": {
                "id":
                    cotizacion_id,
                "numero_cotizacion":
                    numero_cotizacion,
                "cliente_id":
                    cliente_id,
                "cliente":
                    cliente_nombre_real,
                "valor":
                    valor,
                "estado":
                    estado,
                "descripcion":
                    descripcion,
            },
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()


# ============================================================
# ZORA - MODIFICAR COTIZACIÓN
# ============================================================

def zora_modificar_cotizacion(
    consulta,
    conn,
):

    match_cotizacion = re.search(
        r"\bCOT-\d{4}-\d+\b",
        consulta,
        re.IGNORECASE,
    )

    if not match_cotizacion:
        return {
            "accion":
                "modificar_cotizacion",
            "respuesta": (
                "Necesito el número de la cotización. "
                "Por ejemplo: COT-2026-0005."
            ),
            "datos": {},
        }

    numero_cotizacion = (
        match_cotizacion.group(0).upper()
    )

    cur = conn.cursor()

    try:
        cur.execute(
            """
            SELECT
                id,
                cliente_id,
                numero_cotizacion,
                valor,
                estado,
                descripcion
            FROM cotizaciones
            WHERE UPPER(
                numero_cotizacion
            ) = UPPER(%s)
            LIMIT 1;
            """,
            (numero_cotizacion,),
        )

        cotizacion = cur.fetchone()

        if not cotizacion:
            return {
                "accion":
                    "modificar_cotizacion",
                "respuesta": (
                    f"No encontré la cotización "
                    f"{numero_cotizacion} "
                    "en FiberCRM."
                ),
                "datos": {},
            }

        cotizacion_id = cotizacion[0]
        valor_actual = cotizacion[3]
        estado_actual = cotizacion[4]

        nuevo_valor = None

        patrones_valor = [
            r"\b(?:a|por|valor)\s+\$?\s*([\d\.,]+)\s*(millones?|mil)?",
            r"\bcambiar\s+(?:el\s+)?valor\s+(?:a|por)\s+\$?\s*([\d\.,]+)\s*(millones?|mil)?",
        ]

        for patron in patrones_valor:
            match_valor = re.search(
                patron,
                consulta,
                re.IGNORECASE,
            )

            if match_valor:
                numero = (
                    match_valor.group(1)
                    .replace(" ", "")
                )

                unidad = (
                    match_valor.group(2)
                    or ""
                ).lower()

                try:
                    if "mill" in unidad:
                        numero = (
                            numero
                            .replace(
                                ".",
                                "",
                            )
                            .replace(
                                ",",
                                ".",
                            )
                        )

                        nuevo_valor = int(
                            float(numero)
                            * 1000000
                        )

                    elif unidad == "mil":
                        numero = (
                            numero
                            .replace(
                                ".",
                                "",
                            )
                            .replace(
                                ",",
                                ".",
                            )
                        )

                        nuevo_valor = int(
                            float(numero)
                            * 1000
                        )

                    else:
                        if (
                            "."
                            in numero
                            and ","
                            not in numero
                        ):
                            partes = (
                                numero.split(".")
                            )

                            if all(
                                len(parte) == 3
                                for parte
                                in partes[1:]
                            ):
                                numero = (
                                    "".join(
                                        partes
                                    )
                                )

                        numero = (
                            numero.replace(
                                ",",
                                "",
                            )
                        )

                        nuevo_valor = int(
                            float(numero)
                        )

                except ValueError:
                    nuevo_valor = None

                break

        nuevo_estado = None

        if re.search(
            r"\b(aprobada|aprobado)\b",
            consulta,
            re.IGNORECASE,
        ):
            nuevo_estado = "Aprobada"

        elif re.search(
            r"\b(perdida|perdido)\b",
            consulta,
            re.IGNORECASE,
        ):
            nuevo_estado = "Perdida"

        elif re.search(
            r"\bpendiente(?:\s+de\s+aprobacion)?\b",
            consulta,
            re.IGNORECASE,
        ):
            nuevo_estado = (
                "Pendiente de aprobación"
            )

        if nuevo_valor is not None:
            validar_valor(
                nuevo_valor,
                "valor de la cotización",
            )

        if (
            nuevo_valor is None
            and nuevo_estado is None
        ):
            return {
                "accion":
                    "modificar_cotizacion",
                "respuesta": (
                    f"Encontré la cotización "
                    f"{numero_cotizacion}. "
                    "Dime qué quieres cambiar. "
                    "Por ejemplo: cambiar el valor "
                    "a 25 millones o marcarla "
                    "como aprobada."
                ),
                "datos": {
                    "id":
                        cotizacion_id,
                    "numero_cotizacion":
                        numero_cotizacion,
                },
            }

        cambios = {}

        if nuevo_valor is not None:
            cambios["valor"] = (
                nuevo_valor
            )

        if nuevo_estado is not None:
            cambios["estado"] = (
                nuevo_estado
            )

        ZORA_CONTEXTO[
            "accion_pendiente"
        ] = {
            "tipo":
                "modificar_cotizacion",
            "cotizacion_id":
                cotizacion_id,
            "numero_cotizacion":
                numero_cotizacion,
            "cambios":
                cambios,
        }

        detalles = []

        if nuevo_valor is not None:
            detalles.append(
                "valor de "
                f"${valor_actual:,.0f} "
                "a "
                f"${nuevo_valor:,.0f}"
            )

        if nuevo_estado is not None:
            detalles.append(
                "estado de "
                f"'{estado_actual}' "
                "a "
                f"'{nuevo_estado}'"
            )

        cambios_texto = (
            " y ".join(detalles)
        )

        return {
            "accion":
                "confirmar_modificacion_cotizacion",
            "respuesta": (
                f"Voy a modificar la "
                f"cotización {numero_cotizacion}: "
                f"{cambios_texto}. "
                "¿Confirmas la modificación?"
            ),
            "datos": {
                "id":
                    cotizacion_id,
                "numero_cotizacion":
                    numero_cotizacion,
                "cambios":
                    cambios,
                "requiere_confirmacion":
                    True,
            },
        }

    finally:
        cur.close()


# ============================================================
# ZORA - CONFIRMAR ACCIÓN
# ============================================================

def zora_confirmar_accion(
    consulta,
    conn,
):

    accion_pendiente = (
        ZORA_CONTEXTO.get(
            "accion_pendiente"
        )
    )

    if not accion_pendiente:
        return None

    consulta = (
        normalizar_texto(
            consulta
        ).strip()
    )

    respuestas_no = {
        "no",
        "no gracias",
        "cancelar",
        "cancela",
        "cancelalo",
        "cancelala",
        "no confirmar",
        "no confirmo",
    }

    if consulta in respuestas_no:
        ZORA_CONTEXTO[
            "accion_pendiente"
        ] = None

        return {
            "accion":
                "cancelar_accion",
            "respuesta":
                "Entendido. No realicé ningún cambio.",
            "datos": {},
        }

    respuestas_si = {
        "si",
        "sí",
        "confirmo",
        "confirmar",
        "ok",
        "okay",
        "de acuerdo",
        "adelante",
        "hazlo",
        "hazlo zora",
        "ejecuta",
        "ejecutar",
        "ejecutalo",
        "ejecutar cambio",
        "puedes hacerlo",
    }

    if consulta not in respuestas_si:
        return None

    if (
        accion_pendiente.get("tipo")
        != "modificar_cotizacion"
    ):
        return None

    cotizacion_id = (
        accion_pendiente[
            "cotizacion_id"
        ]
    )

    numero_cotizacion = (
        accion_pendiente[
            "numero_cotizacion"
        ]
    )

    cambios = (
        accion_pendiente["cambios"]
    )

    cur = conn.cursor()

    try:
        campos = []
        valores = []

        if "valor" in cambios:
            campos.append(
                "valor = %s"
            )
            valores.append(
                cambios["valor"]
            )

        if "estado" in cambios:
            campos.append(
                "estado = %s"
            )
            valores.append(
                cambios["estado"]
            )

        if not campos:
            ZORA_CONTEXTO[
                "accion_pendiente"
            ] = None

            return {
                "accion":
                    "modificar_cotizacion",
                "respuesta":
                    "No encontré cambios para aplicar.",
                "datos": {},
            }

        valores.append(
            cotizacion_id
        )

        sql = f"""
            UPDATE cotizaciones
            SET {", ".join(campos)}
            WHERE id = %s
        """

        cur.execute(
            sql,
            tuple(valores),
        )

        conn.commit()

        ZORA_CONTEXTO[
            "accion_pendiente"
        ] = None

        cambios_realizados = []

        if "valor" in cambios:
            cambios_realizados.append(
                f"valor ${cambios['valor']:,.0f}"
            )

        if "estado" in cambios:
            cambios_realizados.append(
                f"estado {cambios['estado']}"
            )

        return {
            "accion":
                "modificar_cotizacion",
            "respuesta": (
                "Listo. Modifiqué la "
                f"cotización {numero_cotizacion}. "
                "Nuevo "
                + ", ".join(
                    cambios_realizados
                )
                + "."
            ),
            "datos": {
                "id":
                    cotizacion_id,
                "numero_cotizacion":
                    numero_cotizacion,
                "cambios":
                    cambios,
            },
        }

    except Exception:
        conn.rollback()
        raise

    finally:
        cur.close()


# ============================================================
# ZORA - EJECUTAR ACCIÓN
# ============================================================

def zora_ejecutar_accion(
    consulta,
    conn,
):

    consulta_limpia = (
        normalizar_texto(
            consulta
        ).strip()
    )

    if re.search(
        r"\b(registra|registrar|crea|crear|agrega|agregar)\s+(?:un\s+)?cliente\b",
        consulta_limpia,
        re.IGNORECASE,
    ):
        return zora_crear_cliente(
            consulta,
            conn,
        )

    if re.search(
        r"\b(registra|registrar|crea|crear|agrega|agregar)\s+(?:una\s+)?cotizacion\b",
        consulta_limpia,
        re.IGNORECASE,
    ):
        return zora_crear_cotizacion(
            consulta,
            conn,
        )

    accion_modificacion = re.search(
        r"\b(modifica|modificar|cambia|cambiar|actualiza|actualizar|marca|marcar)\b",
        consulta_limpia,
        re.IGNORECASE,
    )

    numero_cotizacion = re.search(
        r"\bcot[-\s]*\d{4}[-\s]*\d+\b",
        consulta_limpia,
        re.IGNORECASE,
    )

    if (
        accion_modificacion
        and numero_cotizacion
    ):
        return zora_modificar_cotizacion(
            consulta,
            conn,
        )

    return None


# ============================================================
# ZORA PRINCIPAL
# ============================================================

@app.post(
    "/zora/consulta",
    tags=["ZORA"],
)
def zora_consulta(
    datos: ZoraConsulta,
):

    consulta_original = (
        datos.consulta.strip()
    )

    if not consulta_original:
        return {
            "respuesta":
                "Escribe una pregunta y con gusto la revisamos."
        }

    consulta = normalizar_texto(
        consulta_original
    )

    conn = get_connection()

    try:
        confirmacion = (
            zora_confirmar_accion(
                consulta,
                conn,
            )
        )

        if confirmacion:
            return confirmacion

        accion = zora_ejecutar_accion(
            consulta,
            conn,
        )

        if accion:
            return accion

        if consulta in {
            "hola",
            "hola zora",
            "buenos dias",
            "buenas tardes",
            "buenas noches",
            "hey",
            "hello",
        }:

            texto = (
                "Hola. Soy ZORA, la inteligencia "
                "comercial de FiberCRM. Estoy "
                "conectada con tus clientes, "
                "cotizaciones, ventas y entregas. "
                "¿Qué quieres consultar?"
            )

            ZORA_CONTEXTO["tema"] = None

            guardar_memoria(
                consulta_original,
                texto,
            )

            return {
                "respuesta":
                    texto,
                "tema":
                    None,
                "memoria_activa":
                    True,
            }

        if (
            "quien eres" in consulta
            or "que eres" in consulta
            or "presentate" in consulta
        ):

            texto = (
                "Soy ZORA, el asistente inteligente "
                "de FiberCRM. Puedo consultar la "
                "información comercial del sistema, "
                "analizar clientes, cotizaciones, "
                "ventas y entregas, y mantener el "
                "contexto de nuestra conversación."
            )

            guardar_memoria(
                consulta_original,
                texto,
            )

            return {
                "respuesta":
                    texto,
                "tema":
                    "zora",
                "memoria_activa":
                    True,
            }

        if (
            "que puedes hacer" in consulta
            or "que sabes hacer" in consulta
            or "como puedes ayudarme" in consulta
        ):

            texto = (
                "Puedo ayudarte a consultar "
                "clientes, cotizaciones, ventas "
                "y entregas. También puedo darte "
                "totales, valores, estados, buscar "
                "información de clientes y responder "
                "preguntas de seguimiento utilizando "
                "el contexto de nuestra conversación."
            )

            guardar_memoria(
                consulta_original,
                texto,
            )

            return {
                "respuesta":
                    texto,
                "tema":
                    "zora",
                "memoria_activa":
                    True,
            }

        if (
            consulta == "gracias"
            or "muchas gracias"
            in consulta
            or "te agradezco"
            in consulta
        ):

            texto = (
                "Con gusto. Estoy aquí para ayudarte "
                "a analizar FiberCRM."
            )

            guardar_memoria(
                consulta_original,
                texto,
            )

            return {
                "respuesta":
                    texto,
                "tema":
                    ZORA_CONTEXTO.get(
                        "tema"
                    ),
                "memoria_activa":
                    True,
            }

        if (
            "resumen del crm"
            in consulta
            or "resumen general"
            in consulta
            or "resumen comercial"
            in consulta
            or "como esta el crm"
            in consulta
            or "como vamos"
            in consulta
            or "como va el negocio"
            in consulta
            or "dame un resumen"
            in consulta
            or "dame el resumen"
            in consulta
        ):

            texto = resumen_general(
                conn
            )

            ZORA_CONTEXTO["tema"] = (
                "resumen"
            )

            guardar_memoria(
                consulta_original,
                texto,
            )

            return {
                "respuesta":
                    texto,
                "tema":
                    "resumen",
                "memoria_activa":
                    True,
            }

        seguimiento = (
            procesar_seguimiento(
                consulta,
                conn,
            )
        )

        if seguimiento:
            guardar_memoria(
                consulta_original,
                seguimiento,
            )

            return {
                "respuesta":
                    seguimiento,
                "tema":
                    ZORA_CONTEXTO.get(
                        "tema"
                    ),
                "memoria_activa":
                    True,
            }

        resultado = consultar_clientes(
            consulta,
            conn,
        )

        if resultado:
            ZORA_CONTEXTO["tema"] = (
                "clientes"
            )

            guardar_memoria(
                consulta_original,
                resultado,
            )

            return {
                "respuesta":
                    resultado,
                "tema":
                    "clientes",
                "memoria_activa":
                    True,
            }

        resultado = consultar_cotizaciones(
            consulta,
            conn,
        )

        if resultado:
            ZORA_CONTEXTO["tema"] = (
                "cotizaciones"
            )

            guardar_memoria(
                consulta_original,
                resultado,
            )

            return {
                "respuesta":
                    resultado,
                "tema":
                    "cotizaciones",
                "memoria_activa":
                    True,
            }

        resultado = consultar_ventas(
            consulta,
            conn,
        )

        if resultado:
            ZORA_CONTEXTO["tema"] = (
                "ventas"
            )

            guardar_memoria(
                consulta_original,
                resultado,
            )

            return {
                "respuesta":
                    resultado,
                "tema":
                    "ventas",
                "memoria_activa":
                    True,
            }

        resultado = consultar_entregas(
            consulta,
            conn,
        )

        if resultado:
            ZORA_CONTEXTO["tema"] = (
                "entregas"
            )

            guardar_memoria(
                consulta_original,
                resultado,
            )

            return {
                "respuesta":
                    resultado,
                "tema":
                    "entregas",
                "memoria_activa":
                    True,
            }

        if (
            ZORA_CONTEXTO.get(
                "cliente_id"
            )
            and (
                "este cliente" in consulta
                or "ese cliente" in consulta
            )
        ):

            cliente = (
                ZORA_CONTEXTO.get(
                    "cliente_nombre"
                )
            )

            texto = (
                "Seguimos trabajando con el "
                f"cliente {cliente}. Puedes "
                "preguntarme por sus cotizaciones, "
                "ventas o entregas."
            )

            guardar_memoria(
                consulta_original,
                texto,
            )

            return {
                "respuesta":
                    texto,
                "tema":
                    "clientes",
                "memoria_activa":
                    True,
            }

        tema_actual = (
            ZORA_CONTEXTO.get(
                "tema"
            )
        )

        if tema_actual:
            texto = (
                "Entiendo la consulta, pero "
                "necesito un poco más de información "
                "para responderla con los datos de "
                "FiberCRM. Estamos trabajando "
                f"actualmente con {tema_actual}. "
                "Puedes preguntarme por cantidades, "
                "valores, estados o registros "
                "específicos."
            )

        else:
            texto = (
                "Puedo ayudarte a consultar "
                "la información de FiberCRM. "
                "Por ejemplo, puedes preguntarme "
                "cuántos clientes tenemos, cuánto "
                "tenemos cotizado, cuántas ventas "
                "hemos realizado, qué entregas "
                "están pendientes o pedirme "
                "un resumen comercial."
            )

        guardar_memoria(
            consulta_original,
            texto,
        )

        return {
            "respuesta":
                texto,
            "tema":
                tema_actual,
            "memoria_activa":
                True,
        }

    finally:
        conn.close()


# ============================================================
# MEMORIA DE ZORA
# ============================================================

@app.get(
    "/zora/memoria",
    tags=["ZORA"],
)
def zora_memoria():

    return {
        "memoria":
            ZORA_MEMORIA,
        "contexto":
            ZORA_CONTEXTO,
        "memoria_activa":
            True,
    }


@app.post(
    "/zora/reset",
    tags=["ZORA"],
)
def zora_reset():

    ZORA_MEMORIA.clear()

    ZORA_CONTEXTO["tema"] = None
    ZORA_CONTEXTO["cliente_id"] = None
    ZORA_CONTEXTO["cliente_nombre"] = None
    ZORA_CONTEXTO[
        "accion_pendiente"
    ] = None

    return {
        "respuesta":
            "La conversación de ZORA ha sido reiniciada.",
        "memoria_activa":
            True,
    }