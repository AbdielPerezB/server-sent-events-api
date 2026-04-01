# orchestrator_completo.py

import os, json
import anthropic

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

# ─────────────────────────────────────────────────────────────
# PASO 1: CLASIFICADOR — llamada directa, sin tools
# Corre ANTES del agente principal. Su output alimenta todo lo demás.
# ─────────────────────────────────────────────────────────────

PROMPT_CLASIFICADOR = """Eres un clasificador experto en derecho mexicano.
Analiza el documento y devuelve ÚNICAMENTE un JSON válido, sin texto adicional.

{
  "area_legal": "",
  "subarea": "",
  "tipo_documento": "",
  "fase_procesal": "",
  "partes": {
    "actor_quejoso": "",
    "demandado_autoridad": "",
    "terceros": [],
    "representantes": []
  },
  "pretension_principal": "",
  "pretensiones_secundarias": [],
  "hechos_clave": [],
  "normas_citadas_en_doc": [],
  "normas_faltantes_sugeridas": [],
  "problemas_detectados": [],
  "jurisdiccion": "",
  "tribunal_competente": "",
  "entidad_federativa": "",
  "urgencia": "",
  "plazos_detectados": [],
  "confianza_clasificacion": 0.0,
  "requiere_revision_humana": false,
  "razon_baja_confianza": ""
}"""

def clasificar_documento(texto_documento: str) -> dict:
    """
    Llamada directa a Claude — no usa tools, solo genera el JSON.
    Usa Haiku porque es una tarea de extracción estructurada, no razonamiento complejo.
    Más barato y más rápido que Sonnet para este paso.
    """
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",   # Haiku para clasificación = más barato
        max_tokens=1500,
        system=PROMPT_CLASIFICADOR,
        messages=[
            {
                "role": "user",
                "content": f"DOCUMENTO:\n\n{texto_documento[:4000]}"
                # Solo primeras 4000 palabras — suficiente para clasificar
            }
        ]
    )

    texto_json = response.content[0].text.strip()

    # Limpia backticks si Claude los añadió a pesar de la instrucción
    if texto_json.startswith("```"):
        texto_json = texto_json.split("```")[1]
        if texto_json.startswith("json"):
            texto_json = texto_json[4:]

    return json.loads(texto_json)


# ─────────────────────────────────────────────────────────────
# PASO 2: HERRAMIENTAS DEL AGENTE PRINCIPAL
# El agente las usa con los inputs que extrae del JSON
# ─────────────────────────────────────────────────────────────

TOOLS = [
    {
        "name": "buscar_en_ley",
        "description": (
            "Busca artículos en el corpus legal mexicano (RAG semántico). "
            "Usa los campos 'area_legal', 'subarea' y 'normas_faltantes_sugeridas' "
            "de la clasificación para construir consultas precisas."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "consulta": {
                    "type": "string",
                    "description": (
                        "Concepto legal específico. "
                        "Tip: usa los hechos_clave y pretension_principal de la clasificación."
                    )
                },
                "area": {
                    "type": "string",
                    "enum": ["civil", "mercantil", "laboral", "penal", "fiscal", "constitucional"]
                },
                "subarea": {
                    "type": "string",
                    "description": "Subárea detectada en la clasificación. Ej: 'despido_injustificado'"
                },
                "top_k": {"type": "integer", "default": 5}
            },
            "required": ["consulta", "area"]
        }
    },
    {
        "name": "buscar_jurisprudencia",
        "description": (
            "Busca tesis y jurisprudencias en el Semanario Judicial de la SCJN. "
            "Prioriza los temas de 'pretension_principal' y 'hechos_clave' de la clasificación."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "tema": {
                    "type": "string",
                    "description": "Tema jurídico. Deriva de pretension_principal o hechos_clave."
                },
                "tipo": {
                    "type": "string",
                    "enum": ["tesis_aislada", "jurisprudencia", "ambas"],
                    "default": "ambas"
                }
            },
            "required": ["tema"]
        }
    },
    {
        "name": "verificar_articulo_existe",
        "description": (
            "Verifica que un artículo citado en el documento original realmente existe "
            "y que el texto coincide. Úsala para cada artículo en 'normas_citadas_en_doc'."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "ley": {"type": "string", "description": "Nombre de la ley. Ej: 'Ley Federal del Trabajo'"},
                "numero_articulo": {"type": "string", "description": "Ej: '48', '123 Apartado A'"}
            },
            "required": ["ley", "numero_articulo"]
        }
    },
    {
        "name": "redactar_documento_mejorado",
        "description": (
            "Genera el documento legal mejorado con todas las citas verificadas. "
            "SOLO llama esta herramienta cuando ya tengas suficientes fundamentos legales. "
            "Pasa TODO el contexto recopilado."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "documento_original": {"type": "string"},
                "clasificacion": {
                    "type": "object",
                    "description": "El JSON completo de clasificación"
                },
                "articulos_encontrados": {
                    "type": "array",
                    "description": "Resultados de buscar_en_ley"
                },
                "jurisprudencias_encontradas": {
                    "type": "array",
                    "description": "Resultados de buscar_jurisprudencia"
                },
                "articulos_verificados": {
                    "type": "array",
                    "description": "Resultados de verificar_articulo_existe"
                }
            },
            "required": [
                "documento_original",
                "clasificacion",
                "articulos_encontrados",
                "jurisprudencias_encontradas"
            ]
        }
    }
]


# ─────────────────────────────────────────────────────────────
# PASO 3: CONSTRUCCIÓN DEL MENSAJE PARA EL AGENTE
# Aquí está el truco: el JSON va en el user message, no en el system
# ─────────────────────────────────────────────────────────────

def construir_mensaje_inicial(documento: str, clasificacion: dict) -> str:
    """
    El JSON de clasificación se inyecta directamente en el primer mensaje.
    Claude lo leerá y usará sus campos como inputs para las tools.
    """

    # Construye instrucciones específicas basadas en el JSON
    instrucciones_especificas = _generar_instrucciones(clasificacion)

    return f"""Tienes que mejorar el siguiente documento legal mexicano.

Ya se realizó una clasificación automática del documento. Úsala para guiar tu trabajo:

<clasificacion>
{json.dumps(clasificacion, ensure_ascii=False, indent=2)}
</clasificacion>

<instrucciones_derivadas_de_clasificacion>
{instrucciones_especificas}
</instrucciones_derivadas_de_clasificacion>

<documento_original>
{documento}
</documento_original>

Procede con tu flujo de trabajo usando las herramientas disponibles.
Usa los campos de la clasificación como inputs directos a las herramientas."""


def _generar_instrucciones(clasificacion: dict) -> str:
    """
    Traduce el JSON a instrucciones en lenguaje natural.
    Esto hace que Claude use el JSON de forma mucho más efectiva.
    """
    instrucciones = []
    area = clasificacion.get("area_legal", "")
    subarea = clasificacion.get("subarea", "")
    normas_faltantes = clasificacion.get("normas_faltantes_sugeridas", [])
    normas_citadas = clasificacion.get("normas_citadas_en_doc", [])
    problemas = clasificacion.get("problemas_detectados", [])
    pretension = clasificacion.get("pretension_principal", "")
    hechos = clasificacion.get("hechos_clave", [])
    urgencia = clasificacion.get("urgencia", "media")

    if urgencia == "alta":
        instrucciones.append(
            "⚠️  URGENCIA ALTA: Este documento tiene plazos procesales próximos. "
            "Prioriza la completitud sobre la perfección."
        )

    if normas_faltantes:
        instrucciones.append(
            f"BUSCAR PRIMERO estas normas que el documento debería citar pero no cita: "
            f"{', '.join(normas_faltantes)}. "
            f"Úsalas como consultas directas en buscar_en_ley con area='{area}'."
        )

    if normas_citadas:
        instrucciones.append(
            f"VERIFICAR que estas normas ya citadas en el documento sean correctas: "
            f"{', '.join(normas_citadas)}. "
            f"Usa verificar_articulo_existe para cada una."
        )

    if problemas:
        instrucciones.append(
            f"PROBLEMAS A CORREGIR detectados en el documento: "
            f"{'; '.join(problemas)}."
        )

    if pretension and hechos:
        instrucciones.append(
            f"Para buscar_jurisprudencia, usa como tema principal: '{pretension}'. "
            f"Hechos clave para enriquecer la búsqueda: {', '.join(hechos[:3])}."
        )

    if clasificacion.get("requiere_revision_humana"):
        instrucciones.append(
            f"⚠️  CONFIANZA BAJA ({clasificacion.get('confianza_clasificacion')}): "
            f"{clasificacion.get('razon_baja_confianza')}. "
            f"Incluye una nota en el documento final indicando que requiere revisión."
        )

    return "\n".join(f"- {i}" for i in instrucciones)


# ─────────────────────────────────────────────────────────────
# PASO 4: AGENTE PRINCIPAL — loop agentic completo
# ─────────────────────────────────────────────────────────────

SYSTEM_AGENTE = """Eres un asistente jurídico experto en derecho mexicano.

Recibirás un documento legal ya clasificado. La clasificación contiene:
- El área y subárea legal → úsalas como filtro en buscar_en_ley
- Las normas faltantes sugeridas → búscalas PRIMERO en buscar_en_ley
- Las normas ya citadas en el doc → verifícalas con verificar_articulo_existe
- La pretensión principal y hechos clave → úsalos en buscar_jurisprudencia
- Los problemas detectados → corrígelos todos en el documento final

FLUJO OBLIGATORIO:
1. buscar_en_ley para cada norma_faltante_sugerida (inputs: consulta=norma, area=area_legal)
2. verificar_articulo_existe para cada norma_citada_en_doc
3. buscar_jurisprudencia con la pretension_principal como tema
4. redactar_documento_mejorado con todo lo recopilado

REGLAS:
- Nunca inventes artículos ni números de tesis
- Si verificar_articulo_existe falla, elimina esa cita del documento
- Cita siempre: ley + artículo + fracción exactos
- Usa lenguaje jurídico mexicano formal"""


# Stubs — reemplaza con implementaciones reales
def _stub_buscar_en_ley(consulta, area, subarea=None, top_k=5):
    return [{"ley": "LFT", "articulo": "48", "texto": "El trabajador podrá...", "cita_formal": "Art. 48 LFT"}]

def _stub_buscar_jurisprudencia(tema, tipo="ambas"):
    return [{"numero": "2a./J.150/2016", "rubro": "REINSTALACIÓN...", "texto": "Cuando el trabajador..."}]

def _stub_verificar_articulo(ley, numero):
    return {"existe": True, "ley": ley, "articulo": numero, "texto_oficial": "Artículo verificado..."}

def _stub_redactar(documento, clasificacion, articulos, jurisprudencias, verificados):
    return {"documento_mejorado": "DOCUMENTO MEJORADO CON CITAS VERIFICADAS...", "cambios": ["Se agregó Art. 48 LFT"]}

TOOL_HANDLERS = {
    "buscar_en_ley": lambda i: _stub_buscar_en_ley(
        i["consulta"], i["area"], i.get("subarea"), i.get("top_k", 5)
    ),
    "buscar_jurisprudencia": lambda i: _stub_buscar_jurisprudencia(
        i["tema"], i.get("tipo", "ambas")
    ),
    "verificar_articulo_existe": lambda i: _stub_verificar_articulo(
        i["ley"], i["numero_articulo"]
    ),
    "redactar_documento_mejorado": lambda i: _stub_redactar(
        i["documento_original"],
        i["clasificacion"],
        i["articulos_encontrados"],
        i["jurisprudencias_encontradas"],
        i.get("articulos_verificados", [])
    ),
}

def ejecutar_tool(nombre: str, inputs: dict) -> str:
    handler = TOOL_HANDLERS.get(nombre)
    if not handler:
        return json.dumps({"error": f"Tool '{nombre}' no encontrada"})
    return json.dumps(handler(inputs), ensure_ascii=False, indent=2)


def ejecutar_agente(documento: str, clasificacion: dict, verbose=True) -> dict:
    messages = [
        {
            "role": "user",
            "content": construir_mensaje_inicial(documento, clasificacion)
        }
    ]

    iteracion = 0
    while iteracion < 12:
        iteracion += 1

        response = client.messages.create(
            model="claude-sonnet-4-5",  # Sonnet para el agente — más razonamiento
            max_tokens=8000,
            system=SYSTEM_AGENTE,
            tools=TOOLS,
            messages=messages,
        )

        if verbose:
            print(f"\n⚙️  Iter {iteracion} | stop: {response.stop_reason}")

        if response.stop_reason == "end_turn":
            texto = next((b.text for b in response.content if hasattr(b, "text")), "")
            return {"exito": True, "resultado": texto, "iteraciones": iteracion}

        if response.stop_reason == "tool_use":
            messages.append({"role": "assistant", "content": response.content})
            results = []

            for bloque in response.content:
                if bloque.type != "tool_use":
                    continue
                if verbose:
                    print(f"   🔧 {bloque.name} | input: {str(bloque.input)[:100]}...")

                resultado = ejecutar_tool(bloque.name, bloque.input)
                results.append({
                    "type": "tool_result",
                    "tool_use_id": bloque.id,
                    "content": resultado,
                })

            messages.append({"role": "user", "content": results})

    return {"exito": False, "error": "Max iteraciones"}


# ─────────────────────────────────────────────────────────────
# ORQUESTADOR FINAL — une los dos pasos
# ─────────────────────────────────────────────────────────────

def procesar_documento_legal(texto_documento: str, verbose=True) -> dict:
    """
    Punto de entrada único. Dos pasos secuenciales:
    1. Clasificador (Haiku, rápido y barato)
    2. Agente principal (Sonnet, con tools)
    """
    print("📋 Paso 1: Clasificando documento...")
    clasificacion = clasificar_documento(texto_documento)

    if verbose:
        print(f"   ✓ Área: {clasificacion.get('area_legal')} / {clasificacion.get('subarea')}")
        print(f"   ✓ Tipo: {clasificacion.get('tipo_documento')}")
        print(f"   ✓ Pretensión: {clasificacion.get('pretension_principal')}")
        print(f"   ✓ Normas faltantes: {clasificacion.get('normas_faltantes_sugeridas')}")
        print(f"   ✓ Problemas: {clasificacion.get('problemas_detectados')}")

        if clasificacion.get("requiere_revision_humana"):
            print(f"   ⚠️  Requiere revisión humana: {clasificacion.get('razon_baja_confianza')}")

    print("\n🤖 Paso 2: Agente principal procesando...")
    resultado = ejecutar_agente(texto_documento, clasificacion, verbose=verbose)

    return {
        "clasificacion": clasificacion,
        **resultado
    }


# ─────────────────────────────────────────────────────────────
# PRUEBA
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":
    DOC = """
    DEMANDA LABORAL

    C. PRESIDENTE DE LA JUNTA DE CONCILIACIÓN Y ARBITRAJE:

    Juan Pérez García, señalando domicilio en Av. Reforma 100, CDMX,
    ante usted comparezco y demando a XYZ SA de CV lo siguiente:

    Que me reintegren a mi trabajo del cual fui despedido sin razón el día 15 de enero.
    Me deben tres meses de sueldo, vacaciones y aguinaldo proporcional.
    Llevo 5 años trabajando ahí con un sueldo de $15,000 mensuales.
    El patrón nunca me dio aviso por escrito ni me pagó lo que me debe.
    """

    resultado = procesar_documento_legal(DOC, verbose=True)
    print("\n" + "="*60)
    print(resultado.get("resultado", "Sin resultado"))
